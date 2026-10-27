# Тестовые наборы данных

| Файл | Строк | Что прогнозируем | Источник |
|---|---|---|---|
| cars_uci.csv | 205 | цена_usd | UCI Machine Learning Repository, Automobile (1985). Заголовки переведены на русский, остальное без изменений |
| students_uci.csv | 649 | G3 (итоговая оценка по 20-балльной шкале) | UCI, Student Performance, файл student-por.csv (Cortez & Silva, 2008). Разделитель «;» оставлен специально |
| housing_california.csv | 20 640 | median_house_value | California Housing (перепись США 1990), версия из репозитория ageron/handson-ml2 с категорией ocean_proximity и пропусками |

Наборы UCI распространяются по лицензии CC BY 4.0, при использовании в тексте ВКР нужна ссылка:

- Schlimmer J. Automobile [Dataset]. UCI Machine Learning Repository, 1985. https://doi.org/10.24432/C5B01C
- Cortez P. Student Performance [Dataset]. UCI Machine Learning Repository, 2008. https://doi.org/10.24432/C5TG7T
- Pace R. K., Barry R. Sparse spatial autoregressions // Statistics & Probability Letters. 1997. Vol. 33, No. 3. P. 291–297 (California Housing)

DOI проверить на странице датасета перед вставкой в список литературы.

Российского открытого датасета по квартирам с ценами в свободном доступе быстро найти не удалось. Варианты на потом: выгрузка с портала открытых данных, обезличенная выгрузка слушателей ДПО (спросить руководителя), собственный сбор объявлений (проверить условия использования площадок).

Пересобрать файлы: `..\..\.venv\Scripts\python prepare_datasets.py` из этой папки.
