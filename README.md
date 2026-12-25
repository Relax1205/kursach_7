# Курсовая работа ПКСП: проектирование веб-сервиса полуавтоматизированного учёта лицензий ПО

Дицель Н. С., ИКБО-11-23, РТУ МИРЭА, 2026.

| Путь | Что это |
|---|---|
| [Отчёт_А4/](Отчёт_А4/) | итоговый отчёт в PDF и DOCX, титульный лист и лист задания, крупные рисунки в SVG |
| [docs/diagrams/](docs/diagrams/) | исходники схем: PlantUML (UML, C4), Ramus (IDEF0), BPMN 2.0, DBML (физическая модель) |
| [docs/model/](docs/model/) | модель учёта лицензий и контрольный пример для приложения Б |
| [docs/mockups/](docs/mockups/) | макеты экранов на HTML и CSS |
| [docs/report/](docs/report/) | сборщик отчёта (python-docx, затем Word для SVG и PDF) |
| [docs/tools/](docs/tools/) | вёрстка рисунков и экспорт схем |

## IDEF0

Откройте [04_05_idef0.rsf](docs/diagrams/04_05_idef0.rsf) в Ramus: контекст A-0, декомпозиция A0 и лист A3 «Проверить правила».
Экспорт листов: `.venv\Scripts\python docs\build_diagrams.py idef0`. Папку Ramus задаёт переменная `RAMUS_HOME`
(по умолчанию `C:\Program Files (x86)\Ramus`).

## Сборка

Нужны Word 2019+, Ramus, Node.js (`npm install` в `docs`) и каталог `tools` с Java, Graphviz и plantuml.jar.

```
.venv\Scripts\python docs\build_diagrams.py
.venv\Scripts\python docs\report\make.py --skip-diagrams
```

Сборка создаёт страницы 1–2 без подписи. В сданном PDF они заменены подписанными листами из
`Отчёт_А4\ТЛ и ЛЗ_Дицель_НС_ИКБО-11-23.pdf`.
