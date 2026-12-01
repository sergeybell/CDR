# check-revtex

Проверка LaTeX-дерева на соответствие документации REVTeX 4.2. Каждое правило
взято из одного из трёх документов, входящих в дистрибутив REVTeX 4.2
(CTAN, `macros/latex/contrib/revtex`), и в выводе указан раздел-источник:

| Сокращение | Документ |
|---|---|
| AG | REVTeX 4.2 Author's Guide (`auguide4-2.pdf`) |
| APS | APS Author Guide for REVTeX 4.2 (`apsguide4-2.pdf`) |
| SUM | REVTeX 4.2 Command and Options Summary (`summary4-2.pdf`) |

```bash
python support/check-revtex/check_revtex.py                       # versions/V2/latex
python support/check-revtex/check_revtex.py --latex versions/V2/latex
python support/check-revtex/check_revtex.py --latex versions/V2/latex --aps
python support/check-revtex/test_check_revtex.py                  # тесты правил
```

## Уровни

- **ERROR** — руководство требует или запрещает («must», «required», «not allowed», «incompatible», явный список конфликтующих пакетов). Код возврата 1.
- **WARNING** — руководство рекомендует («should», «should be avoided», «preferred»).
- **NOTE** — факт из руководства, не являющийся требованием.

Правила APS Author Guide (разд. III–IX) относятся к разметке рукописей,
подаваемых в журналы APS (APS, разд. I). По умолчанию их запреты выводятся как
WARNING с пометкой `[APS]`; с ключом `--aps` — как ERROR.

## Правила

