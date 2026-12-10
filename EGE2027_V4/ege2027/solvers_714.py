from __future__ import annotations
import re
from .model import Solution, SolutionStatus
from .core import clean_int, ceil_div, bits_for_alphabet, safe_integer_expression, normalize_expression_text, count_base_digits, DIGITS, explain_code, verify_code
from .normalize import normalize_task_text



def _verify_solution(solution: Solution, expected: str | int) -> Solution:
    """Сохраняет результат проверки кода в объекте решения."""
    ok, message = verify_code(solution.code, expected)
    solution.checks.append(message)
    solution.code_verified = ok
    if not solution.why_algorithm:
        solution.why_algorithm = " ".join(solution.formulas)
    if not ok:
        solution.status = SolutionStatus.ERROR
    return solution

# ----------------------------- №7: аудио и изображения -----------------------------
def solve_task7_audio(freq_hz: int, depth_bits: int, seconds: int, channels: int, unit: str = "Кбайт", rounding: str = "ceil") -> Solution:
    if min(freq_hz, depth_bits, seconds, channels) <= 0:
        raise ValueError("Параметры аудиозаписи должны быть положительными")
    bits = freq_hz * depth_bits * seconds * channels
    units = {"байт": 1, "Кбайт": 1024, "Мбайт": 1024**2, "Гбайт": 1024**3}
    if unit not in units:
        raise ValueError("Неизвестная единица объёма")
    divisor = 8 * units[unit]
    if rounding == "floor":
        answer = bits // divisor
        round_line = "Используем целую часть, как требует условие."
        round_expr = f"answer = total_bits // {divisor}"
    elif rounding == "exact":
        if bits % divisor:
            raise ValueError("Объём не является целым числом в указанной единице")
        answer = bits // divisor
        round_line = "Деление выполнено без остатка."
        round_expr = f"answer = total_bits // {divisor}"
    else:
        answer = ceil_div(bits, divisor)
        round_line = "Округляем вверх: объём выделенной памяти должен покрывать весь файл."
        round_expr = f"answer = (total_bits + {divisor} - 1) // {divisor}"
    code = f"""frequency = {freq_hz}
bits_per_sample = {depth_bits}
seconds = {seconds}
channels = {channels}
total_bits = frequency * bits_per_sample * seconds * channels
{round_expr}
print(answer)"""
    s = Solution(7, "media_size", "audio_storage", "solved", answer,
        {"frequency_hz":freq_hz,"depth_bits":depth_bits,"seconds":seconds,"channels":channels,"unit":unit,"bits":bits},
        [f"Объём отсчётов: {freq_hz} × {depth_bits} × {seconds} × {channels} = {bits} бит.",
         f"Переводим биты в {unit}: делим на {divisor}.", round_line, f"Ответ: {answer} {unit}."],
        ["I = f × i × t × k", "1 байт = 8 бит", "1 Кбайт = 1024 байта"], code,
        explain_code(code), ["Учтено число каналов.", "Частота оставлена в герцах; длительность переведена в секунды.", "Округление соответствует формулировке задачи."], confidence=98)
    return _verify_solution(s, answer)


def solve_task7_image(width: int, height: int, color_count: int | None = None, depth_bits: int | None = None,
                      images: int = 1, unit: str = "Кбайт", rounding: str = "ceil") -> Solution:
    if width <= 0 or height <= 0 or images <= 0:
        raise ValueError("Размеры изображения и количество изображений должны быть положительными")
    if depth_bits is None:
        if color_count is None or color_count < 1:
            raise ValueError("Укажите глубину цвета или количество цветов")
        depth_bits = bits_for_alphabet(color_count)
    if depth_bits <= 0:
        raise ValueError("Глубина цвета должна быть положительной")
    bits = width * height * depth_bits * images
    units = {"байт":1,"Кбайт":1024,"Мбайт":1024**2,"Гбайт":1024**3}
    divisor = 8 * units[unit]
    if rounding == "floor": answer = bits // divisor
    elif rounding == "exact":
        if bits % divisor: raise ValueError("Объём не делится нацело на выбранную единицу")
        answer = bits // divisor
    else: answer = ceil_div(bits, divisor)
    divisor = 8 * units[unit]
    if rounding == "floor":
        conversion = f"answer = total_bits // {divisor}"
    elif rounding == "exact":
        if bits % divisor:
            raise ValueError("Объём не делится нацело на выбранную единицу")
        conversion = f"answer = total_bits // {divisor}"
    else:
        conversion = f"answer = (total_bits + {divisor} - 1) // {divisor}"
    code = f"""width = {width}
height = {height}
depth = {depth_bits}
images = {images}
total_bits = width * height * depth * images
{conversion}
print(answer)"""
    s = Solution(7,"media_size","image_storage","solved",answer,
      {"width":width,"height":height,"depth_bits":depth_bits,"color_count":color_count,"images":images,"bits":bits},
      [f"Глубина цвета: {depth_bits} бит на пиксель.",f"Количество бит: {width} × {height} × {depth_bits} × {images} = {bits}.",f"Перевод в {unit} с округлением по условию: {answer}."],
      ["I = W × H × i × число изображений","i = ceil(log₂(число цветов))"],code,explain_code(code),
      ["Проверены размеры изображения.","Глубина цвета достаточна для кодирования всех заданных цветов."],confidence=96)
    return _verify_solution(s, answer)




