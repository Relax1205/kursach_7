"""Приводит скачанные открытые датасеты к виду, в котором их загрузил бы пользователь сервиса."""
import shutil
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent

# UCI Automobile: файл без заголовка, пропуски обозначены «?»
cars_cols = [
    "страховой_риск", "нормированные_потери", "марка", "топливо", "наддув", "дверей", "кузов",
    "привод", "расположение_двигателя", "колёсная_база", "длина", "ширина", "высота",
    "снаряжённая_масса", "тип_двигателя", "цилиндров", "объём_двигателя", "система_питания",
    "диаметр_цилиндра", "ход_поршня", "степень_сжатия", "мощность_лс", "обороты_макс_мощности",
    "расход_город_mpg", "расход_трасса_mpg", "цена_usd",
]
cars = pd.read_csv(HERE / "imports-85.data", header=None, names=cars_cols, na_values="?")
cars.to_csv(HERE / "cars_uci.csv", index=False, encoding="utf-8-sig")
print("cars_uci.csv", cars.shape)

# UCI Student Performance (португальский язык): разделитель «;», оставляем как есть,
# чтобы проверить автоопределение разделителя
shutil.copy(HERE / "_student_raw" / "student-por.csv", HERE / "students_uci.csv")
print("students_uci.csv", pd.read_csv(HERE / "students_uci.csv", sep=";").shape)

print("housing_california.csv", pd.read_csv(HERE / "housing_california.csv").shape)
