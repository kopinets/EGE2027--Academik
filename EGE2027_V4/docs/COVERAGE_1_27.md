# Реестр покрытия заданий ЕГЭ №1–27

Источник: `ege2027/coverage_registry.py`. Этот файл генерируется автоматически.
Статусы относятся к перечисленным подтипам и форматам, а не ко всем вариантам номера.

| № | Семейство approved2027 | Подтипы | Форматы | 2027 | 2026 | perspective | verifier | Годы с картой |
|---:|---|---|---|---|---|---|---|---|
| 1 | Сопоставление дорожного графа и таблицы расстояний | weighted_graph_mapping | text, tui, ods, edge_list, distance_matrix | partial | partial | partial | runtime_independent | 2026, 2027 |
| 2 | Логическая функция и фрагмент таблицы истинности | truth_table_column_order | text, truth_table_fragment | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 3 | Реляционная база данных и связанные таблицы | relational_join_aggregate | text, csv, ods, xlsx | supported | supported | helper_only | runtime_independent | 2026, 2027 |
| 4 | Кодирование по условию Фано | binary_prefix_code | text | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 5 | Условное преобразование троичной записи | ternary_transform | text | helper_only | helper_only | helper_only | test_oracle_only | 2026, 2027 |
| 6 | Черепаха: периметр объединённых нарисованных отрезков | turtle_perimeter | text | helper_only | helper_only | helper_only | test_oracle_only | 2026, 2027 |
| 7 | Объём звуковой или графической информации | audio_information_volume, image_information_volume, data_transfer_time | text | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 8 | Комбинаторика и нумерация слов | word_index | text | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 9 | Обработка строк электронной таблицы | spreadsheet_row_filter | text, ods, xlsx, csv, tsv, txt | supported | supported | file_partial | test_oracle_only | 2026, 2027 |
| 10 | Информационный поиск в текстовом документе | document_chapter_word_count | text, odt | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 11 | Информационный объём и мощность алфавита | alphabet_capacity_or_storage | text | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 12 | Исполнение алгоритма фиксированного исполнителя — строковый редактор | string_editor, turing_machine | text, structured_transition_table | helper_only | helper_only | helper_only | runtime_independent | 2026, 2027 |
| 13 | IPv4: определение адреса сети по IP-адресу и маске | ipv4_network_address, number_executor_count | text | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 14 | Позиционные системы счисления | base_conversion, count_digits_by_value, unknown_digit_divisibility | text | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 15 | Логические выражения с делимостью и интервалом | divisibility_predicate, logic_inequality | text | supported | supported | partial | test_oracle_only | 2026, 2027 |
| 16 | Рекуррентные функции и вычисление значения | recurrence, coupled_recurrence_system | text | supported | supported | helper_only | test_oracle_only | 2026, 2027 |
| 17 | Пары элементов последовательности из файла | sequence_windows | text, txt, csv | helper_only | helper_only | helper_only | runtime_independent | 2026, 2027 |
| 18 | Робот на поле с внутренними стенами | robot_grid | text, ods | supported | supported | helper_only | runtime_independent | 2026, 2027 |
| 19 | Теория игр: выигрыш первым ходом | two_heap_game_first_move | text | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 20 | Теория игр: гарантированная победа вторым ходом | two_heap_game_second_move | text | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 21 | Теория игр: стратегия при любом ходе соперника | two_heap_game_strategy | text | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 22 | Параллельные процессы и зависимости | process_schedule | text, csv, ods, xlsx | file_partial | file_partial | file_partial | test_oracle_only | 2026, 2027 |
| 23 | Анализ выполнения алгоритма / числовой исполнитель | number_executor_count, weighted_dag_shortest_path | text, edge_list | supported | supported | not_ready | test_oracle_only | 2026, 2027 |
| 24 | Поиск максимального числа в 18-ричной строке с разделителями | longest_valid_arithmetic_fragment, radix18_delimited_maximum_substring | text, txt | file_partial | file_partial | file_partial | runtime_independent | 2026, 2027 |
| 25 | Поиск чисел по маске или простым множителям | numeric_mask_divisibility, semiprime_search | text | partial | partial | partial | test_oracle_only | 2026, 2027 |
| 26 | Обработка целочисленной информации с использованием сортировки | integer_sorting | text, txt | supported | not_ready | supported | runtime_independent | 2026, 2027 |
| 27 | Кластеризация частиц по кинетической энергии | particle_energy_clustering, particle_clustering_legacy | text, ods, xlsx, csv | supported | not_ready | file_partial | test_oracle_only | 2026, 2027 |

