# Установка

## Требования

- Python 3.12 или новее.
- Git.
- Windows 10+ или Ubuntu 20.04+.

## 1. Клонировать репозиторий

=== "Windows"

    ```cmd
    git clone https://github.com/kopinets/EGE2027--Academik.git
    cd EGE2027--Academik\EGE2027_V4
    ```

=== "Ubuntu"

    ```bash
    git clone https://github.com/kopinets/EGE2027--Academik.git
    cd EGE2027--Academik/EGE2027_V4
    ```

## 2. Установить зависимости приложения

!!! important "Путь важен"
    Приложение и его `requirements.txt` находятся в `EGE2027_V4/`. Установка документационных
    зависимостей из корневого `requirements.txt` для запуска решателя не требуется.

=== "Windows"

    ```cmd
    py -3.12 -m pip install -r requirements.txt
    ```

=== "Ubuntu"

    ```bash
    python3.12 -m pip install -r requirements.txt
    ```

В приложении нет обязательных сторонних runtime-зависимостей; `windows-curses` указан
условно для Windows TUI.

## 3. Проверить запуск

Аргумент `--version` в CLI не реализован. Для проверки реального маршрута CLI используй
поддерживаемый флаг `--smoke`.

=== "Windows"

    ```cmd
    py -3.12 EGE2027.py --smoke
    ```

=== "Ubuntu"

    ```bash
    python3.12 EGE2027.py --smoke
    ```

<div class="term" data-title="expected output" markdown="1">

<span class="dots"></span>

```text
CLI smoke: OK (approved2027 №13, ответ 336)
```

</div>

!!! failure "Если команда не запускается"
    Проверь `python --version` или `py -3.12 --version`. На Windows используй launcher `py -3.12`,
    на Ubuntu — `python3.12`.