def solve_task7_packet_transfer(
    width: int,
    height: int,
    speed_bps: int,
    color_count: int,
    images_per_packet: int,
    rounding: str = "floor",
) -> Solution:
    """Computes transfer time for a packet of equal palette-coded images."""
    if min(width, height, speed_bps, color_count, images_per_packet) <= 0:
        raise ValueError("Размеры, скорость, палитра и размер пакета должны быть положительными")
    depth_bits = bits_for_alphabet(color_count)
    total_bits = width * height * depth_bits * images_per_packet
    rate_per_minute = speed_bps * 60
    if rounding == "floor":
        answer = total_bits // rate_per_minute
        round_line = "По условию берётся целая часть времени в минутах."
    elif rounding == "exact":
        if total_bits % rate_per_minute:
            raise ValueError("Время передачи не является целым числом минут")
        answer = total_bits // rate_per_minute
        round_line = "Время передачи в минутах делится нацело."
    else:
        answer = ceil_div(total_bits, rate_per_minute)
        round_line = "Время передачи округлено вверх до целой минуты."
    code = f'''width = {width}
height = {height}
colors = {color_count}
depth_bits = {depth_bits}
images_per_packet = {images_per_packet}
speed_bps = {speed_bps}
total_bits = width * height * depth_bits * images_per_packet
answer = total_bits // (speed_bps * 60)
print(answer)'''
    solution = Solution(
        7,
        "media_size",
        "packet_image_transfer_minutes",
        "solved",
        answer,
        {
            "width": width,
            "height": height,
            "color_count": color_count,
            "depth_bits": depth_bits,
            "images_per_packet": images_per_packet,
            "speed_bps": speed_bps,
            "total_bits": total_bits,
            "unit": "минут",
        },
        [
            f"Палитра: {color_count} цветов; глубина цвета — {depth_bits} бит на пиксель.",
            f"Размер одного изображения: {width} × {height} × {depth_bits} = {width * height * depth_bits} бит.",
            f"Полный пакет: {width * height * depth_bits} × {images_per_packet} = {total_bits} бит.",
            f"Скорость передачи за минуту: {speed_bps} × 60 бит.",
            round_line,
            f"Ответ программы: {answer} мин.",
        ],
        [
            "i = ceil(log2(N)), где N — число цветов палитры.",
            "I_packet = width × height × i × images_per_packet.",
            "t_minutes = floor(I_packet / (speed_bps × 60)) для условия на целую часть.",
        ],
        code,
        explain_code(code),
        [
            f"Глубина цвета вычислена из мощности палитры: {depth_bits} бит.",
            "В расчёт включено заданное число снимков в одном пакете.",
            "Время переведено из секунд в минуты до применения округления.",
        ],
        confidence=96,
    )
    return _verify_solution(solution, answer)


def solve_task7_transfer(width: int, height: int, speed_bps: int, color_count: int | None = None,
                         depth_bits: int | None = None, rounding: str = "ceil") -> Solution:
    if min(width, height, speed_bps) <= 0:
        raise ValueError("Размеры изображения и скорость канала должны быть положительными")
    if depth_bits is None:
        if color_count is None or color_count < 1:
            raise ValueError("Укажите глубину цвета или количество цветов")
        depth_bits = bits_for_alphabet(color_count)
    if depth_bits <= 0:
        raise ValueError("Глубина цвета должна быть положительной")
    file_bits = width * height * depth_bits
    if rounding == "floor":
        answer = file_bits // speed_bps
        conversion = f"answer = file_bits // {speed_bps}"
        explanation = "Берём целую часть времени по условию."
    elif rounding == "exact":
        if file_bits % speed_bps:
            raise ValueError("Время передачи не является целым числом секунд")
        answer = file_bits // speed_bps
        conversion = f"answer = file_bits // {speed_bps}"
        explanation = "Время передачи получается целым числом секунд."
    else:
        answer = ceil_div(file_bits, speed_bps)
        conversion = f"answer = (file_bits + {speed_bps} - 1) // {speed_bps}"
        explanation = "Округляем вверх до минимального целого числа секунд."
    code = f"""width = {width}
height = {height}
depth = {depth_bits}
speed = {speed_bps}
file_bits = width * height * depth
{conversion}
print(answer)"""
    s = Solution(7, "media_size", "image_transfer_time", "solved", answer,
        {"width": width, "height": height, "depth_bits": depth_bits, "color_count": color_count,
         "speed_bps": speed_bps, "file_bits": file_bits, "unit": "секунд"},
        [f"Глубина цвета: {depth_bits} бит на пиксель.",
         f"Объём изображения: {width} × {height} × {depth_bits} = {file_bits} бит.",
         f"Скорость канала: {speed_bps} бит/с.", explanation, f"Ответ: {answer} с."],
        ["I = W × H × i", "t = I / v", "Для минимального целого количества секунд применяется округление вверх."],
        code, explain_code(code), ["Размер файла рассчитан в битах.", "Скорость канала измеряется в битах в секунду.",
                                   "Учтено требуемое округление времени."], confidence=96)
    return _verify_solution(s, answer)


def solve_task7_image_saving(old_width: int, old_height: int, old_depth: int, new_width: int,
                             new_height: int, new_depth: int, images: int = 1,
                             unit: str = "Кбайт", rounding: str = "floor") -> Solution:
    values=(old_width,old_height,old_depth,new_width,new_height,new_depth,images)
    if any(v<=0 for v in values): raise ValueError("Все параметры изображения должны быть положительными")
    saved_bits=(old_width*old_height*old_depth-new_width*new_height*new_depth)*images
    if saved_bits<0: raise ValueError("Новое представление оказалось больше исходного")
    scale={"байт":1,"Кбайт":1024,"Мбайт":1024**2,"Гбайт":1024**3}[unit]
    divisor=8*scale
    if rounding == "floor":
        answer = saved_bits // divisor
        conversion = f"answer = saved_bits // {divisor}"
    elif rounding == "exact":
        if saved_bits % divisor:
            raise ValueError("Экономия не делится нацело на выбранную единицу")
        answer = saved_bits // divisor
        conversion = f"answer = saved_bits // {divisor}"
    else:
        answer = ceil_div(saved_bits, divisor)
        conversion = f"answer = (saved_bits + {divisor} - 1) // {divisor}"
    code=f"""old_width = {old_width}
old_height = {old_height}
old_depth = {old_depth}
new_width = {new_width}
new_height = {new_height}
new_depth = {new_depth}
images = {images}
old_bits = old_width * old_height * old_depth
new_bits = new_width * new_height * new_depth
saved_bits = (old_bits - new_bits) * images
{conversion}
print(answer)"""
    s=Solution(7,"media_size","image_traffic_saving","solved",answer,
      {"old_resolution":(old_width,old_height),"old_depth":old_depth,"new_resolution":(new_width,new_height),"new_depth":new_depth,"images":images,"saved_bits":saved_bits,"unit":unit},
      [f"Исходное изображение: {old_width}×{old_height}×{old_depth} = {old_width*old_height*old_depth} бит.",f"Новое изображение: {new_width}×{new_height}×{new_depth} = {new_width*new_height*new_depth} бит.",f"Экономия на {images} изображениях: {saved_bits} бит.",f"После перевода в {unit}: {answer}."],
      ["I = W × H × i","Экономия = (Iстарое − Iновое) × количество изображений"],code,explain_code(code),
      ["Количество изображений учтено.","Использованы точные целочисленные вычисления.","Округление выбрано по формулировке."],confidence=96)
    return _verify_solution(s, answer)