## Контракт проверок

- `runtime_independent` — отдельная проверочная процедура в runtime-коде.
- `test_oracle_only` — независимые ожидаемые значения/эталонные случаи в тестах; отдельный runtime-verifier не заявлен.
- `not_implemented` — независимая проверка отсутствует.

## Границы годового покрытия

В репозитории есть карты `legacy2026`, `approved2027` и `perspective`. Нормативная карта 2025 года и E2E-доказательства по всем 27 номерам за 2025 год не обнаружены. Поэтому у каждой записи `exam_years=[2026, 2027]`, `unverified_years=[2025]`.
`perspective` — отдельная проектная карта подтипов, а не подтверждение нормативного варианта конкретного года.

## Известные ограничения

- №1: TUI вводит матрицу расстояний, степени буквенных вершин и вопрос; ODS поддерживает загрузку/сохранение. Сопоставление основано на степенях и наличии запрошенных дорог; OCR/извлечение полного исходного графа из рисунка не заявлено, неоднозначность не угадывается.
- №2: Покрытие ограничено распознаваемыми логическими выражениями и фрагментами таблицы.
- №3: Автоматический разбор произвольной схемы и всех связей между таблицами не подтверждён.
- №4: Поддерживается проверенное подмножество формулировок и ограничений кодов.
- №5: Подтверждён троичный подтип; другие варианты преобразования требуют отдельной реализации.
- №6: Поддерживается описанный набор команд и подсчёт уникальных нарисованных отрезков.
- №7: Статус покрывает перечисленные аудио-, графические и передаточные подтипы, а не любые задачи на информацию.
- №8: Поддерживается ограниченное подмножество ограничений на слова и их порядок.
- №9: Проверен конкретный контракт строк с пятью числами; универсальная схема произвольной книги не заявляется.
- №10: Это approved2027/legacy2026 подтип. В perspective №10 является задачей IPv4.
- №11: Поддерживаются проверенные подтипы хранения идентификаторов и мощности алфавита.
- №12: В approved2027 реализован строковый редактор. Машина Тьюринга относится к perspective и не подключена в CLI.
- №13: В perspective №13 — числовой исполнитель; основной approved2027 подтип — IPv4.
- №14: Подтверждены отдельные подтипы точной целочисленной арифметики и поиска цифры/параметра.
- №15: Поддерживается параметризованное подмножество предикатов; произвольные кванторы не заявляются.
- №16: Проверено сопряжённое рекуррентное семейство и отдельный старый подтип; не все возможные системы.
- №17: Есть потоковое вычислительное ядро и brute-force verifier, но №17 не маршрутизирован в engine.solve_text.
- №18: Работает ODS-конвейер; отдельный TUI для №18 не требуется.
- №19: Поддерживаются отдельные контракты игры с двумя кучами.
- №20: Поддерживаются отдельные контракты игры с двумя кучами.
- №21: Поддерживаются отдельные контракты игры с двумя кучами.
- №22: Файловый подтип реализован; сложные зависимости и граничные модели требуют расширения.
- №23: В approved2027 поддерживается числовой исполнитель. Weighted DAG — отдельный perspective-подтип без engine solver.
- №24: Сохранён конечный автомат арифметических фрагментов; новый подтип обрабатывает 18-ричные подстроки из цифр 0–9 и A–H, разделяемые I–Z, с независимой проверкой.
- №25: Поддерживаются маски с делимостью и отдельный поиск полупростых чисел.
- №26: approved2027 поддерживает шесть явно распознаваемых параметризованных шаблонов: делимость суммы пар, ограничение разности пар, делимость произведения троек, экстремальная сумма пары, инверсии и элементы выше среднего. Это не универсальный решатель всех вариантов №26; legacy2026 остаётся not_ready, perspective использует отдельный server_backup_log.
- №27: approved2027 использует однострочный контракт; legacy2026 — отдельный двухстрочный, пока unsupported.

Сводка не заменяет полный T3 и доказательство решения каждого реального варианта.
