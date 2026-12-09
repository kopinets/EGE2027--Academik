# Архитектура EGE2027

```mermaid
flowchart TD
    A["CLI / stdin / file path"] --> B["Text normalization"]
    B --> C["Task detection + parameter extraction"]
    C --> D["Task-specific input model"]
    D --> E["Deterministic solver"]
    E --> F["Independent verifier / invariants"]
    F --> G["Solution model"]
    G --> H["Explanation + formulas"]
    G --> I["Generated Python template"]
    I --> J["AST allowlist + compile"]
    J --> K["verify_code: own generated artifact"]
    G --> L["CLI renderer"]
    M["CSV / TSV / ODS / XLSX / ODT / TXT loaders"] --> D
    N["Catalog + coverage + tests"] -. "status gates" .-> C
    N -. "status gates" .-> E
```

## Слои

1. **CLI** — аргументы командной строки, stdin, интерактивный режим, каталог.
2. **Нормализация и классификация** — нормализация русскоязычного текста, определение номера и извлечение явных параметров.
3. **Загрузчики** — чтение табличных и текстовых файлов без сетевых зависимостей.
4. **Решатели** — детерминированные алгоритмы для явно поддерживаемых подтипов.
5. **Проверка** — независимые инварианты, brute-force oracle на малых входах, тесты и проверка собственного generated code.
6. **Представление** — единая модель результата, формулы, объяснение, код и честный статус.

## Границы доверия

Условие и входные файлы считаются данными, а не исполняемыми инструкциями. Произвольный код из них не запускается. `verify_code` предназначен только для регрессионной проверки шаблонов, которые генерирует сам проект; это не универсальная sandbox-среда.

## Статусы

`supported` допустим только после извлечения входа, E2E, codegen-exec и минимального набора тестов. `helper_only` означает наличие отдельного вычислительного ядра без полного пользовательского конвейера. Подробная матрица находится в `COVERAGE_1_27.md`.