def _media_unit_from_text(text: str) -> str:
    t=text.lower()
    if re.search(r"гбайт|гигабайт|\bгб\b",t): return "Гбайт"
    if re.search(r"мбайт|мегабайт|\bмб\b",t): return "Мбайт"
    if re.search(r"кбайт|килобайт|\bкб\b",t): return "Кбайт"
    if re.search(r"\bбайт\b",t): return "байт"
    return "Кбайт"


def _media_rounding_from_text(text: str) -> str:
    t=text.lower().replace("ё","е")
    if "целую часть" in t or "целая часть" in t: return "floor"
    if "точное целое" in t or "без остатка" in t: return "exact"
    return "ceil"


def parse_task7(text: str) -> Solution:
    t = text.lower().replace("\u00a0", " ").replace("\u202f", " ")
    dims_all=re.findall(r"(\d+)\s*[хx×]\s*(\d+)",t)
    if len(dims_all)>=2 and re.search(r"эконом\w*|сэконом\w*|сохраненн\w* трафик",t):
        color_depths=re.findall(r"2\s*(?:\*\*|\^)\s*\{?(\d+)\}?\s*цвет",t)
        bit_depths=[int(x) for x in re.findall(r"(\d+)\s*бит",t)]
        old_depth=int(color_depths[0]) if color_depths else (bit_depths[0] if bit_depths else None)
        new_depth=bit_depths[-1] if bit_depths else None
        pics=re.search(r"(\d[\d ]*)\s*(?:фотограф\w*|изображен\w*|сним\w*|кадр\w*)",t)
        if old_depth and new_depth:
            return solve_task7_image_saving(int(dims_all[0][0]),int(dims_all[0][1]),old_depth,
                int(dims_all[1][0]),int(dims_all[1][1]),new_depth,clean_int(pics.group(1)) if pics else 1,
                _media_unit_from_text(t),_media_rounding_from_text(t))
    freq_match = re.search(r"([\d][\d\s]*)\s*(кгц|кгерц|гц|герц)\b", t)
    depth_match = re.search(r"(\d+)\s*(?:бит|разряд\w*)", t)
    duration = re.search(r"(\d+)\s*(?:минут\w*|мин\.?)[\s,]*(?:(\d+)\s*(?:секунд\w*|сек\.?))?", t)
    if duration is None:
        duration = re.search(r"длительност\w*[^\d]{0,20}(\d+)\s*(?:секунд\w*|сек\.?|с\b)", t)
        seconds = int(duration.group(1)) if duration else None
    else:
        seconds = int(duration.group(1))*60 + int(duration.group(2) or 0)
    channels = (2 if any(x in t for x in ("стерео", "двухканал", "стереофоническ")) or re.search(r"\b2\s*канал",t)
                else 4 if "квадро" in t
                else 1 if any(x in t for x in ("моно", "монофоническ", "одноканал")) or re.search(r"\b1\s*канал",t)
                else None)
    if freq_match and depth_match and seconds is not None and channels is not None:
        f = clean_int(freq_match.group(1))
        if freq_match.group(2).startswith("к"):
            f *= 1000
        unit = _media_unit_from_text(t)
        rounding = _media_rounding_from_text(t)
        return solve_task7_audio(f,int(depth_match.group(1)),seconds,channels,unit,rounding)
    # Передача пакета растровых изображений по каналу связи.
    packet_dims = re.search(
        r"(\d+)\s*(?:на|[хx×])\s*(\d+)\s*(?:пиксел\w*|точ\w*)",
        t,
    )
    packet_colors = re.search(
        r"(?:палитр\w*\s*(?:из|содержит)|из\s*)\s*(\d[\d ]*)\s*цвет",
        t,
    )
    packet_speed = re.search(
        r"(\d[\d ]*)\s*(?:бит\s*/\s*с|бит\s+в\s+секунду|бит/сек)",
        t,
    )
    packet_count = re.search(
        r"пакет\w*\s+по\s+(\d[\d ]*)\s*(?:шт\.?|фотограф\w*|сним\w*)",
        t,
    )
    if packet_dims and packet_colors and packet_speed and packet_count:
        return solve_task7_packet_transfer(
            clean_int(packet_dims.group(1)),
            clean_int(packet_dims.group(2)),
            clean_int(packet_speed.group(1)),
            clean_int(packet_colors.group(1)),
            clean_int(packet_count.group(1)),
            rounding="floor",
        )

    # Передача одиночного растрового изображения по каналу связи.
    dims = re.search(r"(\d+)\s*(?:на|[хx×])\s*(\d+)\s*(?:пиксел|точек)?",t)
    depth = re.search(r"(\d+)\s*бит\s*(?:на\s*)?(?:пиксел|точк)",t)
    colors = re.search(r"(?:палитр\w*\s*(?:из|содержит)|из\s*)\s*((?:2\s*(?:\*\*|\^)\s*\{?\d+\}?|\d[\d\s]*))\s*цвет",t)
    speed = re.search(r"(\d[\d\s]*)\s*(?:бит\s*/\s*с|бит\s+в\s+секунду|бит/сек)",t)
    if dims and speed and re.search(r"канал|передач|переда",t):
        d = int(depth.group(1)) if depth else None
        c = None
        if colors:
            raw = colors.group(1).replace(" ", "").replace("{", "").replace("}", "")
            c = safe_integer_expression(normalize_expression_text(raw))
        return solve_task7_transfer(int(dims.group(1)), int(dims.group(2)), clean_int(speed.group(1)),
                                    c, d, _media_rounding_from_text(t))
    if dims and (depth or colors):
        d = int(depth.group(1)) if depth else None
        c = None
        if colors:
            raw=colors.group(1).replace(" ","").replace("{","").replace("}","")
            c=safe_integer_expression(normalize_expression_text(raw))
        count_m = re.search(r"(\d[\d\s]*)\s*(?:фотограф\w*|изображен\w*|сним\w*|кадр\w*)",t)
        images = clean_int(count_m.group(1)) if count_m else 1
        return solve_task7_image(int(dims.group(1)),int(dims.group(2)),c,d,images,_media_unit_from_text(t),_media_rounding_from_text(t))
    return Solution(7,"media_size","unknown","needs_input",missing=["Параметры изображения или звукозаписи распознаны не полностью"],warnings=["Для аудио нужны частота (Гц), глубина (бит), длительность и число каналов. Для изображения — ширина, высота и глубина цвета/число цветов."],confidence=20)

