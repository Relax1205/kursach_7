"""Прототип веб-сервиса предиктивной аналитики. Запуск: streamlit run app.py"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import core

st.set_page_config(page_title="Предиктивная аналитика", layout="wide")
st.title("Прогноз по вашим данным")
st.caption("Прототип ВКР «Разработка интеллектуального Web-сервиса для предиктивной аналитики "
           "на основе пользовательских данных». Модель: множественная линейная регрессия (МНК).")

def fmt(x: float) -> str:
    """12 345 678 для больших чисел, 0.7349 для маленьких."""
    return f"{x:,.0f}".replace(",", " ") if abs(x) >= 1000 else f"{x:.4g}"


DATA_DIR = Path(__file__).parent / "data"
examples = sorted(p.name for p in DATA_DIR.glob("*.csv"))

# ------------------------------------------------------------ 1. данные
st.header("1. Данные")
src = st.radio("Источник", ["Загрузить файл", "Пример"], horizontal=True)
if src == "Загрузить файл":
    up = st.file_uploader("CSV или Excel", type=["csv", "xlsx", "xls"])
    if up is None:
        st.stop()
    raw, fname = up.getvalue(), up.name
else:
    fname = st.selectbox("Пример", examples)
    raw = (DATA_DIR / fname).read_bytes()

try:
    df = core.load_table(raw, fname)
except Exception as e:  # noqa: BLE001 — показываем пользователю любую ошибку чтения
    st.error(f"Не удалось прочитать файл: {e}")
    st.stop()

st.write(f"{len(df)} строк, {df.shape[1]} колонок")
st.dataframe(df.head(20), width="stretch")

# ------------------------------------------------------------ 2. настройка
st.header("2. Что прогнозируем")
profile = core.profile_columns(df)
numeric_candidates = profile.loc[profile["тип"] == core.NUMERIC, "колонка"].tolist()
if not numeric_candidates:
    st.error("В файле нет числовых колонок: прогнозировать нечего")
    st.stop()
target = st.selectbox("Целевая переменная (что прогнозировать)", numeric_candidates,
                      index=len(numeric_candidates) - 1)

with st.expander("Типы колонок (определены автоматически, можно поправить)"):
    profile = st.data_editor(
        profile, hide_index=True, width="stretch", disabled=["колонка", "уникальных", "пропусков"],
        column_config={"тип": st.column_config.SelectboxColumn(
            options=[core.NUMERIC, core.CATEGORICAL, core.SKIP_ID, core.SKIP_CONST, core.SKIP_TEXT])},
    )
roles = dict(zip(profile["колонка"], profile["тип"]))

c1, c2, c3, c4 = st.columns(4)
log_target = c1.checkbox("Логарифм целевой переменной", help="Полезно для цен: распределение скошено вправо")
drop_outliers = c2.checkbox("Убрать выбросы (1,5·IQR)")
vif_thr = c3.number_input("Порог VIF", 2.0, 100.0, 10.0, 1.0)
p_thr = c4.number_input("Порог p-value", 0.001, 0.5, 0.05, 0.01, format="%.3f")

try:
    prep = core.prepare(df, target, roles, log_target=log_target, drop_outliers=drop_outliers)
    report = core.build_model(prep, vif_threshold=vif_thr, p_threshold=p_thr)
except ValueError as e:
    st.error(str(e))
    st.stop()

for line in prep.log:
    st.write("• " + line)

tab_sel, tab_model, tab_fa, tab_pred = st.tabs(
    ["3. Отбор факторов", "4. Модель", "Факторный анализ", "5. Прогноз"])

# ------------------------------------------------------------ 3. отбор факторов
with tab_sel:
    st.subheader("Корреляция факторов с целевой переменной")
    corr = core.correlations(prep.X, prep.y)
    fig = px.bar(corr.iloc[::-1], orientation="h", labels={"value": "r Пирсона", "index": ""})
    fig.update_layout(showlegend=False, height=max(300, 22 * len(corr)))
    st.plotly_chart(fig, width="stretch")

    st.subheader("Корреляционная матрица")
    cm = prep.X.assign(**{target: prep.y}).corr()
    st.plotly_chart(px.imshow(cm, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto"),
                    width="stretch")

    st.subheader("Журнал отбора")
    st.write(f"Было факторов: {prep.X.shape[1]}, осталось: {len(report.features)}")
    if report.selection_steps:
        st.dataframe(pd.DataFrame(report.selection_steps), hide_index=True, width="stretch")
    else:
        st.write("Ни один фактор не исключён")

# ------------------------------------------------------------ 4. модель
with tab_model:
    st.subheader("Уравнение регрессии")
    st.code(core.equation(report), language=None)

    m = report.metrics
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("R² на тесте", f"{m['R2']:.3f}")
    k2.metric("R² скорректированный", f"{m['R2 скорр.']:.3f}")
    k3.metric("MAE на тесте", fmt(m["MAE"]))
    if "MAPE, %" in m:
        k4.metric("MAPE на тесте", f"{m['MAPE, %']:.1f} %")
    st.caption(f"Модель значима в целом: F = {m['F']:.1f}, p = {m['p-value F']:.2g}. "
               f"Обучение на 80 % строк, проверка на остальных 20 %; итоговая модель обучена на всех {m['n']} строках.")

    st.subheader("Коэффициенты")
    st.dataframe(core.coefficients_table(report).style.format("{:.4g}"), width="stretch")

    st.subheader("Прогноз против факта (тестовая выборка)")
    tf = report.test_frame
    fig = px.scatter(tf, x="факт", y="прогноз", opacity=0.6)
    lo, hi = float(tf.min().min()), float(tf.max().max())
    fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="идеал", line={"dash": "dash"}))
    st.plotly_chart(fig, width="stretch")

    st.subheader("Остатки")
    resid = pd.DataFrame({"прогноз": report.result.fittedvalues, "остаток": report.result.resid})
    fig = px.scatter(resid, x="прогноз", y="остаток", opacity=0.5)
    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Проверка предпосылок МНК")
    for name, text in report.diagnostics.items():
        st.write(f"**{name}**: {text}")

# ------------------------------------------------------------ факторный анализ
with tab_fa:
    st.write("Показывает, какие числовые показатели связаны общими скрытыми факторами. "
             "На модель прогноза не влияет, это отдельный аналитический блок.")
    try:
        fa = core.factor_analysis(prep.X[prep.numeric_cols])
    except Exception as e:  # noqa: BLE001
        st.info(f"Факторный анализ недоступен: {e}")
    else:
        f1, f2, f3 = st.columns(3)
        f1.metric("KMO", f"{fa['kmo']:.2f}", help="≥ 0,6 — данные пригодны для факторного анализа")
        f2.metric("Бартлетт, p", f"{fa['bartlett_p']:.2g}", help="< 0,05 — переменные связаны")
        f3.metric("Факторов (критерий Кайзера)", fa["n_factors"])
        if fa["kmo"] < 0.6:
            st.warning("KMO ниже 0,6: результаты факторного анализа на этих данных малоинформативны")
        st.write(f"Факторы объясняют {fa['cum_variance'] * 100:.0f} % общей дисперсии")
        ev = pd.DataFrame({"номер": np.arange(1, len(fa["eigenvalues"]) + 1), "собственное значение": fa["eigenvalues"]})
        fig = px.line(ev, x="номер", y="собственное значение", markers=True, title="Каменистая осыпь")
        fig.add_hline(y=1, line_dash="dash")
        st.plotly_chart(fig, width="stretch")
        st.write("Нагрузки факторов (varimax)")
        st.dataframe(fa["loadings"].style.format("{:.2f}").background_gradient(cmap="RdBu_r", vmin=-1, vmax=1),
                     width="stretch")

# ------------------------------------------------------------ 5. прогноз
with tab_pred:
    nums, cats = core.input_fields(report)
    st.write("Поля сформированы автоматически по факторам, оставшимся в модели.")
    values = {}
    with st.form("predict"):
        cols = st.columns(3)
        i = 0
        for c in nums:
            mn, mx = report.ranges[c]
            values[c] = cols[i % 3].number_input(f"{c} (в данных {mn:g}–{mx:g})",
                                                 value=float(prep.fill_values[c]))
            i += 1
        for c, options in cats.items():
            values[c] = cols[i % 3].selectbox(c, options)
            i += 1
        submitted = st.form_submit_button("Рассчитать прогноз")
    if submitted:
        res = core.predict(report, values)
        st.metric(f"Прогноз: {target}", fmt(res["прогноз"]))
        st.write(f"С вероятностью 95 % значение будет в интервале от {fmt(res['от'])} до {fmt(res['до'])}")
        for w in res["предупреждения"]:
            st.warning(w)
