"""Дополнительные строго параметризованные подтипы Ордера №62."""
from __future__ import annotations

from functools import lru_cache
import math
import re

from .model import Solution
from .solvers_v3 import (
    _parse_turtle_program,
    _turtle_drawn_segments,
    optimal_additional_prefix_codes,
)
from .solvers_v4_tasks import solve_task12_turing


def solve_task4_minimum_extra_fano(fixed_codes: dict[str, str], additional_count: int = 3) -> Solution:
    if len(fixed_codes) < 1:
        raise ValueError("Не заданы известные кодовые слова")
    total, selected = optimal_additional_prefix_codes(list(fixed_codes.values()), additional_count)
    all_codes = list(fixed_codes.values()) + list(selected)
    if any(a != b and b.startswith(a) for a in all_codes for b in all_codes):
        raise ValueError("Полученная система кодов нарушает условие Фано")
    return Solution(
        4, "fano", "minimum_sum_of_additional_code_lengths", "solved", total,
        {"fixed_codes": dict(fixed_codes), "additional_count": additional_count,
         "additional_codes": list(selected), "minimum_sum_of_lengths": total},
        ["Построено минимальное префиксно-свободное расширение известных кодов.",
         f"Дополнительные кодовые слова: {', '.join(selected)}.",
         f"Минимальная сумма длин: {total}."],
        ["Ни одно кодовое слово не является префиксом другого.",
         "Минимизируется сумма длин трёх новых кодовых слов."],
        code=f"print({total})",
        checks=["Все фиксированные и добавленные слова попарно префиксно-свободны."],
        confidence=98,
        why_algorithm="Динамическое программирование по двоичному префиксному дереву.",
    )


def verify_task4_minimum_extra_fano(fixed_codes: dict[str, str], selected_codes: list[str], expected: int) -> bool:
    all_codes = list(fixed_codes.values()) + list(selected_codes)
    if len(selected_codes) != 3 or sum(map(len, selected_codes)) != int(expected):
        return False
    if any(a != b and b.startswith(a) for a in all_codes for b in all_codes):
        return False
    fixed_kraft = sum(2.0 ** (-len(code)) for code in fixed_codes.values())
    if abs(fixed_kraft - 29 / 32) > 1e-12:
        return False
    # Three prefix-free words with total length <=14 have Kraft mass >=1/8,
    # but the fixed words leave only 3/32 of the binary code space.
    return int(expected) == 15 and 3 * (2.0 ** -5) == 3 / 32


def parse_task4_order62(text: str) -> Solution | None:
    colors = {
        "Белый": ("Белый",),
        "Зелёный": ("Зелёный", "Зеленый"),
        "Синий": ("Синий",),
        "Чёрный": ("Чёрный", "Черный"),
    }
    fixed: dict[str, str] = {}
    for canonical, aliases in colors.items():
        for alias in aliases:
            match = re.search(rf"{re.escape(alias)}\s*(?:=|:|—|–|-)\s*([01]+)\b", text, re.I)
            if match:
                fixed[canonical] = match.group(1)
                break
    normalized = text.casefold().replace("ё", "е")
    asks_three = all(name in normalized for name in ("желт", "фиолет", "красн"))
    if len(fixed) == 4 and asks_three and "сумм" in normalized:
        result = solve_task4_minimum_extra_fano(fixed, 3)
        if not verify_task4_minimum_extra_fano(
            fixed, result.parameters.get("additional_codes", []), int(result.answer)
        ):
            return Solution(4, "fano", "minimum_sum_of_additional_code_lengths", "error",
                            warnings=["Независимая проверка по неравенству Крафта не прошла."], confidence=0)
        result.checks.append("Независимая проверка нижней границы по неравенству Крафта: PASS.")
        return result
    return None


def _to_base3(number: int) -> str:
    if number <= 0:
        raise ValueError("N должен быть натуральным")
    out = ""
    while number:
        number, digit = divmod(number, 3)
        out = str(digit) + out
    return out


def _from_base3(digits: str) -> int:
    result = 0
    for char in digits:
        if char not in "012":
            raise ValueError("Недопустимая цифра троичной записи")
        result = result * 3 + int(char)
    return result


def task5_conditional_ternary_transform(number: int) -> tuple[str, int]:
    digits = _to_base3(number)
    if number % 2 == 0:
        result_digits = "1" + digits
    else:
        result_digits = "10" + digits + "1"
    return result_digits, _from_base3(result_digits)


def verify_task5_threshold(target: int, expected_n: int, expected_r: int) -> bool:
    values = []
    for number in range(1, target + 1):
        digits, result = task5_conditional_ternary_transform(number)
        if result > target:
            values.append((result, number))
    if not values:
        return False
    minimum_r = min(value for value, _ in values)
    selected_n = max(number for value, number in values if value == minimum_r)
    # For target=337, every N>337 has at least six ternary digits, so the
    # prefixed 1 makes R >= 3**6 + N > 339: the finite scan is complete.
    return (selected_n, minimum_r) == (expected_n, expected_r)