# ----------------------------- №11: алфавитный подход -----------------------------
def solve_task11_storage(length: int, records: int, alphabet: int, unit: str="Мбайт", rounding: str="floor") -> Solution:
    if min(length, records, alphabet) <= 0:
        raise ValueError("Длина, количество записей и мощность алфавита должны быть положительными")
    b=bits_for_alphabet(alphabet)
    byte_each=ceil_div(length*b,8)
    total=byte_each*records
    scales={"байт":1,"Кбайт":1024,"Мбайт":1024**2,"Гбайт":1024**3}
    if unit not in scales: raise ValueError("Неизвестная единица объёма")
    scale=scales[unit]
    if rounding == "floor":
        answer=total//scale
        conversion=f"answer = total_bytes // {scale}"
    elif rounding == "exact":
        if total % scale: raise ValueError("Общий объём не делится нацело на выбранную единицу")
        answer=total//scale
        conversion=f"answer = total_bytes // {scale}"
    else:
        answer=ceil_div(total,scale)
        conversion=f"answer = (total_bytes + {scale} - 1) // {scale}"
    code=f"""alphabet = {alphabet}
symbols = {length}
records = {records}
bits = (alphabet - 1).bit_length()
bytes_per_record = (symbols * bits + 7) // 8
total_bytes = bytes_per_record * records
{conversion}
print(answer)"""
    s=Solution(11,"memory_identifier","total_storage","solved",answer,
      {"alphabet":alphabet,"bits_per_symbol":b,"length":length,"records":records,"bytes_per_record":byte_each,"total_bytes":total,"unit":unit},
      [f"Алфавит: {alphabet} символов.",f"Минимум бит на символ: ceil(log₂({alphabet})) = {b}.",f"На одну запись: ceil({length} × {b} / 8) = {byte_each} байт.",f"Всего: {byte_each} × {records} = {total} байт.",f"В {unit}: {answer}."],
      ["i = ceil(log₂(A))","B_record = ceil(L × i / 8)",f"B_total = B_record × K; ответ = B_total / {scale}"],code,explain_code(code),
      ["Округление до байта выполнено для каждой записи отдельно.","Все вычисления целочисленные."],confidence=99)
    return _verify_solution(s, answer)


def solve_task11_min_serial_length(
    alphabet_size: int,
    records: int,
    memory_value: int,
    memory_unit: str,
    relation: str,
    *,
    alphabet_components: dict[str, int] | None = None,
) -> Solution:
    """Finds the shortest fixed-length identifier exceeding a storage threshold."""
    scales = {"байт": 1, "Кбайт": 1024, "Мбайт": 1024**2, "Гбайт": 1024**3}
    if memory_unit not in scales:
        raise ValueError("Неизвестная единица памяти")
    if min(alphabet_size, records, memory_value) <= 0:
        raise ValueError("Мощность алфавита, число записей и порог памяти должны быть положительными")
    if relation not in {"strictly_more", "at_least"}:
        raise ValueError("Для минимальной длины требуется нижняя граница памяти")
    depth_bits = bits_for_alphabet(alphabet_size)
    limit_bytes = memory_value * scales[memory_unit]

    def bytes_per_record(length: int) -> int:
        return ceil_div(length * depth_bits, 8)

    def exceeds(length: int) -> bool:
        total = bytes_per_record(length) * records
        return total > limit_bytes if relation == "strictly_more" else total >= limit_bytes

    length = 1
    while not exceeds(length):
        length += 1
        if length > 10_000_000:
            raise ValueError("Длина серийного номера превысила безопасный предел поиска")
    total_bytes = bytes_per_record(length) * records
    previous_bytes = bytes_per_record(length - 1) * records if length > 1 else 0
    code = f'''alphabet_size = {alphabet_size}
records = {records}
depth_bits = {depth_bits}
limit_bytes = {limit_bytes}
relation = {relation!r}
length = 1
while True:
    per_record = (length * depth_bits + 7) // 8
    total_bytes = per_record * records
    condition = total_bytes > limit_bytes if relation == "strictly_more" else total_bytes >= limit_bytes
    if condition:
        break
    length += 1
print(length)'''
    components = alphabet_components or {}
    solution = Solution(
        11,
        "memory_identifier",
        "minimum_serial_length",
        "solved",
        length,
        {
            "alphabet_size": alphabet_size,
            "alphabet_components": components,
            "records": records,
            "memory_limit_bytes": limit_bytes,
            "relation": relation,
            "depth_bits_per_character": depth_bits,
            "bytes_per_record": bytes_per_record(length),
            "total_bytes": total_bytes,
            "previous_length_total_bytes": previous_bytes,
        },
        [
            f"Мощность алфавита: {alphabet_size} символов; биты на символ: {depth_bits}.",
            f"Число серийных номеров: {records}.",
            f"Порог памяти: {memory_value} {memory_unit} = {limit_bytes} байт.",
            f"Минимальная длина, при которой общий объём удовлетворяет условию: {length}.",
        ],
        [
            "i = ceil(log2(alphabet_size)).",
            "bytes_per_record = ceil(length × i / 8).",
            "total_bytes = records × bytes_per_record.",
        ],
        code,
        explain_code(code),
        [
            f"Для длины {length} общий объём составляет {total_bytes} байт.",
            f"Для длины {length - 1} общий объём составляет {previous_bytes} байт.",
            "Порог сравнивается строго/нестрого так, как указано в условии.",
        ],
        confidence=96,
    )
    return _verify_solution(solution, length)


