"""Ядро сервиса: загрузка таблицы, подготовка, отбор факторов, МНК, прогноз.

Модуль не зависит от веб-интерфейса, чтобы его можно было переиспользовать
в финальной версии сервиса (Django/FastAPI) и покрыть тестами.
"""
from __future__ import annotations

import io
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.model_selection import train_test_split
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson, jarque_bera

NUMERIC = "числовой"
CATEGORICAL = "категориальный"
SKIP_ID = "идентификатор"
SKIP_CONST = "константа"
SKIP_TEXT = "текст (много уникальных значений)"

MAX_CATEGORIES = 30
MIN_CATEGORY_ROWS = 5
OTHER = "прочее"


# ---------------------------------------------------------------- загрузка

def load_table(data: bytes, filename: str) -> pd.DataFrame:
    """Читает CSV (разделитель и десятичную запятую определяет сам) или Excel."""
    name = filename.lower()
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(data))

    text = None
    for enc in ("utf-8-sig", "cp1251"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Не удалось определить кодировку файла (ожидается UTF-8 или Windows-1251)")

    first_line = text.split("\n", 1)[0]
    sep = max([",", ";", "\t"], key=first_line.count)
    decimal = "," if sep == ";" else "."
    df = pd.read_csv(io.StringIO(text), sep=sep, decimal=decimal, na_values=["?", "", "NA", "N/A", "-"])
    df.columns = [str(c).strip() for c in df.columns]
    return df


# ------------------------------------------------------ типы колонок

def _to_numeric_if_possible(s: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(s):
        return s
    converted = pd.to_numeric(s.astype(str).str.replace(",", ".").str.strip(), errors="coerce")
    # считаем колонку числовой, если почти все непустые значения распознались
    if converted.notna().sum() >= 0.95 * s.notna().sum() and s.notna().sum() > 0:
        return converted
    return s


def profile_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Определяет роль каждой колонки. Пользователь может поправить результат в интерфейсе."""
    rows = []
    n = len(df)
    for col in df.columns:
        s = _to_numeric_if_possible(df[col])
        nunique = s.nunique(dropna=True)
        missing = int(s.isna().sum())
        if nunique <= 1:
            kind = SKIP_CONST
        elif pd.api.types.is_numeric_dtype(s):
            is_int_like = (s.dropna() % 1 == 0).all()
            # возрастающий целочисленный счётчик с уникальными значениями: похоже на ID
            if is_int_like and nunique == s.notna().sum() == n and s.is_monotonic_increasing:
                kind = SKIP_ID
            else:
                kind = NUMERIC
        elif nunique > MAX_CATEGORIES and nunique > 0.5 * n:
            kind = SKIP_ID if nunique == n else SKIP_TEXT
        elif nunique > MAX_CATEGORIES:
            kind = SKIP_TEXT
        else:
            kind = CATEGORICAL
        rows.append({"колонка": col, "тип": kind, "уникальных": nunique, "пропусков": missing})
    return pd.DataFrame(rows)


# ------------------------------------------------------ подготовка

@dataclass
class Prepared:
    X: pd.DataFrame                       # после one-hot, только числа
    y: pd.Series
    target: str
    numeric_cols: list[str]
    categorical_cols: dict[str, list[str]]  # колонка -> категории (первая — базовая)
    dummy_map: dict[str, tuple[str, str]]   # имя dummy -> (колонка, категория)
    fill_values: dict[str, object]
    log: list[str] = field(default_factory=list)
    log_target: bool = False


def prepare(df: pd.DataFrame, target: str, roles: dict[str, str], log_target: bool = False,
            drop_outliers: bool = False) -> Prepared:
    log = []
    data = df.copy()
    data[target] = _to_numeric_if_possible(data[target])
    if not pd.api.types.is_numeric_dtype(data[target]):
        raise ValueError(f"Целевая колонка «{target}» должна быть числовой")

    before = len(data)
    data = data[data[target].notna()]
    if len(data) < before:
        log.append(f"Удалено строк без значения целевой переменной: {before - len(data)}")

    numeric_cols = [c for c, r in roles.items() if r == NUMERIC and c != target]
    cat_cols = [c for c, r in roles.items() if r == CATEGORICAL and c != target]

    fill_values: dict[str, object] = {}
    for c in numeric_cols:
        data[c] = _to_numeric_if_possible(data[c])
        miss = int(data[c].isna().sum())
        med = data[c].median()
        fill_values[c] = med
        if miss:
            data[c] = data[c].fillna(med)
            log.append(f"«{c}»: {miss} пропусков заполнено медианой ({med:g})")
    for c in cat_cols:
        data[c] = data[c].astype("string").str.strip()
        miss = int(data[c].isna().sum())
        mode = data[c].mode().iloc[0]
        fill_values[c] = mode
        if miss:
            data[c] = data[c].fillna(mode)
            log.append(f"«{c}»: {miss} пропусков заполнено самым частым значением («{mode}»)")
        # по категории из 1–4 строк коэффициент не оценить, такие объединяем
        counts = data[c].value_counts()
        rare = counts[counts < MIN_CATEGORY_ROWS].index
        if len(rare) > 1:
            data[c] = data[c].where(~data[c].isin(rare), OTHER)
            log.append(f"«{c}»: {len(rare)} редких значений (меньше {MIN_CATEGORY_ROWS} строк) "
                       f"объединены в «{OTHER}»")

    if drop_outliers:
        q1, q3 = data[target].quantile([0.25, 0.75])
        iqr = q3 - q1
        mask = data[target].between(q1 - 1.5 * iqr, q3 + 1.5 * iqr)
        removed = int((~mask).sum())
        data = data[mask]
        log.append(f"Удалено выбросов по целевой переменной (правило 1,5·IQR): {removed}")

    if log_target:
        if (data[target] <= 0).any():
            raise ValueError("Логарифмировать можно только положительную целевую переменную")
        log.append("Целевая переменная прологарифмирована: модель строится для ln(y)")

    # one-hot с базовой категорией: самая частая, чтобы коэффициенты читались как
    # «насколько отличается от типичного варианта»
    categorical_cols: dict[str, list[str]] = {}
    dummy_map: dict[str, tuple[str, str]] = {}
    parts = [data[numeric_cols].astype(float)]
    for c in cat_cols:
        cats = data[c].value_counts().index.tolist()
        categorical_cols[c] = cats
        for cat in cats[1:]:
            name = f"{c} = {cat}"
            dummy_map[name] = (c, cat)
            parts.append((data[c] == cat).astype(float).rename(name))
    X = pd.concat(parts, axis=1)

    y = np.log(data[target]) if log_target else data[target].astype(float)
    log.append(f"Для модели доступно {len(X)} строк и {X.shape[1]} факторов (с учётом кодирования категорий)")
    return Prepared(X, y, target, numeric_cols, categorical_cols, dummy_map, fill_values, log, log_target)


# ------------------------------------------------------ отбор факторов

def correlations(X: pd.DataFrame, y: pd.Series) -> pd.Series:
    return X.apply(lambda col: col.corr(y)).sort_values(key=np.abs, ascending=False)


def compute_vif(X: pd.DataFrame) -> pd.Series:
    Xc = sm.add_constant(X, has_constant="add").values
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        vals = [variance_inflation_factor(Xc, i + 1) for i in range(X.shape[1])]
    return pd.Series(vals, index=X.columns)


def linearly_dependent(X: pd.DataFrame) -> list[str]:
    """Факторы, которые точно выражаются через предыдущие (вместе со свободным членом).

    С ними XᵀX вырождена и МНК не имеет единственного решения, поэтому их убирают до VIF.
    """
    kept = [np.ones(len(X))]
    dependent = []
    for c in X.columns:
        candidate = np.column_stack(kept + [X[c].values])
        if np.linalg.matrix_rank(candidate) == candidate.shape[1]:
            kept.append(X[c].values)
        else:
            dependent.append(c)
    return dependent


def select_features(X: pd.DataFrame, y: pd.Series, vif_threshold: float = 10.0,
                    p_threshold: float = 0.05) -> tuple[list[str], list[dict]]:
    """Отбор факторов: исключение по VIF, затем пошаговое исключение по p-value.

    Возвращает список оставшихся факторов и журнал шагов (для показа пользователю).
    """
    steps: list[dict] = []
    cols = [c for c in X.columns if X[c].std() > 0]
    for c in X.columns:
        if c not in cols:
            steps.append({"этап": "Подготовка", "фактор": c, "причина": "не меняется в выборке"})
    for c in linearly_dependent(X[cols]):
        steps.append({"этап": "Подготовка", "фактор": c, "причина": "точно выражается через другие факторы"})
        cols.remove(c)

    # 1. мультиколлинеарность
    while len(cols) > 1:
        vif = compute_vif(X[cols])
        worst = vif.idxmax()
        if not np.isfinite(vif[worst]) or vif[worst] > vif_threshold:
            steps.append({"этап": "Мультиколлинеарность", "фактор": worst,
                          "причина": f"VIF = {vif[worst]:.1f} > {vif_threshold:g}"})
            cols.remove(worst)
        else:
            break

    # 2. пошаговое исключение незначимых факторов
    while cols:
        model = sm.OLS(y, sm.add_constant(X[cols], has_constant="add")).fit()
        pvals = model.pvalues.drop("const")
        worst = pvals.idxmax()
        if pvals[worst] > p_threshold:
            steps.append({"этап": "Незначимость", "фактор": worst,
                          "причина": f"p-value = {pvals[worst]:.3f} > {p_threshold:g}"})
            cols.remove(worst)
        else:
            break
    return cols, steps


# ------------------------------------------------------ модель

@dataclass
class ModelReport:
    features: list[str]
    result: object                 # statsmodels RegressionResults на всех данных
    metrics: dict[str, float]
    test_frame: pd.DataFrame       # факт и прогноз на тестовой выборке
    selection_steps: list[dict]
    diagnostics: dict[str, str]
    prepared: Prepared
    ranges: dict[str, tuple[float, float]]


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    err = y_true - y_pred
    out = {
        "MAE": float(np.mean(np.abs(err))),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "R2": float(1 - np.sum(err ** 2) / np.sum((y_true - y_true.mean()) ** 2)),
    }
    if (np.abs(y_true) > 1e-9).all():
        out["MAPE, %"] = float(np.mean(np.abs(err / y_true)) * 100)
    return out


def build_model(prep: Prepared, vif_threshold: float = 10.0, p_threshold: float = 0.05,
                test_size: float = 0.2, auto_select: bool = True, seed: int = 42) -> ModelReport:
    X, y = prep.X, prep.y
    if len(X) < 20:
        raise ValueError("Слишком мало строк для построения модели (нужно хотя бы 20)")

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=test_size, random_state=seed)

    # факторы отбираются только на обучающей части, иначе оценка на тесте будет завышена
    if auto_select:
        features, steps = select_features(X_tr, y_tr, vif_threshold, p_threshold)
    else:
        features, steps = [c for c in X.columns if X_tr[c].std() > 0], []
    if not features:
        raise ValueError("После отбора не осталось ни одного значимого фактора")

    m_tr = sm.OLS(y_tr, sm.add_constant(X_tr[features], has_constant="add")).fit()
    pred_te = m_tr.predict(sm.add_constant(X_te[features], has_constant="add"))

    y_true, y_pred = y_te.values, pred_te.values
    if prep.log_target:
        y_true, y_pred = np.exp(y_true), np.exp(y_pred)
    metrics = _metrics(y_true, y_pred)

    # итоговая модель на всех данных — она и используется для прогноза
    final = sm.OLS(y, sm.add_constant(X[features], has_constant="add")).fit()
    metrics.update({
        "R2 (все данные, шкала модели)": float(final.rsquared),
        "R2 скорр.": float(final.rsquared_adj),
        "F": float(final.fvalue),
        "p-value F": float(final.f_pvalue),
        "AIC": float(final.aic),
        "n": int(final.nobs),
        "факторов": len(features),
    })

    resid = final.resid
    bp_p = het_breuschpagan(resid, final.model.exog)[1]
    jb_p = jarque_bera(resid)[1]
    dw = durbin_watson(resid)
    diagnostics = {
        "Гомоскедастичность (Бройш–Паган)":
            f"p = {bp_p:.3f}: " + ("дисперсия ошибок постоянна" if bp_p > 0.05 else
                                   "ошибка зависит от величины прогноза; попробуйте логарифм целевой переменной"),
        "Нормальность остатков (Харке–Бера)":
            f"p = {jb_p:.3f}: " + ("нормальность не отвергается" if jb_p > 0.05 else
                                   "остатки не нормальны; p-value коэффициентов приблизительны"),
        "Автокорреляция (Дарбин–Уотсон)":
            f"DW = {dw:.2f}: " + ("в норме" if 1.5 < dw < 2.5 else "соседние остатки связаны")
            + ". Имеет смысл, только если строки упорядочены по времени",
    }

    ranges = {c: (float(X[c].min()), float(X[c].max())) for c in prep.numeric_cols}
    test_frame = pd.DataFrame({"факт": y_true, "прогноз": y_pred})
    return ModelReport(features, final, metrics, test_frame, steps, diagnostics, prep, ranges)


def coefficients_table(report: ModelReport) -> pd.DataFrame:
    r = report.result
    ci = r.conf_int()
    return pd.DataFrame({
        "коэффициент": r.params,
        "станд. ошибка": r.bse,
        "t": r.tvalues,
        "p-value": r.pvalues,
        "95% от": ci[0],
        "95% до": ci[1],
    })


def equation(report: ModelReport, digits: int = 4) -> str:
    p = report.result.params
    left = f"ln({report.prepared.target})" if report.prepared.log_target else report.prepared.target
    terms = [f"{p['const']:.{digits}g}"]
    for name in report.features:
        b = p[name]
        sign = "−" if b < 0 else "+"
        terms.append(f"{sign} {abs(b):.{digits}g}·[{name}]")
    return f"{left} = " + " ".join(terms)


# ------------------------------------------------------ прогноз

def input_fields(report: ModelReport) -> tuple[list[str], dict[str, list[str]]]:
    """Какие поля показывать в форме: исходные колонки, которые остались в модели."""
    nums = [c for c in report.prepared.numeric_cols if c in report.features]
    cats = {}
    for col, cats_list in report.prepared.categorical_cols.items():
        if any(report.prepared.dummy_map.get(f, (None,))[0] == col for f in report.features):
            cats[col] = cats_list
    return nums, cats


def predict(report: ModelReport, values: dict[str, object], alpha: float = 0.05) -> dict:
    prep = report.prepared
    row = {}
    for f in report.features:
        if f in prep.dummy_map:
            col, cat = prep.dummy_map[f]
            row[f] = 1.0 if str(values.get(col)) == cat else 0.0
        else:
            row[f] = float(values[f])
    x = sm.add_constant(pd.DataFrame([row])[report.features], has_constant="add")
    frame = report.result.get_prediction(x).summary_frame(alpha=alpha)
    point = float(frame["mean"].iloc[0])
    lo, hi = float(frame["obs_ci_lower"].iloc[0]), float(frame["obs_ci_upper"].iloc[0])
    if prep.log_target:
        point, lo, hi = np.exp(point), np.exp(lo), np.exp(hi)

    warnings = []
    for c, (mn, mx) in report.ranges.items():
        if c in row and not (mn <= row[c] <= mx):
            warnings.append(f"«{c}» = {row[c]:g} вне диапазона обучающих данных [{mn:g}; {mx:g}], "
                            "прогноз ненадёжен")
    return {"прогноз": point, "от": lo, "до": hi, "предупреждения": warnings}


# ------------------------------------------------------ факторный анализ

def kmo(R: np.ndarray) -> float:
    """Мера Кайзера–Мейера–Олкина по корреляционной матрице."""
    P = np.linalg.pinv(R)
    d = np.sqrt(np.outer(np.diag(P), np.diag(P)))
    A = -P / d                      # частные корреляции
    off = ~np.eye(len(R), dtype=bool)
    r2, a2 = (R[off] ** 2).sum(), (A[off] ** 2).sum()
    return float(r2 / (r2 + a2))


def bartlett(R: np.ndarray, n: int) -> tuple[float, float]:
    """Критерий сферичности Бартлетта: H0 — корреляционная матрица единичная."""
    from scipy.stats import chi2
    p = len(R)
    sign, logdet = np.linalg.slogdet(R)
    if sign <= 0:   # вырожденная матрица: переменные линейно зависимы, связь заведомо есть
        return float("inf"), 0.0
    stat = -(n - 1 - (2 * p + 5) / 6) * logdet
    return float(stat), float(chi2.sf(stat, p * (p - 1) / 2))


def factor_analysis(X: pd.DataFrame, n_factors: int | None = None) -> dict:
    """KMO, критерий Бартлетта и нагрузки факторов (varimax) по числовым колонкам."""
    from sklearn.decomposition import FactorAnalysis

    data = X.loc[:, X.std() > 0].dropna()
    if data.shape[1] < 3:
        raise ValueError("Для факторного анализа нужно минимум 3 числовые колонки")

    R = np.corrcoef(data.values, rowvar=False)
    chi2_stat, bart_p = bartlett(R, len(data))
    eigen = np.sort(np.linalg.eigvalsh(R))[::-1]
    if n_factors is None:
        n_factors = max(1, int((eigen > 1).sum()))  # критерий Кайзера

    Z = (data - data.mean()) / data.std()
    fa = FactorAnalysis(n_components=n_factors, rotation="varimax" if n_factors > 1 else None,
                        random_state=0).fit(Z.values)
    loadings = pd.DataFrame(fa.components_.T, index=data.columns,
                            columns=[f"Ф{i + 1}" for i in range(n_factors)])
    return {
        "bartlett_chi2": chi2_stat, "bartlett_p": bart_p, "kmo": kmo(R),
        "eigenvalues": eigen, "n_factors": n_factors, "loadings": loadings,
        "cum_variance": float((loadings.values ** 2).sum() / data.shape[1]),
    }
