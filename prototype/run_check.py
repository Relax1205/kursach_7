"""Прогоняет ядро на тестовых датасетах без веб-интерфейса и печатает результаты.

Запуск из папки prototype: ..\\.venv\\Scripts\\python run_check.py
"""
from pathlib import Path

import core

DATA = Path(__file__).parent / "data"
CASES = [
    ("cars_uci.csv", "цена_usd", True),
    ("students_uci.csv", "G3", False),
    # с логарифмом R² на тесте падает с 0,60 до 0,41: exp() раздувает прогноз для нетипичных районов
    ("housing_california.csv", "median_house_value", False),
]

for fname, target, log_target in CASES:
    print("=" * 80)
    print(fname, "→", target, "(ln)" if log_target else "")
    df = core.load_table((DATA / fname).read_bytes(), fname)
    prof = core.profile_columns(df)
    roles = dict(zip(prof["колонка"], prof["тип"]))
    skipped = prof[~prof["тип"].isin([core.NUMERIC, core.CATEGORICAL])]
    if len(skipped):
        print("пропущены колонки:", dict(zip(skipped["колонка"], skipped["тип"])))
    prep = core.prepare(df, target, roles, log_target=log_target)
    for line in prep.log:
        print("  ", line)
    rep = core.build_model(prep)
    print(f"факторов: было {prep.X.shape[1]}, осталось {len(rep.features)}")
    for s in rep.selection_steps:
        print(f"   − {s['фактор']}: {s['этап']}, {s['причина']}")
    m = rep.metrics
    print(f"R² тест = {m['R2']:.3f}, R² скорр. (все) = {m['R2 скорр.']:.3f}, MAE = {m['MAE']:.4g}"
          + (f", MAPE = {m['MAPE, %']:.1f} %" if "MAPE, %" in m else ""))
    print(core.equation(rep, digits=3))
    for k, v in rep.diagnostics.items():
        print(f"   {k}: {v}")

    nums, cats = core.input_fields(rep)
    values = {c: prep.fill_values[c] for c in nums}
    values.update({c: opts[0] for c, opts in cats.items()})
    res = core.predict(rep, values)
    print(f"прогноз для типичного объекта: {res['прогноз']:.4g} [{res['от']:.4g}; {res['до']:.4g}]")

    try:
        fa = core.factor_analysis(prep.X[prep.numeric_cols])
        print(f"факторный анализ: KMO = {fa['kmo']:.2f}, Бартлетт p = {fa['bartlett_p']:.2g}, "
              f"факторов = {fa['n_factors']}, объяснено {fa['cum_variance'] * 100:.0f} % дисперсии")
    except Exception as e:  # noqa: BLE001
        print("факторный анализ:", e)