def solve_task11_alphabet(length: int, records: int, memory_value: int, memory_unit: str,
                          relation: str, target: str="max") -> Solution:
    scales={"байт":1,"Кбайт":1024,"Мбайт":1024**2,"Гбайт":1024**3}
    if memory_unit not in scales: raise ValueError("Неизвестная единица памяти")
    if min(length, records, memory_value) <= 0: raise ValueError("Все числовые параметры должны быть положительными")
    bound=memory_value*scales[memory_unit]
    def total_for(bits:int)->int:
        return ceil_div(length*bits,8)*records
    if target == "max" and relation in ("at_most", "strictly_less"):
        compare = (lambda v: v <= bound) if relation == "at_most" else (lambda v: v < bound)
        bits=1
        while compare(total_for(bits+1)):
            bits+=1
        alphabet=2**bits
        rule=f"Максимум: при {bits} бит на символ условие по памяти выполняется; при {bits+1} бит — уже нет."
        condition="<=" if relation == "at_most" else "<"
        code=f"""symbols = {length}
records = {records}
limit_bytes = {bound}
bits = 1
while ((symbols * (bits + 1) + 7) // 8) * records {condition} limit_bytes:
    bits += 1
answer = 2 ** bits
print(answer)"""
    elif target == "min" and relation in ("at_least", "strictly_more"):
        compare = (lambda v: v >= bound) if relation == "at_least" else (lambda v: v > bound)
        bits=1
        while not compare(total_for(bits)):
            bits+=1
        alphabet=2**(bits-1)+1
        rule=f"Минимальная мощность алфавита, требующая {bits} бит на символ: {alphabet}."
        condition=">=" if relation == "at_least" else ">"
        code=f"""symbols = {length}
records = {records}
limit_bytes = {bound}
bits = 1
while ((symbols * bits + 7) // 8) * records { '<' if relation == 'at_least' else '<=' } limit_bytes:
    bits += 1
answer = 2 ** (bits - 1) + 1
print(answer)"""
    else:
        raise ValueError("Нельзя однозначно определить конечный ответ: для максимума нужно верхнее ограничение, для минимума — нижнее.")
    # Код решения построен в той же ветви, что и вычисление ответа.
    steps=[f"Размер записи: {length} символов; записей: {records}.",f"Граница памяти: {memory_value} {memory_unit} = {bound} байт.",rule,f"Ответ: {alphabet}."]
    s=Solution(11,"memory_identifier","alphabet_capacity","solved",alphabet,
       {"length":length,"records":records,"memory_bytes":bound,"bits":bits,"relation":relation,"target":target,"total_bytes":total_for(bits)},
       steps,["B_record = ceil(L × i / 8)","B_total = K × B_record","2^(i−1) < A ≤ 2^i"],code,explain_code(code),
       [f"Фактическая память при {bits} бит на символ: {total_for(bits)} байт.","Порог проверен целочисленно."],confidence=96)
    return _verify_solution(s, alphabet)


