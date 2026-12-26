# Реестр покрытия заданий ЕГЭ №1–27

Источник: `ege2027/coverage_registry.py`. Этот файл генерируется автоматически.
Статусы относятся к перечисленным подтипам и форматам, а не ко всем вариантам номера.

| № | Семейство approved2027 | Подтипы | Форматы | 2027 | 2026 | perspective | verifier | Годы с картой |
|---:|---|---|---|---|---|---|---|---|
| 1 | Сопоставление дорожного графа и таблицы расстояний | weighted_graph_mapping, adjacency_matrix_isomorphism | text, tui, ods, edge_list, distance_matrix, adjacency_matrix | supported | partial | partial | runtime_independent | 2026, 2027 |
| 2 | Логическая функция и фрагмент таблицы истинности | truth_table_column_order, order63_truth_table_fragment | text, truth_table_fragment, json_fixture | supported | partial | partial | runtime_independent | 2026, 2027 |
| 3 | Реляционная база данных и связанные таблицы | relational_join_aggregate | text, csv, ods, xlsx | supported | supported | helper_only | runtime_independent | 2026, 2027 |
| 4 | Кодирование по условию Фано | binary_prefix_code, fano_minimum_additional_code_lengths | text | partial | partial | partial | runtime_independent | 2026, 2027 |
| 5 | Условное преобразование троичной записи | ternary_transform, ternary_maximum_input_for_result_over_337 | text | supported | helper_only | helper_only | runtime_independent | 2026, 2027 |
| 6 | Черепаха: периметр объединённых нарисованных отрезков | turtle_perimeter, turtle_polygon_area | text | supported | helper_only | helper_only | runtime_independent | 2026, 2027 |
| 7 | Объём звуковой или графической информации | audio_information_volume, image_information_volume, data_transfer_time, maximum_image_files_in_packet | text | supported | supported | partial | runtime_independent | 2026, 2027 |
| 8 | Комбинаторика и нумерация слов | word_index, hexadecimal_adjacent_B_count | text | supported | partial | partial | runtime_independent | 2026, 2027 |
| 9 | Обработка строк электронной таблицы | spreadsheet_row_filter | text, ods, xlsx, csv, tsv, txt | supported | supported | file_partial | test_oracle_only | 2026, 2027 |
| 10 | Информационный поиск в текстовом документе | document_chapter_word_count | text, odt | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 11 | Информационный объём и мощность алфавита | alphabet_capacity_or_storage, serial_number_max_length_byte_rounded | text | supported | supported | partial | runtime_independent | 2026, 2027 |
| 12 | Исполнение алгоритма фиксированного исполнителя — строковый редактор | string_editor, turing_machine, turing_minimum_input_search | text, structured_transition_table, target_binary, json_fixture | supported | helper_only | supported | runtime_independent | 2026, 2027 |
| 13 | IPv4: определение адреса сети по IP-адресу и маске | ipv4_network_address, number_executor_count, ipv4_prefix_from_broadcast | text | supported | supported | partial | runtime_independent | 2026, 2027 |
| 14 | Позиционные системы счисления | base_conversion, count_digits_by_value, unknown_digit_divisibility, base25_sum_digit_values_at_most_nine | text | supported | supported | partial | runtime_independent | 2026, 2027 |
| 15 | Логические выражения с делимостью и интервалом | divisibility_predicate, logic_inequality, tautology_maximum_parameter | text | supported | supported | partial | runtime_independent | 2026, 2027 |
| 16 | Рекуррентные функции и вычисление значения | recurrence, coupled_recurrence_system, step_two_recurrence_ratio | text | supported | supported | helper_only | runtime_independent | 2026, 2027 |
| 17 | Пары элементов последовательности из файла | sequence_windows | text, txt, csv | helper_only | helper_only | helper_only | runtime_independent | 2026, 2027 |
| 18 | Робот на поле с внутренними стенами | robot_grid | text, ods | supported | supported | helper_only | runtime_independent | 2026, 2027 |
| 19 | Теория игр: выигрыш первым ходом | two_heap_game_first_move, single_heap_game_first_move | text | partial | partial | partial | runtime_independent | 2026, 2027 |
| 20 | Теория игр: гарантированная победа вторым ходом | two_heap_game_second_move, single_heap_game_second_move | text | partial | partial | partial | runtime_independent | 2026, 2027 |
| 21 | Теория игр: стратегия при любом ходе соперника | two_heap_game_strategy, single_heap_game_second_turn_not_first | text | partial | partial | partial | runtime_independent | 2026, 2027 |
| 22 | Параллельные процессы и зависимости | process_schedule | text, csv, ods, xlsx | file_partial | file_partial | file_partial | test_oracle_only | 2026, 2027 |
| 23 | Анализ выполнения алгоритма / числовой исполнитель | number_executor_count, weighted_dag_shortest_path, add_last_digit_program_count | text, edge_list | supported | supported | not_ready | runtime_independent | 2026, 2027 |
| 24 | Поиск максимального числа в 18-ричной строке с разделителями | longest_valid_arithmetic_fragment, radix18_delimited_maximum_substring | text, txt | supported | file_partial | file_partial | runtime_independent | 2026, 2027 |
| 25 | Поиск чисел по маске или простым множителям | numeric_mask_divisibility, semiprime_search, composite_search_by_sum_of_distinct_prime_divisors | text | partial | partial | partial | runtime_independent | 2026, 2027 |
| 26 | Обработка числовых данных: сортировка и зарплата интернет-магазина | integer_sorting, internet_shop_monthly_salary | text, txt | supported | not_ready | supported | runtime_independent | 2026, 2027 |
| 27 | Кластеризация частиц по кинетической энергии | particle_energy_clustering, particle_clustering_legacy | text, ods, xlsx, csv | not_ready | not_ready | not_ready | not_implemented | 2026, 2027 |

