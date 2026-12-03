# CI и локальная проверка

## Полный локальный прогон

Из каталога `EGE2027_V3`:

```powershell
py -3.12 -m compileall -q .
py -3.12 tools/lint_stdlib.py
py -3.12 -m unittest discover -s tests -v
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py catalog
```

Команда `--selftest` эквивалентна запуску существующего набора `unittest` через CLI:

```powershell
py -3.12 EGE2027.py --selftest
```

## Матрица CI

Workflow `.github/workflows/ci.yml` запускает compileall, AST lint, весь unittest-набор и CLI smoke на Python 3.10, 3.11, 3.12, 3.13 под Ubuntu и Windows.

## Релиз

Workflow `.github/workflows/release.yml` запускается по тегу `v*`. Он повторно выполняет проверки, формирует `EGE2027_V4.zip`, SHA-256 и манифест файлов, затем публикует GitHub Release.

Тег `v4.0.0` нельзя создавать до зелёного CI и подтверждения владельца.