def parse_task11(text: str) -> Solution:
    t=text.lower().replace("ё","е").replace("\u00a0"," ").replace("\u202f"," ")
    length_m=re.search(r"(?:состоящ\w* из|состоит из|содержит|длиной)\s*(\d[\d ]*)\s*символ",t)
    if not length_m:
        length_m=re.search(r"(\d[\d ]*)\s*символ\w*",t)
    count_m=re.search(r"(?:для\s+хранени\w*|при\s+хранени\w*|хранени\w*)\s*(\d[\d ]*)\s*(?:серийн\w*\s+номер\w*|номер\w*|идентификатор\w*|запис\w*|парол\w*|объект\w*)",t)
    if not count_m:
        count_m=re.search(r"(\d[\d ]*)\s*(?:серийн\w*\s+номер\w*|номер\w*|идентификатор\w*)",t)

    alpha_parts=[]
    for m in re.finditer(r"(\d[\d ]*)\s*[-‑]?\s*символьн\w*\s+(?:специальн\w+\s+)?алфавит",t):
        alpha_parts.append(clean_int(m.group(1)))
    for m in re.finditer(r"(\d[\d ]*)\s+(?:дополнительн\w*|специальн\w*)\s+символ\w*",t):
        value=clean_int(m.group(1))
        if value != 10:
            alpha_parts.append(value)
    if re.search(r"десятичн\w*\s+цифр|\b10\s+цифр",t) and 10 not in alpha_parts:
        alpha_parts.append(10)
    alphabet=sum(alpha_parts) if alpha_parts else None
    if alphabet is None:
        m=re.search(r"алфавит\w*\s+(?:содержит|состоит из)\s*(\d[\d ]*)\s*символ",t)
        if m: alphabet=clean_int(m.group(1))

    mem_pattern=(r"(не более|не превышает|не больше|не выше|не менее|не меньше|не ниже|"
                 r"менее|меньше|строго меньше|более|больше|строго больше)\s*(\d[\d ]*)\s*"
                 r"(килобайт\w*|кбайт|кб|мегабайт\w*|мбайт|мб|гигабайт\w*|гбайт|гб|байт)")
    memory_m=re.search(mem_pattern,t)
    if not memory_m:
        memory_m=re.search(r"отведено\s*(\d[\d ]*)\s*(кбайт|мбайт|гбайт|байт)",t)
    units={"байт":"байт","кбайт":"Кбайт","кб":"Кбайт","килобайт":"Кбайт",
           "мбайт":"Мбайт","мб":"Мбайт","мегабайт":"Мбайт",
           "гбайт":"Гбайт","гб":"Гбайт","гигабайт":"Гбайт"}

    if alphabet and length_m and count_m:
        if re.search(r"мбайт|мегабайт|мб\b",t): unit="Мбайт"
        elif re.search(r"кбайт|килобайт|кб\b",t): unit="Кбайт"
        elif re.search(r"гбайт|гигабайт|гб\b",t): unit="Гбайт"
        elif re.search(r"\bбайт\b",t): unit="байт"
        else:
            return Solution(11,"memory_identifier","total_storage","needs_input",missing=["Единица измерения итогового объёма памяти"],confidence=70)
        rounding="floor" if re.search(r"целую часть|целое число полных",t) else "ceil"
        return solve_task11_storage(clean_int(length_m.group(1)),clean_int(count_m.group(1)),alphabet,unit,rounding)

    # Минимальная длина серийного номера при известном алфавите и пороге памяти.
    if memory_m and alphabet and count_m and not length_m and re.search(r"минимальн\w*(?:\s+\w+){0,2}\s+длин", t):
        relation_text = memory_m.group(1)
        if relation_text in ("более", "больше", "строго больше"):
            relation = "strictly_more"
        elif relation_text in ("не менее", "не меньше", "не ниже"):
            relation = "at_least"
        else:
            return Solution(11, "memory_identifier", "minimum_serial_length", "needs_input",
                            missing=["Требуется нижняя граница памяти: «более» или «не менее»"], confidence=45)
        value = clean_int(memory_m.group(2))
        unit_token = memory_m.group(3).replace(" ", "")
        unit = next((v for k, v in units.items() if unit_token.startswith(k)), None)
        if unit is None:
            return Solution(11, "memory_identifier", "minimum_serial_length", "needs_input",
                            missing=["Единица измерения ограничения памяти"], confidence=45)
        latin_count = 26 if re.search(r"латинск\w*\s+букв", t) else 0
        digit_count = 10 if re.search(r"десятичн\w*\s+цифр|\b10\s+цифр", t) else 0
        special_count = sum(alpha_parts) - (10 if digit_count and 10 in alpha_parts else 0)
        alphabet_size = special_count + latin_count + digit_count
        try:
            return solve_task11_min_serial_length(
                alphabet_size,
                clean_int(count_m.group(1)),
                value,
                unit,
                relation,
                alphabet_components={
                    "decimal_digits": digit_count,
                    "latin_letters": latin_count,
                    "special_symbols": special_count,
                },
            )
        except ValueError as exc:
            return Solution(11, "memory_identifier", "minimum_serial_length", "needs_input",
                            warnings=[str(exc)], confidence=50)

    if memory_m and length_m and count_m:
        relation_text=memory_m.group(1) if len(memory_m.groups())==3 else "не более"
        if relation_text in ("не более","не превышает","не больше","не выше"):
            relation="at_most"
        elif relation_text in ("менее","меньше","строго меньше"):
            relation="strictly_less"
        elif relation_text in ("более","больше","строго больше"):
            relation="strictly_more"
        else:
            relation="at_least"
        value=clean_int(memory_m.group(2) if len(memory_m.groups())==3 else memory_m.group(1))
        unit_token=(memory_m.group(3) if len(memory_m.groups())==3 else memory_m.group(2))
        unit=next((v for k,v in units.items() if unit_token.startswith(k)),None)
        if unit is None:
            return Solution(11,"memory_identifier","alphabet_capacity","needs_input",missing=["Единица измерения ограничения памяти"],confidence=70)
        wants_max=bool(re.search(r"максимальн\w*",t))
        wants_min=bool(re.search(r"минимальн\w*",t))
        if wants_max and wants_min:
            return Solution(11,"memory_identifier","alphabet_capacity","needs_input",missing=["Уточните, требуется минимальная или максимальная мощность алфавита"],confidence=30)
        if not wants_max and not wants_min:
            return Solution(11,"memory_identifier","alphabet_capacity","needs_input",missing=["Уточните, требуется минимальная или максимальная мощность алфавита"],confidence=60)
        target="max" if wants_max else "min"
        try:
            return solve_task11_alphabet(clean_int(length_m.group(1)),clean_int(count_m.group(1)),value,unit,relation,target)
        except ValueError as exc:
            return Solution(11,"memory_identifier","alphabet_capacity","needs_input",warnings=[str(exc)],confidence=60)

    return Solution(11,"memory_identifier","unknown","needs_input",missing=["Не удалось извлечь длину записи, количество записей, размер памяти или мощность алфавита"],warnings=["Проверьте числа, единицы измерения и то, сформулирована ли верхняя/нижняя граница памяти."],confidence=30)

# ----------------------------- №14: позиционные системы -----------------------------
def _extract_base(text: str) -> int | None:
    patterns=[r"с\s+основанием\s*(\d+)",r"основани(?:ем|е)\s*(\d+)",r"в\s+(\d+)\s*[-‑]?ричн\w*\s+систем",r"в\s+(\d+)\s*[-‑]?ичной\s+систем"]
    for p in patterns:
        m=re.search(p,text.lower())
        if m:return int(m.group(1))
    return None


def _extract_arithmetic(text: str) -> str | None:
    raw=normalize_expression_text(text)
    low=raw.lower()
    start=None
    marker="арифметического выражения"
    if marker in low: start=low.index(marker)+len(marker)
    if start is None:
        marker="значение выражения"
        if marker in low: start=low.index(marker)+len(marker)
    if start is None:return None
    end=len(raw)
    for stop in ("записали", "где", "в системе", "определите", "сколько", "содержится"):
        pos=low.find(stop,start)
        if pos>=0:end=min(end,pos)
    fragment=raw[start:end].strip(" \n\r:;,.=")
    # Keep only a mathematical prefix; brackets and ASCII operators are allowed.
    fragment=re.sub(r"[₀-₉]+", "", fragment)
    fragment=re.sub(r"\s+", "", fragment)
    # Reject fragments with alphabetic prose or variables (handled in dedicated solvers).
    if not fragment or re.search(r"[A-WYZА-Яа-я]",fragment,re.I):return None
    if not re.fullmatch(r"[0-9x+*/()\-]+",fragment,re.I):return None
    return fragment