| Код | Уровень | Источник | Что проверяется |
|---|---|---|---|
| `class` | ERROR | AG III.1 | класс `revtex4-2` |
| `option-unknown` | WARNING | SUM, табл. I; AG III.1 | опция класса есть в перечне опций |
| `option-journal` | WARNING | AG III.1 | задана журнальная опция (`pra`, `prl`, `prab`, …) |
| `option-layout` | WARNING | AG III.1 | задана опция `preprint`, `reprint` или `twocolumn` |
| `option-paper` | WARNING [APS] | APS II.2; SUM | формат бумаги letter (`letterpaper` — по умолчанию) |
| `option-longbib` | NOTE | SUM | `longbibliography` в 4.2 не нужна |
| `pkg-clash` | ERROR | AG II.2 | пакеты `multicol`, `cite`, `mcite`, `endfloat` |
| `pkg-float` | WARNING | AG II.2 | `float.sty` совместим с REVTeX ограниченно |
| `newfloat-preamble` | ERROR | AG II.2 | `\newfloat` только после `\begin{document}` |
| `pkg-lineno` | WARNING | AG V.7 | нумерация строк через опцию `linenumbers` |
| `bm-missing` | ERROR | AG VI.7 | `\bm` требует `\usepackage{bm}` |
| `longtable-missing` | ERROR | SUM | `longtable` требует `\usepackage{longtable}` |
| `graphics-missing` | ERROR | AG IX.1 | `\includegraphics` из `graphics`/`graphicx` |
| `amsfonts-missing` | ERROR | SUM | `\mathbb`, `\mathfrak` требуют `amsfonts`/`amssymb` |
| `begin-document` | ERROR | AG IV | есть `\begin{document}` и `\end{document}` |
| `title`, `author` | WARNING [APS] | APS III.1, III.2 | есть `\title`, `\author` |
| `maketitle` | WARNING | AG IV.8 | есть `\maketitle` |
| `after-maketitle` | ERROR | AG IV.8, IV.4 | титульные макросы и `abstract` стоят до `\maketitle` |
| `abstract-env` | ERROR [APS] | APS III.3 | аннотация — окружение `abstract` |
| `thanks-misuse` | ERROR [APS] | APS III.2 | e-mail и URL через `\email`, `\homepage`, не `\thanks` |
| `frontmatter-footnote` | ERROR [APS] | APS IV | нет `\footnote` в титульной части |
| `manual-superscript` | ERROR [APS] | APS III.2 | нет ручных верхних индексов в `\author`/`\affiliation` |
| `frontmatter-centering` | WARNING [APS] | APS III | нет центрирования в титульной части |
| `sectioning` | WARNING [APS] | APS V.1 | нет `\part`, `\chapter`, `\subparagraph` |
| `manual-xref` | ERROR [APS] | APS V.1 | ссылки на рисунки, таблицы, формулы, разделы через `\ref` |
| `ack-env` | WARNING | AG V.5; APS V.3 | благодарности — окружение `acknowledgments` |
| `counters` | ERROR [APS] | APS V.4 | счётчики не создаются и не меняются |
| `font-decl` | ERROR [APS] | APS V.5 | нет `\newfont`, `\fontfamily`, `\selectfont`, `\symbol`, … |
| `old-fonts` | WARNING [APS] | APS V.5 | нет `\rm`, `\it`, `\bf`, … |
| `lists` | ERROR [APS] | APS V.6.1 | нет окружений `list`, `trivlist` |
| `newenvironment` | ERROR [APS] | APS V.6.2 | нет `\newenvironment` |
| `boxes` | ERROR [APS] | APS V.7 | нет `\mbox`, `\parbox`, `minipage`, `\rule`, … |
| `marginpar` | ERROR [APS] | APS V.7.1 | нет `\marginpar` и его параметров |
| `low-level-def` | ERROR [APS] | APS IX; AG II.1 | нет `\def`, `\edef`, `\gdef` |
| `ams-exceptions` | ERROR [APS] | APS VI | нет `\genfrac`, `\boxed`, `\smash`, `amsthm`, `amsextra` |
| `picture` | ERROR [APS] | APS VII.1 | нет окружения `picture` |
| `custom-footnotes` | WARNING [APS] | APS IV | `\footnotemark`/`\footnotetext` только в таблицах |
| `url` | WARNING [APS] | APS IV | URL через `\url` |
| `quotes` | WARNING | AG V.2 | кавычки ``` `` '' ```, не `"` |
| `placement` | ERROR | AG XI; SUM | размещение — комбинация `htbp!` или `H` |
| `float-centering` | WARNING | AG IX.1 | нет `\centering` внутри плавающих объектов |
| `label-in-caption` | WARNING | AG IX.1, X | `\label` внутри `\caption` |
| `widetext-float` | WARNING | AG XI | `figure`/`table` не внутри `widetext` |
| `float-shortcut` | ERROR | AG XI | при `endfloats` нет макросов-сокращений для `\begin{figure}` |
| `longtable-ruled` | ERROR | AG X.3 | `longtable*` и `ruledtabular` несовместимы |
| `ruledtabular` | WARNING [APS] | APS VIII.1 | таблицы в `ruledtabular` |
| `bibstyle-body` | ERROR | AG VIII.4 | `\bibliographystyle` только в преамбуле |
| `bibstyle-override` | WARNING [APS] | SUM; APS IV | стиль библиографии не переопределён для `aps` |
| `bibtex` | WARNING [APS] | APS IV | библиография через BibTeX |
| `bbl-inline` | NOTE [APS] | APS IV | для подачи в APS `.bbl` вставляется в `main.tex` |

## Что не проверяется как нарушение

Следующее руководствами не запрещено и ошибкой не считается: размещение `[H]`
для рисунков и таблиц (SUM: «A placement option of H will allow a long table to
break across pages»; AG X.3), пакеты `float` (только WARNING по AG II.2),
`placeins`, `hyperref` (AG II.2: «REVTeX 4.2 has hooks … if hyperref is
loaded»), `\usepackage{amsmath}` вместе с опцией класса (AG VI.2), новая
страница перед `\section`, отсутствие `\date`, `\bibliographystyle` в преамбуле
(AG VIII.4).
