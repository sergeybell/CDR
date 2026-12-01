# CDR — вклад группы EDM (INR RAS) в SPRINT@NICA

Conceptual Design Report по поиску электрического дипольного момента (EDM)
лёгких ядер и связанных экспериментам на комплексе NICA. Текст готовит группа
из ИЯИ РАН (с соавторами из MIPT, MEPhI, ИТФ, ОИЯИ) в формате, удобном для
включения в общий CDR коллаборации.

Документ собран в **REVTeX 4.2** (стиль APS): так же оформляют статьи для
Physical Review, поэтому библиография, цитирования и вёрстка совместимы с тем,
что принято в HEP/accelerator community. Общий `.bib` сверяется с
[INSPIRE HEP](https://inspirehep.net).

## Структура репозитория

```
CDR/
├── authors/      исходники соавторов
├── support/      скрипты проверки и выгрузки в Word
└── versions/     версии CDR: V0, V1, V2 (см. versions/README.md)
```

### `versions/` — версии CDR

| Версия | Путь | Дата | Статус | PDF |
|--------|------|------|--------|-----|
| V0 | `versions/V0/latex/` | 19.10.2026 | архив | `versions/V0/latex/main.pdf` |
| V1 | `versions/V1/latex/`, `versions/V1/latex-single/` | 22.10.2026, тег `v1.0` | отправлено Н. Н. Николаеву, не меняется | `versions/V1/latex/main.pdf` |
| V2 | `versions/V2/latex/`, `versions/V2/latex-single/` | 01.12.2026, тег `v2.0` | релиз; скачивается `latex-single` | `versions/V2/latex-single/main.pdf` |

Каждая версия собирается из своего каталога: `main.tex`, `chapters/`, `img/`,
`bib/references.bib` (в `latex-single/` — один `main.tex` и `references.bib` рядом с ним).
Состав глав и команды сборки — в [`versions/README.md`](versions/README.md).

### `authors/`
Исходники от авторов (Word, PDF, черновики рисунков). Каждая папка — материалы
одного человека; их не правят «на месте», а переносят в текущую версию
(`versions/V2/latex/`). Рисунки при переносе получают префикс `YVS`.

### `support/` — вспомогательные скрипты

По умолчанию скрипты работают с `versions/V2/latex/`; другой каталог задаётся
ключом `--latex`.

| Скрипт | Зачем |
|--------|--------|
| `check-revtex/` | не сломать соглашения REVTeX/APS (класс, пакеты, `\bibliography`) |
| `check-references/` | все `\cite` резолвятся; записи из INSPIRE совпадают с экспортом |
| `check-figures/` | у рисунков есть `\label`, на них есть `\ref`, файлы лежат в `img/` |
| `tex-to-docx/` | выгрузка в Word (`versions/V2/CDR_V2.docx`) для правок вне LaTeX |

Почему важен REVTeX: один стиль с журнальными статьями группы, предсказуемая
библиография (natbib + `apsrev`), меньше сюрпризов при слиянии с общим CDR.
Ключи работ из INSPIRE берём как в BibTeX-экспорте; если работы там нет —
помечаем `% Not in INSPIRE` и даём понятный локальный ключ.

```bash
python support/check-revtex/check_revtex.py
python support/check-references/check_references.py
python support/check-figures/check_figures.py
python support/tex-to-docx/build_docx.py
```