def _predicate_from_text(text: str):
    t=normalize_task_text(text)
    if re.search(r"ч[её]тн\w*[^.]{0,60}(?:больше|превыша\w*)\s*(\d+)",t) or re.search(r"(?:больше|превыша\w*)\s*(\d+)[^.]{0,60}ч[её]тн\w*",t):
        m=re.search(r"(?:больше|превыша\w*)\s*(\d+)",t)
        threshold=int(m.group(1)) if m else 9
        return (lambda d:d>threshold and d%2==0),f"цифра > {threshold} и чётная"
    if re.search(r"(?:ровно|содержит)\s*\d+\s+нул",t) or "нулей" in t or "нул" in t:
        return (lambda d:d==0),"digit == 0"
    m=re.search(r"(?:больше|превыша\w*|превосход\w*|выше|свыше|старше)\s*(\d+)",t)
    if m:
        k=int(m.group(1)); return (lambda d:d>k),f"digit > {k}"
    m=re.search(r"(?:равн\w*|значени\w*\s*=)\s*(\d+)",t)
    if m:
        k=int(m.group(1)); return (lambda d:d==k),f"digit == {k}"
    return None,None


def _base22_unknown_digit(text: str, base: int) -> Solution | None:
    t=normalize_expression_text(text)
    if not re.search(r"\d[xX]\d",t) or not re.search(r"делит\w*\s+(?:без\s+остатка|на)|кратн\w*",t.lower()):return None
    start=t.lower().find("арифметического выражения")
    if start>=0:t=t[start+len("арифметического выражения"):]
    stop=re.search(r"определите|найдите|при котором",t,re.I)
    if stop:t=t[:stop.start()]
    tokens=re.findall(r"(?<![A-Za-z0-9])([0-9A-Z]*x[0-9A-Z]*)(?![A-Za-z0-9])",t,re.I)
    tokens=[z for z in tokens if any(ch.isdigit() for ch in z)]
    if not tokens:return None
    modulus_m=re.search(r"(?:кратн\w*|делит\w*\s+на)\s*(\d+)",text.lower())
    if not modulus_m:return None
    modulus=int(modulus_m.group(1))
    best=None
    for x in range(base):
        total=sum(int(tok.replace("x",DIGITS[x]).replace("X",DIGITS[x]),base) for tok in tokens)
        if total%modulus==0:
            best=(x,total)
            break
    if best is None:
        return Solution(14,"base_conversion","unknown_digit_divisibility","unsolved",warnings=["Не найдено подходящей цифры x."],confidence=85)
    x,total=best
    answer=total//modulus
    token_literal=", ".join(repr(z) for z in tokens)
    code=f"""digits = {DIGITS[:base]!r}
base = {base}
modulus = {modulus}
templates = [{token_literal}]
for x in range(base):
    total = sum(int(word.replace('x', digits[x]).replace('X', digits[x]), base) for word in templates)
    if total % modulus == 0:
        print(total // modulus)
        break"""
    s=Solution(14,"base_conversion","unknown_digit_divisibility","solved",answer,
      {"base":base,"x":x,"terms":tokens,"total":total,"divisor":modulus},
      [f"Перебираем цифру x от 0 до {base-1}.",f"Для x = {x} сумма значений операндов равна {total}.",f"{total} делится на {modulus} без остатка.",f"Частное: {total} / {modulus} = {answer}."],
      ["Значение записи вычисляется по схеме Горнера.","Первое найденное x — минимальное."],code,explain_code(code),
      ["Все символы операндов допустимы в выбранном основании.","Делимость проверена точным остатком."],confidence=96)
    return _verify_solution(s, answer)


def _search_x_zero_digits(text: str, base: int, expression: str) -> Solution | None:
    t=text.lower()
    m=re.search(r"(?:не превыша\w*|не более|не больше)\s*(\d+)",t)
    if not m or not re.search(r"ровно\s*\d+\s+нул",t):return None
    bound=int(m.group(1))
    count_m=re.search(r"ровно\s*(\d+)\s+нул",t)
    target=int(count_m.group(1))
    direction="max" if "наибольш" in t else "min"
    found=[]
    for x in range(1,bound+1):
        try:n=safe_integer_expression(expression.replace("x",str(x)))
        except ValueError:return None
        c,_=count_base_digits(n,base,lambda d:d==0)
        if c==target:found.append(x)
    if not found:return Solution(14,"base_conversion","search_x_digit_count","unsolved",warnings=["В заданном диапазоне не найден x с требуемым количеством нулей."],confidence=90)
    x=max(found) if direction=="max" else min(found)
    code=f"""base = {base}
limit = {bound}
target_zeros = {target}
answer = None
for x in range(1, limit + 1):
    number = {expression}
    zeros = 0
    if number == 0:
        zeros = 1
    while number > 0:
        number, digit = divmod(number, base)
        if digit == 0:
            zeros += 1
    if zeros == target_zeros:
        answer = x
print(answer)"""
    s=Solution(14,"base_conversion","search_x_digit_count","solved",x,
      {"base":base,"x":x,"bound":bound,"target_zeros":target,"solutions":len(found)},
      [f"Проверили все x от 1 до {bound}.",f"Для x = {x} число содержит ровно {target} нулей в основании {base}.",f"Выбран {'наибольший' if direction=='max' else 'наименьший'} подходящий x."],
      ["Число переводится в основание b последовательным делением с остатком.","Условия на x проверяются полным перебором допустимого диапазона."],code,explain_code(code),
      ["Перебран весь указанный диапазон x.","Количество нулей подсчитано по всем разрядам."],confidence=96)
    return _verify_solution(s, x)



