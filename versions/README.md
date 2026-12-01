# Версии CDR

| Версия | Путь | Дата | Состав | Статус |
|--------|------|------|--------|--------|
| V0 | `V0/latex/` | 19.10.2026, коммит 85f496b | главы I–VII, рисунки без префикса YVS | архив |
| V1 | `V1/latex/`, `V1/latex-single/` | 22.10.2026, тег `v1.0` (fd44610) | главы I–VII | отправлено Н. Н. Николаеву, не меняется |
| V2 | `V2/latex/`, `V2/latex-single/` | 01.12.2026, тег `v2.0` | главы I–VIII | релиз; скачивается `latex-single` |

## V0

Черновик от 19.10.2026: исходники `latex/` коммита 85f496b без изменений,
`V0/latex/main.pdf` — сборка того же коммита.

## V1

Содержимое `V1/latex/` и `V1/latex-single/` совпадает с каталогами `latex/` и
`latex-single/` тега `v1.0`; добавлены только отправленные архивы и PDF.

| Папка | Формат | Отправлено Н. Н. Николаеву | Файлы |
|-------|--------|----------------------------|-------|
| `V1/latex/` | главы в отдельных файлах | 22.10.2026, 18:07 МСК | `CDR_EDM_group.zip` — архив исходников из письма; `CDR_EDM_group.pdf` — PDF из того же письма (сборка коммита 9509b10); `main.pdf` — сборка тега `v1.0` |
| `V1/latex-single/` | все главы в одном `main.tex` | 22.10.2026, 19:20 МСК | `CDR_EDM_group.zip` — архив из письма; `main.pdf` — сборка |

В первом архиве рисунки `YVSMatrix_f1`–`f5` имеют расширение `.PNG`; в теге
`v1.0` они переименованы в `.png`, содержимое файлов совпадает.

Сборка V1 из `V1/latex/` или `V1/latex-single/`:

```bash
pdflatex main && bibtex main && pdflatex main && pdflatex main
```

## V2

Две сборки с одним и тем же текстом. В релиз `v2.0` входит `latex-single`:
один `main.tex`, `references.bib` рядом с ним (не в `bib/`) и `img/`.

| Папка | Формат | Файлы |
|-------|--------|-------|
| `V2/latex/` | главы в отдельных файлах | `main.tex`, `chapters/`, `bib/references.bib`, `img/` |
| `V2/latex-single/` | все главы в одном `main.tex`, разбитом на `\section` | `main.tex`, `references.bib`, `img/`; `CDR_EDM_group.zip` — архив этих исходников без PDF |

| Раздел | Название | Файл в `V2/latex/` |
|--------|----------|--------------------|
| I | Introduction | `chapters/01-introduction.tex` |
| II | Quasi-frozen spin at a periodic lattice | `chapters/02-qfs.tex` |
| III | NICA collider with bypasses | `chapters/03-nica-bypass.tex` |
| IV | Features of dual-purpose structure for heavy ion and light particles | `chapters/04-dual-structure.tex` |
| V | Modernized Nuclotron | `chapters/05-nuclotron.tex` |
| VI | Specialized frozen spin rings at JINR | `chapters/06-specialized-ring.tex` |
| VII | Matrix description of spin dynamics for EDM rings | `chapters/07-spinor.tex` |
| VIII | The evaluation of a minimal oscillating EDM detectable in a storage ring | `chapters/08-axion.tex` |

Раздел IV воспроизводит статью S. D. Kolokolchikov, Yu. V. Senichev,
A. E. Aksentyev, A. A. Melnikov, Nucl. Sci. Tech. 36, 210 (2025),
doi:10.1007/s41365-025-01791-4; в аннотации раздела стоит
`\cite{Kolokolchikov:2025_nst_dual}`. Раздел VIII воспроизводит статью
А. Е. Аксентьева (PEPAN Letters, в печати); исходники — в `authors/АЕАксентьев/`.

Сборка V2 из `V2/latex/` или `V2/latex-single/`:

```bash
xelatex main && bibtex main && xelatex main && xelatex main
```
