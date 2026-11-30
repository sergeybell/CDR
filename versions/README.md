# Версии CDR

| Версия | Где лежит | Состав |
|--------|-----------|--------|
| V1 | `latex/`, `latex-single/` (тег `v1.0`, коммит fd44610, 23.10.2026) | главы I–VII; эта версия не меняется |
| V2 | `versions/V2/` | главы V1 без изменений и глава VIII «Dual-purpose structure for heavy ions and light particles» |

Глава VIII воспроизводит на английском статью S. D. Kolokolchikov, Yu. V. Senichev,
A. E. Aksentyev, A. A. Melnikov, Features of dual-purpose structure for heavy ion and
light particles, Nucl. Sci. Tech. 36, 210 (2025), doi:10.1007/s41365-025-01791-4,
по опубликованной версии журнала.

Сборка V2 из каталога `versions/V2/`:

```bash
xelatex main && bibtex main && xelatex main && xelatex main
```