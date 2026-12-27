<div class="hero" markdown>

![EGE2027](assets/logo.svg)

</div>

# EGE2027

**Автономный решатель заданий ЕГЭ по информатике 2027.** Работает локально на Python 3.12
в Windows и Ubuntu. CLI принимает текст и файлы, `auto` обрабатывает файл вместе с коротким
вопросом, а TUI вручную переносит граф №1 и таблицу переходов машины Тьюринга №12 в структуру.

<div class="hero-badges" markdown>

![CI](https://github.com/kopinets/EGE2027--Academik/actions/workflows/ci.yml/badge.svg)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![Test inventory 683](https://img.shields.io/badge/test%20inventory-683-brightgreen)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Ubuntu-lightgrey)
![Offline](https://img.shields.io/badge/mode-offline-blueviolet)

</div>

## Ключевые возможности

<div class="grid cards" markdown>

- :material-wifi-off: **Офлайн-режим**

  Локальная обработка без облачных API и внешних LLM.

- :material-shield-check: **Явные статусы**

  `SOLVED`, `NEEDS_INPUT`, `AMBIGUOUS`, `CONTRADICTION` и другие исходы не смешиваются.

- :material-check-decagram: **Проверка результата**

  Независимый verifier используется на тех маршрутах, где он реализован.

- :material-file-table: **Файловый ввод**

  Поддерживаются форматы и подтипы, зарегистрированные для конкретной задачи.

- :material-console: **CLI и TUI**

  Пакетное решение, автоматический режим, редактор графа №1 и редактор переходов МТ №12.

- :material-map: **Карты экзамена**

  `approved2027`, `legacy2026` и `perspective` выбираются явно.

</div>

## Быстрый старт

=== "Windows"

    ```cmd
    git clone https://github.com/kopinets/EGE2027--Academik.git
    cd EGE2027--Academik\EGE2027_V4
    py -3.12 -m pip install -r requirements.txt
    py -3.12 EGE2027.py --smoke
    py -3.12 EGE2027.py auto --task 3 --file data\Faily_IN11\3.ods --question "общая выручка от продажи шоколадного зайца и овсяного печенья в Прибрежном районе за 9–15 августа"
    ```

=== "Ubuntu"

    ```bash
    git clone https://github.com/kopinets/EGE2027--Academik.git
    cd EGE2027--Academik/EGE2027_V4
    python3.12 -m pip install -r requirements.txt
    python3.12 EGE2027.py --smoke
    python3.12 EGE2027.py auto --task 3 --file data/Faily_IN11/3.ods --question "общая выручка от продажи шоколадного зайца и овсяного печенья в Прибрежном районе за 9–15 августа"
    ```

Пример результата для задания №3:

<div class="term" data-title="EGE2027 · output" markdown="1">

<span class="dots"></span>

```text
Статус: SOLVED
ОТВЕТ: 1115318
```

</div>

## Как это работает

```mermaid
graph LR
    A[Условие и файл] --> B[Нормализация]
    B --> C[TaskIR / подтип]
    C --> D[Маршрутизация]
    D --> E[Решатель]
    E --> F[Verifier, если реализован]
    F --> G[Контракт Solution]
    G --> H[CLI / Auto / TUI]
```

## Покрытие варианта ИН2610201

В релизной проверке решено 24 из 27 заданий. №1 требует сверки исходного графа,
№12 остаётся в статусе противоречия при текущем прочтении таблицы, условие №27 отсутствует.

Полная разбивка: [таблица покрытия](coverage/tasks.md).

!!! quote "Принцип проекта"
    Лучше запросить недостающие данные (`NEEDS_INPUT`), чем выдать ответ без достаточного основания.

## Начать работу

- [:material-school: Обучение с нуля](tutorial/index.md)
- [:material-book-open-variant: Руководство CLI](usage/cli.md)
- [:material-file-document-multiple: Примеры сессий](examples.md)
- [:material-frequently-asked-questions: FAQ](faq.md)