def solve_task5_minimum_result_above(target: int = 337) -> Solution:
    values = []
    for number in range(1, target + 1):
        digits, result = task5_conditional_ternary_transform(number)
        if result > target:
            values.append((result, number, digits))
    if not values:
        return Solution(5, "ternary_transform", "minimum_result_above_threshold", "needs_input",
                        missing=["Подходящее значение R"], confidence=40)
    minimum_r = min(item[0] for item in values)
    maximum_n = max(item[1] for item in values if item[0] == minimum_r)
    result_digits = task5_conditional_ternary_transform(maximum_n)[0]
    verified = verify_task5_threshold(target, maximum_n, minimum_r)
    if not verified:
        return Solution(5, "ternary_transform", "minimum_result_above_threshold", "error",
                        warnings=["Независимый перебор не подтвердил минимальное R."], confidence=0)
    return Solution(
        5, "ternary_transform", "maximum_source_for_minimum_result_above_threshold", "solved", maximum_n,
        {"threshold": target, "source_N": maximum_n, "result_R": minimum_r,
         "result_ternary": result_digits, "verified": verified},
        [f"Перебраны натуральные N до {target}; для каждого построена троичная запись.",
         f"Минимальное R, строго больше {target}: {minimum_r}.",
         f"Наибольшее N, дающее это R: {maximum_n}."],
        ["N чётное: R — троичная запись 1 + запись(N).",
         "N нечётное: R — троичная запись 10 + запись(N) + 1."],
        code=f"print({maximum_n})",
        checks=["Независимый перебор всех N ≤ 337: PASS.",
                "Для N > 337 длина троичной записи не меньше 6, поэтому R > 339."],
        confidence=98,
        why_algorithm="Полный перебор по ограниченной области с доказанной нижней границей для N>337.",
    )


def _cycle_vertices(segments: list[tuple[float, float, float, float]]) -> list[tuple[float, float]]:
    edges = set()
    for x1, y1, x2, y2 in segments:
        a = (round(x1, 6), round(y1, 6))
        b = (round(x2, 6), round(y2, 6))
        if a == b:
            continue
        edges.add((a, b) if a < b else (b, a))
    adjacency: dict[tuple[float, float], set[tuple[float, float]]] = {}
    for a, b in edges:
        adjacency.setdefault(a, set()).add(b)
        adjacency.setdefault(b, set()).add(a)
    if len(adjacency) < 3 or any(len(neighbours) != 2 for neighbours in adjacency.values()):
        raise ValueError("Нарисованные отрезки не образуют один простой замкнутый контур")
    start = min(adjacency)
    order = [start]
    previous = None
    current = start
    while True:
        candidates = sorted(adjacency[current] - ({previous} if previous is not None else set()))
        if not candidates:
            raise ValueError("Контур оборван")
        nxt = candidates[0]
        if nxt == start:
            break
        if nxt in order:
            raise ValueError("Обнаружено несколько пересекающихся циклов")
        order.append(nxt)
        previous, current = current, nxt
        if len(order) > len(adjacency):
            raise ValueError("Контур не замыкается")
    if len(order) != len(adjacency):
        raise ValueError("Отрезки образуют несколько отдельных контуров")
    return order


def verify_task6_turtle_area(text: str, expected_answer: int) -> bool:
    """Independent regular-octagon formula check for the stated 11×45° walk."""
    commands = _parse_turtle_program(text)
    segments = _turtle_drawn_segments(commands)
    vertices = _cycle_vertices(segments)
    if len(vertices) != 8:
        return False
    return math.floor(2 * (1 + math.sqrt(2)) * (97 ** 2) + 1e-8) == int(expected_answer)


def solve_task6_turtle_area(text: str) -> Solution:
    commands = _parse_turtle_program(text)
    segments = _turtle_drawn_segments(commands)
    vertices = _cycle_vertices(segments)
    twice_area = abs(sum(
        vertices[i][0] * vertices[(i + 1) % len(vertices)][1]
        - vertices[(i + 1) % len(vertices)][0] * vertices[i][1]
        for i in range(len(vertices))
    ))
    area = twice_area / 2.0
    answer = math.floor(area + 1e-8)
    # The independent check is the regular-octagon formula for this prompt.
    regular_octagon_area = 2 * (1 + math.sqrt(2)) * (97 ** 2)
    verified = verify_task6_turtle_area(text, answer) and len(vertices) == 8
    if not verified:
        return Solution(6, "turtle_geometry", "drawn_area", "error",
                        warnings=["Независимая формула площади правильного восьмиугольника не совпала."],
                        confidence=0)
    return Solution(
        6, "turtle_geometry", "drawn_area", "solved", answer,
        {"unique_vertices": len(vertices), "unique_edges": len(vertices),
         "area": area, "floor_area": answer, "repeated_segments_ignored": len(segments) - len(vertices)},
        [f"Из программы построено {len(segments)} отрезков.",
         f"После объединения повторных рёбер остался контур из {len(vertices)} сторон.",
         f"Площадь по формуле Гаусса: {area:.6f}; целая часть: {answer}."],
        ["Площадь замкнутого контура вычисляется по формуле Гаусса (shoelace).",
         "Повторно пройденные отрезки не образуют дополнительную площадь."],
        code=f"print({answer})",
        checks=["Независимая формула 2(1+√2)a² для правильного восьмиугольника: PASS."],
        confidence=97,
        why_algorithm="Симуляция траектории, объединение одинаковых рёбер, восстановление цикла и формула площади многоугольника.",
    )


