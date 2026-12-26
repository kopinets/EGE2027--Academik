# Архитектура: обзор

Приложение разделяет разбор входа, выбор карты экзамена, классификацию подтипа, вычисление
и формирование контракта результата.

## Схема слоёв

```mermaid
graph TB
    subgraph Input["1. Ввод"]
        A1[TXT / ODS / XLSX / ODT]
        A2[CLI]
        A3[TUI]
    end
    subgraph Processing["2. Разбор"]
        B1[Normalizer]
        B2[Exam Resolver]
        B3[TaskIR Classifier]
        B4[Маршрутизация]
    end
    subgraph Solving["3. Вычисление"]
        C1[Solver]
        C2[Verifier, если реализован]
    end
    subgraph Output["4. Результат"]
        D1[Solution Contract]
        D2[Renderer]
        D3[CLI / Auto / TUI]
    end
    Input --> Processing
    Processing --> Solving
    Solving --> Output
```

## Основные компоненты

| Компонент | Файл | Назначение |
|---|---|---|
| CLI | `EGE2027_V4/EGE2027.py` | Аргументы, подкоманды и запуск |
| Engine | `EGE2027_V4/ege2027/engine.py` | Классификация и маршрутизация решения |
| Registry | `EGE2027_V4/ege2027/coverage_registry.py` | Метаданные покрытия задач |
| Solvers | `EGE2027_V4/ege2027/solvers_v3.py` и модули | Алгоритмы решения |
| TUI | `EGE2027_V4/ege2027/tui_editor.py` | Ручной ввод графа |
| IO | `EGE2027_V4/ege2027/ioformats.py` | Чтение поддерживаемых форматов |

!!! info "Реестр и маршрутизатор"
    Реестр покрытия хранит сведения о статусах и возможностях задач, но фактические ветви
    маршрутизации также реализованы в `engine.py`. Наличие записи в реестре не означает,
    что любой подтип полностью поддержан.
