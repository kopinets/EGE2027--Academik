<div align="center">

![EGE2027 — автономный решатель ЕГЭ-2027](https://raw.githubusercontent.com/kopinets/EGE2027--Academik/main/docs/assets/hero.svg)

[![CI](https://github.com/kopinets/EGE2027--Academik/actions/workflows/ci.yml/badge.svg)](https://github.com/kopinets/EGE2027--Academik/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Tests](https://img.shields.io/badge/tests-683-brightgreen)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Ubuntu-lightgrey)
![Mode](https://img.shields.io/badge/mode-offline-purple)
![License](https://img.shields.io/badge/license-MIT-green)

**📖 [Документация](https://kopinets.github.io/EGE2027--Academik/)** · **📥 [Скачать Release](https://github.com/kopinets/EGE2027--Academik/releases/latest)**

</div>

> [!IMPORTANT]
> EGE2027 работает локально на стандартной библиотеке Python 3.12: без облачных API и внешних LLM. Если условие неполное или неоднозначное, программа не угадывает ответ, а возвращает `NEEDS_INPUT` или другой диагностический статус.

## 🎯 Зачем этот проект

Условия ЕГЭ приходят в разном виде: вручную переписывать таблицы и файлы неудобно, а обычный разбор текста может перепутать подтип задания. При этом одного числа в ответе недостаточно — важно понимать, какие данные использованы и где проверить ход решения. EGE2027 объединяет чтение файлов, нормализацию условия, маршрутизацию по карте экзамена, специализированные алгоритмы и диагностический вывод.

**Инженерные принципы:** явные статусы вместо догадок · независимая проверка там, где она реализована · офлайн-исполнение · воспроизводимый разбор входных данных.

## 🚀 Быстрый старт

Рабочий каталог команд — `EGE2027_V4/`.

<details>
<summary>Windows · Python 3.12</summary>

```cmd
git clone https://github.com/kopinets/EGE2027--Academik.git
cd EGE2027--Academik\EGE2027_V4
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py auto --task 3 --file data\Faily_IN11\3.ods --question "общая выручка от продажи шоколадного зайца и овсяного печенья в Прибрежном районе за 9–15 августа"
```

</details>

<details>
<summary>Ubuntu · Python 3.12</summary>

```bash
git clone https://github.com/kopinets/EGE2027--Academik.git
cd EGE2027--Academik/EGE2027_V4
python3.12 EGE2027.py --smoke
python3.12 EGE2027.py auto --task 3 --file data/Faily_IN11/3.ods --question "общая выручка от продажи шоколадного зайца и овсяного печенья в Прибрежном районе за 9–15 августа"
```

</details>

Ожидаемый результат для примера №3:

```text
Статус: SOLVED
ОТВЕТ: 1115318
```

> [!NOTE]
> Обязательных сторонних зависимостей нет. Для интерактивного TUI на Windows установите `py -3.12 -m pip install windows-curses`.

## 🧩 Возможности

| Возможность | Что делает | Документация |
|---|---|---|
| 🧠 Текстовые решатели | Разбирают условие и выбирают алгоритм для подтипа | [Примеры](https://kopinets.github.io/EGE2027--Academik/examples/) |
| 📁 Файловые решатели | Читают ODS, XLSX, ODT и текстовые данные | [Работа с файлами](https://kopinets.github.io/EGE2027--Academik/usage/files/) |
| 🎛 TUI | Позволяет вручную ввести матрицу графа для задания №1 | [TUI](https://kopinets.github.io/EGE2027--Academik/usage/tui/) |
| ⚡ `auto` | Принимает номер задания, файл и короткий вопрос | [Режим auto](https://kopinets.github.io/EGE2027--Academik/usage/auto/) |
| 🛡 Verifier | Проверяет вычисленный результат независимым способом на поддерживаемых маршрутах | [Поток данных](https://kopinets.github.io/EGE2027--Academik/architecture/data-flow/) |
| 🗺 Карты экзамена | Разделяет `approved2027`, `legacy2026` и `perspective` | [Реестр покрытия](https://kopinets.github.io/EGE2027--Academik/coverage/registry/) |

## 🏗 Архитектура

Конвейер обработки состоит из семи этапов: от чтения исходного условия до ответа с диагностикой. Каждый этап получает явно определённые данные предыдущего слоя.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "18px", "lineColor": "#5878c9"}, "flowchart": {"nodeSpacing": 40, "rankSpacing": 45}}}%%
graph TD
    A["📥 Вход: условие + файл<br/>TXT · ODS · XLSX · ODT"] --> B["🧹 Нормализатор<br/>текст, кодировка, структура"]
    B --> C["🗺 Карта экзамена<br/>approved2027 · legacy2026 · perspective"]
    C --> D["🏷 Классификатор подтипа<br/>TaskIR: номер, параметры, слоты"]
    D --> E["🧮 Решатель<br/>специализированный алгоритм"]
    E --> F{"🛡 Верификатор<br/>независимый расчёт совпал?"}
    F -->|да| G["✅ SOLVED<br/>ответ + объяснение + код"]
    F -->|нет| H["⛔ NEEDS_INPUT / ERROR<br/>честный запрос данных"]
    style A fill:#1d2b4f,stroke:#5878c9,color:#fff
    style G fill:#1b5e20,stroke:#4caf50,color:#fff
    style H fill:#b71c1c,stroke:#ef5350,color:#fff
```

1. **Ввод — `ioformats.py`.** Читает поддерживаемые табличные и текстовые форматы, извлекает данные листов.
2. **Нормализация — `normalize.py`.** Приводит текст условия и математические обозначения к каноническому виду.
3. **Карта экзамена — `exam_map.py`.** Определяет правила нумерации, семейство задания и контракт входа/ответа.
4. **Классификация — `engine.py`, `coverage_registry.py`.** Выбирает подтип и сверяет его с реестром доступности на выбранной карте.
5. **Решение — `solvers_*.py` и `task*_*.py`.** Выполняет специализированный алгоритм для распознанного подтипа.
6. **Верификация — функции проверки в профильных модулях.** Независимо проверяет результат там, где проверка предусмотрена конкретным маршрутом; отдельного файла `verifier.py` нет.
7. **Вывод — `engine.py` (`render_solution`) и `ui.py`.** Формирует статус, ответ, шаги, предупреждения и диагностические данные.

## 📊 Покрытие заданий ЕГЭ-2027

Каждый бейдж ведёт к полной таблице покрытия варианта ИН2610201.

| № | № | № |
|---|---|---|
| [![01 CHECK](https://img.shields.io/badge/task%2001-CHECK-yellow?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![02 SOLVED](https://img.shields.io/badge/task%2002-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![03 SOLVED](https://img.shields.io/badge/task%2003-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![04 SOLVED](https://img.shields.io/badge/task%2004-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![05 SOLVED](https://img.shields.io/badge/task%2005-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![06 SOLVED](https://img.shields.io/badge/task%2006-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![07 SOLVED](https://img.shields.io/badge/task%2007-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![08 SOLVED](https://img.shields.io/badge/task%2008-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![09 SOLVED](https://img.shields.io/badge/task%2009-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![10 SOLVED](https://img.shields.io/badge/task%2010-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![11 SOLVED](https://img.shields.io/badge/task%2011-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![12 CONTRADICTION](https://img.shields.io/badge/task%2012-CONTRADICTION-orange?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![13 SOLVED](https://img.shields.io/badge/task%2013-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![14 SOLVED](https://img.shields.io/badge/task%2014-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![15 SOLVED](https://img.shields.io/badge/task%2015-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![16 SOLVED](https://img.shields.io/badge/task%2016-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![17 SOLVED](https://img.shields.io/badge/task%2017-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![18 SOLVED](https://img.shields.io/badge/task%2018-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![19 SOLVED](https://img.shields.io/badge/task%2019-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![20 SOLVED](https://img.shields.io/badge/task%2020-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![21 SOLVED](https://img.shields.io/badge/task%2021-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![22 SOLVED](https://img.shields.io/badge/task%2022-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![23 SOLVED](https://img.shields.io/badge/task%2023-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![24 SOLVED](https://img.shields.io/badge/task%2024-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |
| [![25 SOLVED](https://img.shields.io/badge/task%2025-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![26 SOLVED](https://img.shields.io/badge/task%2026-SOLVED-brightgreen?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) | [![27 NOT READY](https://img.shields.io/badge/task%2027-NOT%20READY-red?style=flat-square)](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/) |

| Сводка | Количество | Задания |
|---|---:|---|
| ✅ SOLVED | **24** | №2–11, №13–26 |
| 🟡 Сверка исходных данных | **1** | №1 — DIAGNOSTIC |
| 🟠 CONTRADICTION | **1** | №12 — таблица машины Тьюринга |
| 🔴 NOT_READY | **1** | №27 — условие отсутствует |

[Полная таблица ответов, методов и ограничений →](https://kopinets.github.io/EGE2027--Academik/coverage/tasks/)

## 🖼 Задания с картинкой

> [!TIP]
> OCR изображений намеренно не встроен: распознавание может исказить исходные данные. Для задания №1 матрица графа вводится через TUI; для задания №18 данные поля передаются через ODS. Это сохраняет контроль над исходными значениями.

## 📚 Документация

- 🎓 [Обучение с нуля](https://kopinets.github.io/EGE2027--Academik/tutorial/) — установка и первая задача.
- 📘 [CLI / TUI / auto](https://kopinets.github.io/EGE2027--Academik/usage/cli/) — команды и параметры.
- 💡 [Примеры решений](https://kopinets.github.io/EGE2027--Academik/examples/) — реальные сценарии.
- ❓ [FAQ](https://kopinets.github.io/EGE2027--Academik/faq/) — ограничения и ответы на вопросы.

## 🧪 Тесты и CI

![Inventory](https://img.shields.io/badge/inventory-683-brightgreen) ![Pytest](https://img.shields.io/badge/pytest-681%20passed%20%2F%202%20skipped-brightgreen) ![Platforms](https://img.shields.io/badge/CI-Ubuntu%20%2B%20Windows-blue)

Подтверждённый прогон: **681 passed, 2 skipped**, инвентарь — **683 записи**. CI выполняет compile/lint, pytest, project runner, inventory и CLI smoke на Ubuntu и Windows.

```bash
# Из каталога EGE2027_V4/
python3.12 -m pytest -q tests
python3.12 tools/test_runner.py
python3.12 tools/test_inventory.py tests --minimum 480 --strict
```

[Последний зелёный CI run #726](https://github.com/kopinets/EGE2027--Academik/actions/runs/51988477286)

## 🗺 Roadmap

- **v4.1:** пошаговые объяснения, тренировочный режим, сборка `.exe`.
- **v5:** веб-интерфейс, OCR изображений, расширенная база вариантов.

## 🤝 Участие

1. Добавьте воспроизводимую фикстуру входных данных в `EGE2027_V4/tests/fixtures/`.
2. Зарегистрируйте подтип и его статус в `EGE2027_V4/ege2027/coverage_registry.py`.
3. Добавьте тесты и откройте PR с описанием условия, ожидаемого результата и способа проверки.

Ошибки, предложения и обсуждение новых подтипов — в [Issues](https://github.com/kopinets/EGE2027--Academik/issues).

## ⭐ Поддержка

Если EGE2027 помог с подготовкой, поставьте ⭐ репозиторию. Это помогает другим найти проект и показывает, что инструмент востребован. Вопросы и предложения — в [Issues](https://github.com/kopinets/EGE2027--Academik/issues).

## 📜 Лицензия

MIT License — см. [LICENSE](https://github.com/kopinets/EGE2027--Academik/blob/main/LICENSE).

> [!WARNING]
> EGE2027 — инструмент для самопроверки и разбора, а не замена пониманию темы. Проверяйте соответствие исходного условия выбранной карте и подтипу. Если исходных данных недостаточно, доверяйте диагностическому статусу, а не догадке программы.