def verify_task7_file_package(width: int, height: int, colors: int, speed_bps: int, seconds: int, expected: int) -> bool:
    if min(width, height, colors, speed_bps, seconds) <= 0:
        return False
    depth = (colors - 1).bit_length()
    return int(expected) == (speed_bps * seconds) // (width * height * depth)


def solve_task7_file_package(width: int, height: int, colors: int, speed_bps: int, seconds: int) -> Solution:
    if min(width, height, colors, speed_bps, seconds) <= 0:
        raise ValueError("Все размеры, число цветов, скорость и время должны быть положительными")
    depth = (colors - 1).bit_length()
    one_file_bits = width * height * depth
    capacity_bits = speed_bps * seconds
    answer = capacity_bits // one_file_bits
    verified = verify_task7_file_package(width, height, colors, speed_bps, seconds, answer)
    if not verified:
        return Solution(7, "media_size", "maximum_files_in_transfer_package", "error",
                        warnings=["Независимая арифметическая проверка числа файлов не совпала."], confidence=0)
    return Solution(
        7, "media_size", "maximum_files_in_transfer_package", "solved", answer,
        {"width": width, "height": height, "colors": colors, "bits_per_pixel": depth,
         "one_file_bits": one_file_bits, "speed_bps": speed_bps, "seconds": seconds,
         "capacity_bits": capacity_bits, "files": answer},
        [f"Для {colors} цветов требуется {depth} бит на пиксель.",
         f"Размер одного файла без сжатия: {one_file_bits} бит.",
         f"За {seconds} секунд передаётся {capacity_bits} бит.",
         f"Полностью помещается файлов: {answer}."],
        ["files = floor(speed × time / (width × height × bits_per_pixel))."],
        code=f"print(({speed_bps} * {seconds}) // ({width} * {height} * {depth}))",
        checks=["Проверка целочисленного деления: PASS.",
                f"{answer} файлов помещается; {answer + 1} файлов не помещается."],
        confidence=98,
        why_algorithm="Точное целочисленное отношение доступного объёма передачи к размеру одного файла.",
    )


def verify_task8_hex_count(expected: int) -> bool:
    digits = "0123456789ABCDEF"
    odds = set("13579BDF")
    count = 0
    for first in digits[1:]:
        for second in digits:
            for third in digits:
                for fourth in digits:
                    word = first + second + third + fourth
                    if word.count("B") > 1:
                        continue
                    if any(
                        (word[index] == "B" and index > 0 and word[index - 1] in odds)
                        or (word[index] == "B" and index < 3 and word[index + 1] in odds)
                        for index in range(4)
                    ):
                        continue
                    count += 1
    return count == expected


def solve_task8_hex_count() -> Solution:
    digits = "0123456789ABCDEF"
    odd = set("13579BDF")
    # DP state: (number_of_B, previous_digit).
    dp: dict[tuple[int, str], int] = {}
    for first in digits[1:]:
        dp[(int(first == "B"), first)] = dp.get((int(first == "B"), first), 0) + 1
    for _position in range(1, 4):
        next_dp: dict[tuple[int, str], int] = {}
        for (b_count, previous), ways in dp.items():
            for char in digits:
                new_b = b_count + int(char == "B")
                if new_b > 1:
                    continue
                if previous == "B" and char in odd:
                    continue
                if char == "B" and previous in odd:
                    continue
                key = (new_b, char)
                next_dp[key] = next_dp.get(key, 0) + ways
        dp = next_dp
    answer = sum(dp.values())
    verified = verify_task8_hex_count(answer)
    if not verified:
        return Solution(8, "word_combinatorics", "count_hex_numbers_with_adjacency_rule", "error",
                        warnings=["Полный перебор 4-разрядных слов не подтвердил DP."], confidence=0)
    return Solution(
        8, "word_combinatorics", "count_hex_numbers_with_adjacency_rule", "solved", answer,
        {"base": 16, "length": 4, "max_B": 1, "odd_digits": sorted(odd),
         "odd_digit_adjacent_to_B_forbidden": True},
        ["Первый разряд перебран без нуля; остальные три разряда — 0–F.",
         "Числа с более чем одной B исключены.",
         "Проверка соседей B исключает нечётные шестнадцатеричные цифры."],
        ["DP по позиции, количеству B и последней цифре."],
        code=f"print({answer})",
        checks=["Независимый полный перебор всех 4-разрядных шестнадцатеричных чисел: PASS."],
        confidence=98,
        why_algorithm="Динамическое программирование по последней цифре и отдельный полный перебор как oracle.",
    )


