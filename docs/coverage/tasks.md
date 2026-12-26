# Покрытие заданий

## Вариант ИН2610201

| № | Статус | Ответ | Метод |
|---:|---|---:|---|
| 1 | :material-alert: <span class="badge-check">DIAGNOSTIC</span> | — | Сопоставление графа; требуется сверка исходного изображения |
| 2 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `yzxw` | Перестановка столбцов таблицы истинности |
| 3 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `1115318` | Соединение трёх таблиц |
| 4 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `15` | Дополнение кода Фано |
| 5 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `96` | Троичный алгоритм |
| 6 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `45430` | Площадь фигуры черепахи |
| 7 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `114` | Подсчёт файлов в пакете |
| 8 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `52466` | Подсчёт шестнадцатеричных чисел |
| 9 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `365003` | Анализ таблицы |
| 10 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `40` | Поиск в тексте |
| 11 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `21` | Упаковка серийного номера |
| 12 | :material-alert: <span class="badge-check">CONTRADICTION</span> | — | Машина Тьюринга; требуется сверка таблицы |
| 13 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `893` | Расчёт IP-маски |
| 14 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `15` | Сумма цифр в системе с основанием 25 |
| 15 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `48239` | Логика с параметром |
| 16 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `752` | Рекуррентное соотношение |
| 17 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `98 19084` | Анализ пар последовательности |
| 18 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `2463 764` | Динамика робота с препятствиями |
| 19 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `61` | Теория игр |
| 20 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `62 185` | Теория игр |
| 21 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `67` | Теория игр |
| 22 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `12` | Параллельные процессы |
| 23 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `59` | Числовой исполнитель |
| 24 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `33190170` | Поиск подстрок в системе с основанием 18 |
| 25 | :material-check-circle: <span class="badge-solved">SOLVED</span> | Таблица из 5 строк | Сумма простых делителей |
| 26 | :material-check-circle: <span class="badge-solved">SOLVED</span> | `863596 7729359` | Транзакции интернет-магазина |
| 27 | :material-close: <span class="badge-none">NOT_READY</span> | — | Условие отсутствует |

**Итог релизной проверки: 24/27 заданий решены.** №1 и №12 требуют проверки исходных данных;
№27 не готово из-за отсутствующего условия.

## Карта покрытия

```mermaid
graph LR
    R[EGE2027 · 27 задач] --> S[SOLVED · 24]
    R --> D[DIAGNOSTIC / CONTRADICTION · 2]
    R --> N[NOT_READY · 1]
    S --> F[Файловые маршруты]
    S --> T[Текстовые маршруты]
```