def _unknown_base_divisibility(text: str) -> Solution | None:
    t=text.lower()
    if not re.search(r"основани\w*\s+b|основанием\s+переменн\w*\s+b|основанием b",t): return None
    if not re.search(r"наименьш\w*\s+(?:основани\w*|b)",t): return None
    m=re.search(r"(?:кратн\w*|делит\w*\s+на)\s*(\d+)",t)
    if not m:return None
    divisor=int(m.group(1))
    # Берём операнды, записанные в основании b: 530_b, 5204_b, 119_b.
    raw=re.findall(r"(?<![A-Za-z0-9])([0-9A-Z]+)\s*[_₍]?b(?:[₎}]|\b)",text,re.I)
    if not raw:
        expr_part=text.split(":",1)[-1]
        raw=re.findall(r"(?<![A-Za-z0-9])([0-9A-Z]{2,})(?=\s*[,;+])",expr_part,re.I)
    if not raw:return None
    minimum=max(DIGITS.index(ch.upper()) for word in raw for ch in word)+1
    answer=None; total_found=None
    for base in range(minimum,37):
        try:total=sum(int(word,base) for word in raw)
        except ValueError:continue
        if total%divisor==0:
            answer=base;total_found=total;break
    if answer is None:return None
    quoted=", ".join(repr(w) for w in raw)
    code=f"""digits = {DIGITS!r}
terms = [{quoted}]
minimum_base = {minimum}
for base in range(minimum_base, 37):
    total = 0
    for word in terms:
        value = 0
        for ch in word:
            value = value * base + digits.index(ch.upper())
        total += value
    if total % {divisor} == 0:
        print(base)
        break"""
    s=Solution(14,"base_conversion","unknown_base_divisibility","solved",answer,
      {"terms":raw,"base":answer,"divisor":divisor,"total":total_found},
      [f"Минимально допустимое основание: {minimum} (оно больше наибольшей цифры).",f"При основании {answer} сумма равна {total_found}.",f"{total_found} делится на {divisor} без остатка.",f"Первое подходящее основание: {answer}."],
      ["Значение позиционной записи вычисляется схемой Горнера.","Основания перебираются по возрастанию."],code,explain_code(code),
      ["Все цифры меньше найденного основания.","Проверены основания от минимально допустимого до первого подходящего."],confidence=92)
    return _verify_solution(s, answer)



def _looks_like_lost_power_markers(expression: str) -> bool:
    """Detects likely OCR loss such as 3*2710 + 2*915 - 5*320 without silently guessing powers."""
    if "**" in expression or "^" in expression:
        return False
    factors=re.findall(r"\*([0-9]{3,})",expression)
    if len(factors)<3:
        return False
    # Three or more long multipliers in a power-counting expression are ambiguous after OCR.
    # We deliberately request clarification rather than rewriting them as powers.
    return True


def parse_task14(text: str) -> Solution:
    t=normalize_expression_text(text)
    unknown_base=_unknown_base_divisibility(text)
    if unknown_base is not None:return unknown_base
    base=_extract_base(text)
    if base is None:
        return Solution(14,"base_conversion","unknown","needs_input",missing=["Основание системы счисления"],confidence=20)
    if not 2<=base<=36:
        return Solution(14,"base_conversion","invalid_base","unsolved",warnings=["Основание должно находиться в диапазоне 2..36"],confidence=99)
    unknown=_base22_unknown_digit(text,base)
    if unknown is not None:return unknown
    expression=_extract_arithmetic(text)
    if expression is None:
        return Solution(14,"base_conversion","unknown","needs_input",missing=["Арифметическое выражение в однозначной записи"],warnings=["Если при копировании из PDF степени потеряли верхние индексы, восстановите их через **, например 7**170. Программа не будет угадывать отсутствующие степени."],confidence=25)
    if _looks_like_lost_power_markers(expression):
        return Solution(14,"base_conversion","ambiguous_expression","needs_input",missing=["Подтвердите множители: это обычные числа или степени?"],warnings=["Обнаружены несколько длинных множителей без явного знака степени. Например, 2710 может означать число 2710 или 27**10. Программа не выбирает вариант автоматически. Используйте ** для степеней."],confidence=45)
    search=_search_x_zero_digits(text,base,expression)
    if search is not None:return search
    try:n=safe_integer_expression(expression)
    except ValueError as exc:
        return Solution(14,"base_conversion","expression_error","needs_input",warnings=[str(exc)],confidence=30)
    if n<0:
        return Solution(14,"base_conversion","negative_number","needs_input",warnings=["Для отрицательного значения требуется уточнить, считать ли знак и цифры модуля."],confidence=60)
    predicate,label=_predicate_from_text(text)
    if predicate is None:
        return Solution(14,"base_conversion","digit_condition_unknown","needs_input",missing=["Условие отбора цифр: равны нулю, больше заданного значения, чётные и т. п."],confidence=40)
    count,digits=count_base_digits(n,base,predicate)
    # Минимальный копируемый код без номеров строк и префиксов.
    if label=="digit == 0": condition="digit == 0"
    elif "и чётная" in label:
        k=int(re.search(r"\d+",label).group());condition=f"digit > {k} and digit % 2 == 0"
    else:
        k=int(re.search(r"\d+",label).group());condition=f"digit > {k}"
    initial_count = "count = int(number == 0)" if label == "digit == 0" else "count = 0"
    code=f"""number = {expression}
base = {base}
{initial_count}
while number > 0:
    number, digit = divmod(number, base)
    if {condition}:
        count += 1
print(count)"""
    s=Solution(14,"base_conversion","count_digits","solved",count,
      {"expression":expression,"value_bits":n.bit_length(),"base":base,"digit_count":len(digits),"matching_digits":count,"predicate":label},
      [f"Значение выражения вычислено точно (длина: {n.bit_length()} бит).",f"Основание системы счисления: {base}.",f"Количество цифр в записи: {len(digits)}.",f"Цифр, удовлетворяющих критерию ({label}): {count}."],
      ["digit = n mod base","n = n // base","Счётчик увеличивается, если выполняется условие отбора."],code,explain_code(code),
      ["Число вычислено целочисленно; float не используется.","Все цифры находятся в диапазоне 0..base−1.","Код решения отдельно скомпилирован и проверен."],confidence=96)
    return _verify_solution(s, count)