## Контракт проверок

- `runtime_independent` — отдельная проверочная процедура в runtime-коде.
- `test_oracle_only` — независимые ожидаемые значения/эталонные случаи в тестах; отдельный runtime-verifier не заявлен.
- `not_implemented` — независимая проверка отсутствует.

## Границы годового покрытия

В репозитории есть карты `legacy2026`, `approved2027` и `perspective`. Нормативная карта 2025 года и E2E-доказательства по всем 27 номерам за 2025 год не обнаружены. Поэтому у каждой записи `exam_years=[2026, 2027]`, `unverified_years=[2025]`.
`perspective` — отдельная проектная карта подтипов, а не подтверждение нормативного варианта конкретного года.

## Известные ограничения

- №1: Поддерживаются явные матрицы смежности и рёбра схемы; полный перебор сверяет изоморфизм и единственность запрошенной пары. Для IN2610201 текущее чтение фото даёт DIAGNOSTIC: 11 рёбер против 12, две степени 2 против шести внешних степеней 3; нужно подтвердить ребро 2–6 и контур.
- №2: Фрагмент из трёх различных строк: перебор 24 порядков столбцов и различных наборов значений; runtime-verifier независимо проверяет формулу. Для IN2610201 подтверждён единственный порядок yzxw.
- №3: Автоматический разбор произвольной схемы и всех связей между таблицами не подтверждён.
- №4: Поддержан минимальный Fano-подтип с независимой проверкой префиксной свободы и границы Крафта.
- №5: Подтверждён Order62-подтип троичного алгоритма с поиском максимального N при минимальном R > 337.
- №6: Поддержаны отдельные периметрический подтип и подтип площади по траектории Черепахи.
- №7: Добавлен подтип подсчёта количества файлов изображения, помещающихся в пакет передачи.
- №8: Добавлен подсчёт четырёхзначных шестнадцатеричных чисел с ограничением на B и соседние нечётные цифры.
- №9: Проверен конкретный контракт строк с пятью числами; универсальная схема произвольной книги не заявляется.
- №10: Это approved2027/legacy2026 подтип. В perspective №10 является задачей IPv4.
- №11: Поддерживается расчёт максимальной длины серийного номера с округлением каждого номера до байта.
- №12: Для perspective подключён обратный поиск минимального входа с симуляцией на отражённой ленте и независимой проверкой трассы. Для IN2610201 при текущем чтении q1/1, q2/0, q2/1, q3/0, q3/1 цель 1028 недостижима: все компактированные результаты нечётны; требуется сверить эти пять ячеек. Недостижимая цель возвращает CONTRADICTION.
- №13: Добавлен IPv4-подтип восстановления максимального префикса по адресу узла и broadcast.
- №14: Добавлен точный подсчёт суммы значений цифр не выше 9 в 25-ричной записи.
- №15: Добавлен параметрический подтип проверки тождественной истинности логического выражения.
- №16: Добавлен подтип отношения рекуррентных значений с шагом 2.
- №17: Есть потоковое вычислительное ядро и brute-force verifier, но №17 не маршрутизирован в engine.solve_text.
- №18: Работает ODS-конвейер; отдельный TUI для №18 не требуется.
- №19: Поддержаны игровые состояния одной кучи с ходами вычесть 5 или разделить на 3 с округлением вниз.
- №20: Поддержан поиск диапазона начальных S для победы Пети вторым ходом, но не первым.
- №21: Поддержан поиск минимального S для победы Вани не позднее второго собственного хода, но не гарантированно первым.
- №22: Файловый подтип реализован; сложные зависимости и граничные модели требуют расширения.
- №23: Добавлен подсчёт программ числового исполнителя с командами +1 и +последняя цифра.
- №24: Сохранён старый автомат арифметических фрагментов; новый подтип ищет максимальную 18-ричную подстроку в блоках 0-9,A-H, разделяемых I-Z.
- №25: Добавлен поиск составных чисел с цифрой 6 по сумме различных простых делителей.
- №26: approved2027 поддерживает прежние шаблоны integer_sorting и отдельный потоковый подтип интернет-магазина: комиссии по C, чистая выручка, месячная минимальная зарплата, последний клиент с C=0 и максимум трёх последовательных месяцев. perspective сохраняет отдельный server_backup_log.
- №27: Файл 27.txt присутствует, но формулировка задания отсутствует; статус всех карт not_ready, решатель не запускается.

Сводка не заменяет полный T3 и доказательство решения каждого реального варианта.