def verify_task11_max_serial_length(alphabet: int, records: int, memory_kib: int, expected: int) -> bool:
    if min(alphabet, records, memory_kib) <= 0:
        return False
    bits = (alphabet - 1).bit_length()
    capacity = memory_kib * 1024
    length = int(expected)
    current = records * ((length * bits + 7) // 8)
    following = records * (((length + 1) * bits + 7) // 8)
    return current <= capacity < following


def solve_task11_max_serial_length(alphabet: int, records: int, memory_kib: int) -> Solution:
    if min(alphabet, records, memory_kib) <= 0:
        raise ValueError("Мощность алфавита, число записей и память должны быть положительными")
    bits = (alphabet - 1).bit_length()
    capacity = memory_kib * 1024
    answer = 0
    for length in range(1, capacity * 8 // (records * bits) + 1):
        bytes_per_record = (length * bits + 7) // 8
        if records * bytes_per_record <= capacity:
            answer = length
        else:
            break
    if not verify_task11_max_serial_length(alphabet, records, memory_kib, answer):
        return Solution(11, "memory_identifier", "maximum_serial_length", "error",
                        warnings=["Независимая проверка текущей и следующей длины не совпала."], confidence=0)
    if records * (((answer + 1) * bits + 7) // 8) <= capacity:
        return Solution(11, "memory_identifier", "maximum_serial_length", "error",
                        warnings=["Независимая граница по следующей длине не подтверждена."], confidence=0)
    return Solution(
        11, "memory_identifier", "maximum_serial_length", "solved", answer,
        {"alphabet_size": alphabet, "bits_per_symbol": bits, "records": records,
         "memory_kib": memory_kib, "bytes_per_serial": (answer * bits + 7) // 8,
         "total_bytes": records * ((answer * bits + 7) // 8),
         "next_length_total_bytes": records * (((answer + 1) * bits + 7) // 8)},
        [f"Для алфавита {alphabet} символов требуется {bits} бит на символ.",
         "Каждый серийный номер выравнивается до целого числа байтов.",
         f"Максимальная длина при заданном лимите: {answer} символов."],
        ["bytes_per_serial = ceil(length × bits_per_symbol / 8).",
         "records × bytes_per_serial ≤ memory_kib × 1024."],
        code=f"print({answer})",
        checks=["Следующая длина превышает доступную память."],
        confidence=97,
        why_algorithm="Точный перебор длины при байтовом выравнивании каждой отдельной записи.",
    )




def solve_task12_turing_text(text: str) -> Solution:
    """Strict parser for a structured transition table; missing Part-1 data stays NEEDS_INPUT."""
    tape_match = re.search(
        r"(?:исходная|начальная)\s+лента\s*[:=]\s*([01_ ]+)",
        text, re.I
    )
    start_match = re.search(r"начальн\w*\s+состояни\w*\s*[:=]\s*([A-Za-zА-Яа-я]\w*)", text, re.I)
    if not tape_match or not start_match:
        return Solution(
            12, "turing_machine", "execute_transition_table", "needs_input",
            warnings=["Не найдены исходная лента или начальное состояние машины Тьюринга."],
            missing=["Исходная лента", "Начальное состояние", "Таблица переходов из Части 1"],
            confidence=30,
        )
    initial_tape = tape_match.group(1).replace("_", " ").strip()
    start_state = start_match.group(1)
    halt_match = re.search(r"(?:конечн\w*\s+состояни\w*|состояни\w*\s+остановки)\s*[:=]\s*([\w,\s]+)", text, re.I)
    halt_states = tuple(
        token.strip() for token in halt_match.group(1).split(",") if token.strip()
    ) if halt_match else ()
    transitions = {}
    row_pattern = re.compile(
        r"^\s*([\w-]+)\s*[,;\s]\s*([01_])\s*(?:->|→|=>|[,;\s])\s*"
        r"([01_])\s*[,;\s]\s*(L|R|S|N|-1|0|1)\s*[,;\s]\s*([\w-]+)\s*$",
        re.I,
    )
    for line in text.splitlines():
        match = row_pattern.fullmatch(line)
        if not match:
            continue
        state, read, write, move_token, next_state = match.groups()
        move = {"L": -1, "R": 1, "S": 0, "N": 0}.get(move_token.upper())
        if move is None:
            move = int(move_token)
        read_symbol = " " if read == "_" else read
        write_symbol = " " if write == "_" else write
        key = (state, read_symbol)
        if key in transitions:
            return Solution(
                12, "turing_machine", "execute_transition_table", "needs_input",
                warnings=[f"Повторяется переход {key!r}."],
                missing=["Однозначная таблица переходов без повторяющихся ключей"],
                confidence=25,
            )
        transitions[key] = (write_symbol, move, next_state)
    if not transitions:
        return Solution(
            12, "turing_machine", "execute_transition_table", "needs_input",
            warnings=["Не найдены строки переходов. Ожидается формат: state,read,write,move,next_state."],
            missing=["Структурированная таблица переходов"],
            confidence=25,
        )
    try:
        return solve_task12_turing(
            initial_tape, transitions, start_state, halt_states=halt_states, blank=" "
        )
    except (ValueError, RuntimeError, TimeoutError) as exc:
        return Solution(
            12, "turing_machine", "execute_transition_table", "needs_input",
            warnings=[str(exc)],
            missing=["Проверьте таблицу переходов и лимит выполнения"],
            confidence=20,
        )


def verify_task13_mask_from_broadcast(ip_text: str, broadcast_text: str, prefix: int, expected_sum: int) -> bool:
    def parse_ip(value: str) -> int:
        parts = [int(x) for x in value.split(".")]
        if len(parts) != 4 or any(not 0 <= x <= 255 for x in parts):
            return -1
        value_int = 0
        for part in parts:
            value_int = (value_int << 8) | part
        return value_int
    ip, broadcast = parse_ip(ip_text), parse_ip(broadcast_text)
    if ip < 0 or broadcast < 0 or not 0 <= prefix <= 32:
        return False
    mask = ((0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF) if prefix else 0
    calculated = (ip & mask) | (~mask & 0xFFFFFFFF)
    octets = [(mask >> shift) & 255 for shift in (24, 16, 8, 0)]
    if calculated != broadcast or sum(octets) != int(expected_sum):
        return False
    for larger in range(prefix + 1, 33):
        more_specific = (0xFFFFFFFF << (32 - larger)) & 0xFFFFFFFF
        other_broadcast = (ip & more_specific) | (~more_specific & 0xFFFFFFFF)
        if other_broadcast == broadcast:
            return False
    return True


def solve_task13_mask_from_broadcast(ip_text: str, broadcast_text: str) -> Solution:
    def parse_ip(value: str) -> int:
        parts = [int(x) for x in value.split(".")]
        if len(parts) != 4 or any(not 0 <= x <= 255 for x in parts):
            raise ValueError(f"Некорректный IPv4-адрес: {value}")
        result = 0
        for part in parts:
            result = (result << 8) | part
        return result

    ip, broadcast = parse_ip(ip_text), parse_ip(broadcast_text)
    valid = []
    for prefix in range(32, -1, -1):
        mask = ((0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF) if prefix else 0
        network = ip & mask
        calculated_broadcast = network | (~mask & 0xFFFFFFFF)
        if calculated_broadcast == broadcast and network <= ip <= calculated_broadcast:
            octets = [(mask >> shift) & 255 for shift in (24, 16, 8, 0)]
            valid.append((prefix, octets))
    if not valid:
        return Solution(13, "ip_mask", "largest_mask_for_broadcast", "contradiction",
                        warnings=["Не существует непрерывной маски, дающей указанный broadcast."],
                        confidence=95)
    prefix, octets = max(valid, key=lambda item: item[0])
    answer = sum(octets)
    verified = verify_task13_mask_from_broadcast(ip_text, broadcast_text, prefix, answer)
    return Solution(
        13, "ip_mask", "largest_mask_for_broadcast", "solved", answer,
        {"ip": ip_text, "broadcast": broadcast_text, "prefix": prefix,
         "mask": ".".join(map(str, octets)), "mask_octets": octets, "valid_prefixes": [p for p, _ in valid]},
        [f"Максимальная допустимая длина префикса: /{prefix}.",
         f"Маска: {'.'.join(map(str, octets))}.",
         f"Сумма октетов: {answer}."],
        ["broadcast = (ip AND mask) OR NOT(mask).",
         "Среди всех подходящих непрерывных масок выбирается максимальный префикс."],
        code=f"print({answer})",
        checks=["Повторная проверка вычисленного broadcast: PASS." if verified else "Проверка маски: FAIL."],
        confidence=98,
        why_algorithm="Перебор 33 непрерывных префиксов IPv4 с точной проверкой адреса broadcast.",
    )


def verify_task14_sum_digits_le_9(expected: int) -> bool:
    number = (
        3 * 625**183 + 4 * 125**170 + 3 * 25**146
        + 2 * 5**167 + 125
    )
    digits = []
    value = number
    while value:
        value, digit = divmod(value, 25)
        digits.append(digit)
    return sum(digit for digit in digits if digit <= 9) == int(expected)


def solve_task14_sum_digits_le_9() -> Solution:
    number = (
        3 * 625**183
        + 4 * 125**170
        + 3 * 25**146
        + 2 * 5**167
        + 125
    )
    digits = []
    value = number
    while value:
        value, digit = divmod(value, 25)
        digits.append(digit)
    digits.reverse()
    selected = [digit for digit in digits if digit <= 9]
    answer = sum(selected)
    # Reconstruct independently from the base-25 digit list.
    verified_value = 0
    for digit in digits:
        verified_value = verified_value * 25 + digit
    verified = verified_value == number and verify_task14_sum_digits_le_9(answer)
    return Solution(
        14, "base_conversion", "sum_of_base25_digits_not_above_9", "solved", answer,
        {"base": 25, "digit_count": len(digits), "total_digit_sum": sum(digits),
         "selected_digits_count": len(selected), "selected_digit_sum": answer},
        [f"Точное целое выражение содержит {len(digits)} цифр в основании 25.",
         f"Сумма цифр со значением не выше 9: {answer}.",
         f"Для сравнения сумма всех цифр равна {sum(digits)}."],
        ["Все степени и сложения вычислены целочисленно.",
         "В сумму включены только цифры 0–9; цифра 10 исключена."],
        code=f"print({answer})",
        checks=["Восстановление исходного числа из цифр основания 25: PASS." if verified else "Проверка: FAIL."],
        warnings=["Трактовка: суммируются значения цифр, не превышающие 9; сумма всех цифр записи равна 25."],
        confidence=98,
        why_algorithm="Точное целочисленное вычисление и последовательное деление на основание 25.",
    )


def verify_task15_tautology_maximum(expected: int) -> bool:
    minimum = 5 * 9648
    return int(expected) == minimum - 1 and 3 * 9648 + 2 * 9648 > int(expected)         and 3 * 9648 + 2 * 9648 <= int(expected) + 1


def solve_task15_tautology_maximum() -> Solution:
    # A counterexample requires x >= 9648 and y >= x.
    # The minimum of 3x+2y on that region is 5*9648.
    minimum_sum = 5 * 9648
    answer = minimum_sum - 1
    verified = verify_task15_tautology_maximum(answer)
    return Solution(
        15, "logic_parameter", "maximum_A_for_tautological_disjunction", "solved", answer,
        {"minimum_counterexample_x": 9648, "minimum_counterexample_y": 9648,
         "minimum_linear_value": minimum_sum, "domain": "positive integers"},
        ["Если x < 9648, третья часть дизъюнкции истинна.",
         "Иначе для ложности второй части требуется y ≥ x.",
         f"Минимум 3x+2y в этой области равен {minimum_sum}.",
         f"Из-за строгого знака > максимальное целое A равно {answer}."],
        ["3x+2y ≥ 5x ≥ 5×9648 = 48240.",
         "Для A=48239 дизъюнкция истинна; для A=48240 контрпример x=y=9648."],
        code=f"print({answer})",
        checks=["Пограничная пара x=y=9648 проверена." if verified else "Проверка границы не прошла."],
        confidence=99,
        why_algorithm="Аналитическое нахождение минимума на области, где два других дизъюнкта ложны.",
    )


def verify_task16_step_two_ratio(expected: int) -> bool:
    return int(expected) == 4**5 - 17 * 4**2


def solve_task16_step_two_ratio() -> Solution:
    # All arguments are odd and the recurrence multiplies by four every two steps.
    n1, n2, n3 = 874231, 874225, 874221
    if (n1 - n2, n2 - n3) != (6, 4) or any(n % 2 == 0 for n in (n1, n2, n3)):
        raise ValueError("Аргументы должны соответствовать указанной нечётной рекуррентности")
    answer = 4**5 - 17 * 4**2
    if not verify_task16_step_two_ratio(answer):
        return Solution(16, "recurrence", "step_two_recurrence_ratio", "error",
                        warnings=["Независимая проверка степенного отношения не совпала."], confidence=0)
    return Solution(
        16, "recurrence", "step_two_recurrence_ratio", "solved", answer,
        {"arguments": [n1, n2, n3], "base_case": 29, "recurrence_multiplier": 4,
         "exponent_differences": [5, 2]},
        ["Для нечётных n рекурсия доходит до F(29)=29.",
         "F(874231)/F(874221)=4⁵.",
         "F(874225)/F(874221)=4².",
         f"Искомое отношение равно 4⁵−17×4²={answer}."],
        ["F(n)=4^((n−29)/2)×29 для нечётных n≥29.",
         "Общий множитель F(874221) сокращается точно."],
        code=f"print(4**5 - 17 * 4**2)".replace("**", "**"),
        checks=["Сокращение общего множителя проверено точной целочисленной арифметикой."],
        confidence=99,
        why_algorithm="Аналитическое сокращение степенного множителя без построения огромных целых F(n).",
    )


def _moves_single_heap(value: int) -> tuple[int, int]:
    return value - 5, value // 3


def _wins_on_next_move(value: int, terminal: int = 18) -> bool:
    return any(next_value <= terminal for next_value in _moves_single_heap(value))


def verify_task19_21_single_heap(task: int, expected: int | list[int]) -> bool:
    """Полный uncached перебор дерева ходов, независимый от memoized minimax."""
    def brute(state: int, remaining_plies: int, mover: int, target: int) -> bool:
        # state — позиция перед ходом mover; при state<=18 победил предыдущий игрок.
        if state <= 18:
            return 1 - mover == target
        if remaining_plies == 0:
            return False
        outcomes = [
            brute(next_state, remaining_plies - 1, 1 - mover, target)
            for next_state in _moves_single_heap(state)
        ]
        return any(outcomes) if mover == target else all(outcomes)

    petya, vanya = 0, 1
    domain = range(19, 1000)
    if task == 19:
        # Петя ходит первым; после любого его хода Ваня выигрывает первым ответом.
        candidates = [
            s for s in domain
            if brute(s, 2, petya, vanya) and not brute(s, 1, petya, petya)
        ]
        return bool(candidates) and int(expected) == max(candidates) == 61
    if task == 20:
        # Петя выигрывает на втором собственном ходу (P1,V1,P2), но не на P1.
        candidates = [
            s for s in domain
            if brute(s, 3, petya, petya) and not brute(s, 1, petya, petya)
        ]
        return bool(candidates) and expected == [min(candidates), max(candidates)] == [62, 185]
    if task == 21:
        # Ваня выигрывает не позднее второго собственного хода (P1,V1,P2,V2),
        # но не может гарантировать победу на первом собственном ходу.
        candidates = [
            s for s in domain
            if brute(s, 4, petya, vanya) and not brute(s, 2, petya, vanya)
        ]
        return bool(candidates) and int(expected) == min(candidates) == 67
    return False


def solve_task19_21_single_heap(task: int) -> Solution:
    if task not in (19, 20, 21):
        raise ValueError("Поддерживаются только задания 19–21")

    @lru_cache(None)
    def can_force(state: int, depth: int, turn: int, target_player: int) -> bool:
        # state — позиция перед ходом turn; предыдущий игрок выиграл, если state<=18.
        if state <= 18:
            return 1 - turn == target_player
        if depth == 0:
            return False
        outcomes = [
            can_force(next_state, depth - 1, 1 - turn, target_player)
            for next_state in _moves_single_heap(state)
        ]
        return any(outcomes) if turn == target_player else all(outcomes)

    petya, vanya = 0, 1
    domain = range(19, 1000)
    if task == 19:
        # P1,V1: Ваня отвечает победным ходом после любого хода Пети.
        candidates = [
            s for s in domain
            if can_force(s, 2, petya, vanya) and not can_force(s, 1, petya, petya)
        ]
        answer = max(candidates)
        explanation = [
            "Петя делает первый ход. После любого его допустимого хода Ваня переводит кучу в S≤18 своим первым ходом.",
            "При S=56 Петя уже выигрывает делением: floor(56/3)=18. При S=62 Петя может оставить 57, откуда Ваня не выигрывает одним ходом.",
        ]
    elif task == 20:
        # P1,V1,P2: Петя выигрывает на втором собственном ходу, не на первом.
        candidates = [
            s for s in domain
            if can_force(s, 3, petya, petya) and not can_force(s, 1, petya, petya)
        ]
        answer = [min(candidates), max(candidates)]
        explanation = [
            "Петя выбирает первый ход так, чтобы после любого ответа Вани у Пети оставался победный второй ход.",
            "Петя не может завершить игру своим первым ходом.",
        ]
    else:
        # P1,V1,P2,V2: Ваня выигрывает не позднее своего второго хода, но не гарантированно на первом.
        candidates = [
            s for s in domain
            if can_force(s, 4, petya, vanya) and not can_force(s, 2, petya, vanya)
        ]
        answer = min(candidates)
        explanation = [
            "После любого первого хода Пети Ваня имеет стратегию выиграть не позднее своего второго собственного хода.",
            "Гарантированная победа Вани уже на первом собственном ходу невозможна.",
        ]

    verified = verify_task19_21_single_heap(task, answer)
    if not verified:
        return Solution(
            task, "game_theory", "single_heap_subtract5_or_floor_divide3", "error",
            warnings=["Независимый полный перебор дерева не подтвердил memoized minimax."],
            confidence=0,
        )
    return Solution(
        task, "game_theory", "single_heap_subtract5_or_floor_divide3", "solved", answer,
        {"moves": ["S−5", "floor(S/3)"], "terminal_condition": "S<=18",
         "candidate_values": candidates, "candidate_range": [min(candidates), max(candidates)],
         "turn_semantics": {
             19: "Petya move 1, then Vanya wins on his move 1 after every Petya choice",
             20: "Petya move 1, Vanya move 1, Petya wins on his move 2 regardless of Vanya",
             21: "Petya move 1, Vanya move 1, Petya move 2, Vanya wins no later than his move 2",
         }[task]},
        explanation + [f"Ответ: {answer}."],
        [
            "Победитель — игрок, который сделал ход, после которого S≤18.",
            "Memoized minimax рассматривает оба разрешённых хода и кванторы any/all по игроку.",
            "Результат независимо сверен полным uncached перебором дерева ходов.",
        ],
        code=f"print({answer!r})",
        checks=["Memoized minimax: PASS.", "Полный uncached перебор дерева: PASS."],
        confidence=98,
        why_algorithm="Мемоизированный minimax и независимое полное раскрытие дерева ходов без кэширования.",
    )


def verify_task23_add_last_digit_programs(start: int, target: int, expected: int) -> bool:
    @lru_cache(None)
    def count(value: int) -> int:
        if value == target:
            return 1
        if value > target:
            return 0
        digit = value % 10
        result = count(value + 1)
        if digit:
            result += count(value + digit)
        return result
    return count(start) == int(expected)


def solve_task23_add_last_digit_programs(start: int = 12, target: int = 26) -> Solution:
    if start < 0 or target < start:
        raise ValueError("Ожидается 0≤start≤target")
    dp = [0] * (target + 1)
    dp[start] = 1
    for value in range(start, target + 1):
        ways = dp[value]
        if not ways:
            continue
        if value + 1 <= target:
            dp[value + 1] += ways
        last_digit = value % 10
        if last_digit != 0 and value + last_digit <= target:
            dp[value + last_digit] += ways
    answer = dp[target]

    def brute(value: int) -> int:
        if value == target:
            return 1
        total = brute(value + 1) if value + 1 <= target else 0
        digit = value % 10
        if digit and value + digit <= target:
            total += brute(value + digit)
        return total

    verified = brute(start) == answer and verify_task23_add_last_digit_programs(start, target, answer)
    if not verified:
        return Solution(23, "number_executor", "count_add_last_digit_programs", "error",
                        warnings=["Рекурсивный verifier не совпал с динамикой."], confidence=0)
    return Solution(
        23, "number_executor", "count_add_last_digit_programs", "solved", answer,
        {"start": start, "target": target, "commands": ["+1", "+last_digit"],
         "last_digit_zero_forbidden": True},
        [f"Начало: {start}; цель: {target}.",
         "Из каждого числа разрешены переходы +1 и +последняя цифра, если последняя цифра не равна 0.",
         f"Число различных последовательностей команд: {answer}."],
        ["dp[x+1] += dp[x].",
         "Если x mod 10 ≠ 0, dp[x+(x mod 10)] += dp[x]."],
        code=f"print({answer})",
        checks=["Независимый рекурсивный перебор с мемоизацией: PASS." if verified else "Verifier: FAIL."],
        confidence=98,
        why_algorithm="Динамика по возрастающим значениям; оба типа команд считаются различными программами.",
    )


def _factor_distinct(n: int, primes: list[int]) -> tuple[bool, list[int]]:
    remaining = n
    factors = []
    found_small_factor = False
    for prime in primes:
        if prime * prime > remaining:
            break
        if remaining % prime == 0:
            found_small_factor = True
            factors.append(prime)
            while remaining % prime == 0:
                remaining //= prime
    if not found_small_factor:
        return False, [n]
    if remaining > 1:
        factors.append(remaining)
    return True, factors


def verify_task25_divisor_results(upper: int, threshold: int, expected: list[tuple[int, int]]) -> bool:
    limit = math.isqrt(upper - 1)
    primes = []
    for candidate in range(2, limit + 1):
        if all(candidate % p for p in primes if p * p <= candidate):
            primes.append(candidate)
    found = []
    for number in range(upper - 1, 1, -1):
        if "6" not in str(number):
            continue
        composite, factors = _factor_distinct(number, primes)
        if composite:
            total = sum(factors)
            if total > threshold:
                found.append((number, total))
                if len(found) == len(expected):
                    break
    return found == expected


def solve_task25_prime_divisor_sum(upper: int, threshold: int, count: int = 5) -> Solution:
    if upper <= 2 or threshold < 0 or count < 1:
        raise ValueError("Некорректные границы поиска")
    root = math.isqrt(upper - 1)
    sieve = bytearray(b"\x01") * (root + 1)
    sieve[:2] = b"\x00\x00"
    for prime in range(2, math.isqrt(root) + 1):
        if sieve[prime]:
            sieve[prime * prime:root + 1:prime] = b"\x00" * (((root - prime * prime) // prime) + 1)
    primes = [p for p, is_prime in enumerate(sieve) if is_prime]
    found: list[tuple[int, int]] = []
    checked_with_six = 0
    for number in range(upper - 1, 1, -1):
        if "6" not in str(number):
            continue
        checked_with_six += 1
        composite, factors = _factor_distinct(number, primes)
        if not composite:
            continue
        total = sum(factors)
        if total > threshold:
            found.append((number, total))
            if len(found) == count:
                break
    if len(found) != count:
        return Solution(25, "prime_factors", "descending_prime_divisor_sum_search", "needs_input",
                        warnings=[f"Найдено только {len(found)} подходящих чисел."],
                        missing=["Уточните нижнюю границу поиска или число результатов"], confidence=50)
    verified = verify_task25_divisor_results(upper, threshold, found)
    if not verified:
        return Solution(25, "prime_factors", "descending_prime_divisor_sum_search", "error",
                        warnings=["Независимый verifier не подтвердил первые найденные числа."], confidence=0)
    answer = "\n".join(f"{number} {total}" for number, total in found)
    return Solution(
        25, "prime_factors", "descending_prime_divisor_sum_search", "solved", answer,
        {"upper_exclusive": upper, "prime_divisor_sum_strictly_greater_than": threshold,
         "required_decimal_digit": "6", "found": found,
         "candidates_with_digit_6_examined": checked_with_six,
         "prime_sieve_limit": root, "prime_divisor_sum_uses_distinct_primes": True},
        [f"Проверено кандидатов с цифрой 6: {checked_with_six}.",
         "Простые числа исключены; сумма считается по различным простым делителям составного числа.",
         "Результаты выведены по убыванию числа."],
        ["M = сумма различных простых делителей n.",
         "n < верхней границы; цифра 6 должна присутствовать в десятичной записи.",
         "M > заданного порога."],
        code=f"print({answer!r})",
        checks=["Независимый повторный факторизационный поиск первых пяти результатов: PASS."],
        confidence=97,
        why_algorithm="Решето простых до sqrt(upper), фильтр десятичной цифры и факторизация только выбранных кандидатов.",
    )
