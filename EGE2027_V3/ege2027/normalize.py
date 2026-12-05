"""Нормализация русского текста условия ЕГЭ в канонический текстовый слой."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Final


_MOJIBAKE_TRANSLATION: Final[tuple[tuple[str, str], ...]] = (
    ("Г—", "×"), ("Ã—", "×"), ("в‰¤", "≤"), ("в‰Ґ", "≥"),
    ("â‰¤", "≤"), ("â‰¥", "≥"), ("в€’", "−"), ("âˆ’", "−"),
    ("â€“", "−"), ("вЂ“", "−"),
)
_OPERATOR_TRANSLATION: Final[dict[str, str]] = {
    "×": "*",
    "·": "*",
    "∙": "*",
    "⋅": "*",
    "−": "-",
    "–": "-",
    "—": "-",
    "≤": "<=",
    "≥": ">=",
    "≠": "!=",
    "＝": "=",
    "∧": " and ",
    "∨": " or ",
    "¬": " not ",
}
_SUPERSCRIPT_DIGITS: Final[dict[str, str]] = str.maketrans(
    {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
     "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9"}
)
_NUMERAL_WORDS: Final[dict[str, str]] = {
    "ноль": "0", "нуль": "0", "один": "1", "одна": "1", "одно": "1",
    "одного": "1", "одной": "1", "одному": "1", "одну": "1",
    "два": "2", "две": "2", "двух": "2", "двумя": "2",
    "три": "3", "трех": "3", "трем": "3", "тремя": "3",
    "четыре": "4", "четырех": "4", "четырьмя": "4",
    "пять": "5", "пяти": "5", "пятью": "5",
    "шесть": "6", "шести": "6", "шестью": "6",
    "семь": "7", "семи": "7", "семью": "7",
    "восемь": "8", "восьми": "8", "восьмью": "8",
    "девять": "9", "девяти": "9", "девятью": "9",
    "десять": "10", "десяти": "10", "десятью": "10",
    "одиннадцать": "11", "одиннадцати": "11",
    "двенадцать": "12", "двенадцати": "12",
    "тринадцать": "13", "тринадцати": "13",
    "четырнадцать": "14", "четырнадцати": "14",
    "пятнадцать": "15", "пятнадцати": "15",
    "шестнадцать": "16", "шестнадцати": "16",
    "семнадцать": "17", "семнадцати": "17",
    "восемнадцать": "18", "восемнадцати": "18",
    "девятнадцать": "19", "девятнадцати": "19",
    "двадцать": "20", "двадцати": "20",
    "тридцать": "30", "тридцати": "30",
    "сорок": "40", "сорока": "40",
    "пятьдесят": "50", "пятидесяти": "50",
    "шестьдесят": "60", "шестидесяти": "60",
    "семьдесят": "70", "семидесяти": "70",
    "восемьдесят": "80", "восьмидесяти": "80",
    "девяносто": "90", "девяноста": "90",
    "сто": "100", "ста": "100",
}
_UNIT_ALIASES: Final[dict[str, str]] = {
    "бит": "bit", "бита": "bit", "битов": "bit",
    "байт": "byte", "байта": "byte", "байтов": "byte",
    "кбайт": "kibibyte_or_kilobyte", "кб": "kibibyte_or_kilobyte",
    "килобайт": "kibibyte_or_kilobyte", "килобайта": "kibibyte_or_kilobyte",
    "мбайт": "mebibyte_or_megabyte", "мб": "mebibyte_or_megabyte",
    "мегабайт": "mebibyte_or_megabyte", "мегабайта": "mebibyte_or_megabyte",
    "гбайт": "gibibyte_or_gigabyte", "гб": "gibibyte_or_gigabyte",
    "гигабайт": "gibibyte_or_gigabyte", "гигабайта": "gibibyte_or_gigabyte",
    "миллисекунд": "millisecond", "мс": "millisecond",
    "секунд": "second", "сек": "second", "час": "hour", "часов": "hour",
    "герц": "hertz", "гц": "hertz", "килогерц": "kilohertz", "кгц": "kilohertz",
    "пиксел": "pixel", "пикселей": "pixel",
}
_BASE_MARKERS: Final[tuple[tuple[int, tuple[str, ...]], ...]] = (
    (2, ("двоичн", "бинарн")),
    (8, ("восьмеричн",)),
    (10, ("десятичн",)),
    (16, ("шестнадцатеричн",)),
)


@dataclass(frozen=True)
class NormalizedText:
    """Результат нормализации и явно извлечённые, но не додуманные параметры."""

    source: str
    text: str
    numbers: tuple[str, ...]
    units: tuple[str, ...]
    number_system_base: int | None
    unit_system: str
    unit_power_base: int | None
    ambiguous_slots: tuple[str, ...]


def _replace_numerals(text: str) -> str:
    """Заменяет числительные и собирает составные значения до 999."""
    pattern = re.compile(
        r"\b(" + "|".join(sorted(map(re.escape, _NUMERAL_WORDS), key=len, reverse=True)) + r")\b",
        re.IGNORECASE,
    )
    matches = list(pattern.finditer(text))
    output: list[str] = []
    cursor = 0
    index = 0
    hundreds = {100, 200, 300, 400, 500, 600, 700, 800, 900}
    tens = {20, 30, 40, 50, 60, 70, 80, 90}
    units = set(range(1, 10))
    while index < len(matches):
        first = matches[index]
        value = int(_NUMERAL_WORDS[first.group(1).lower()])
        last_index = index

        def adjacent_value(current: int) -> int | None:
            """Возвращает следующее числительное, только если слова разделены пробелами."""
            next_index = current + 1
            if next_index >= len(matches):
                return None
            gap = text[matches[current].end():matches[next_index].start()]
            if not gap or not gap.isspace():
                return None
            return int(_NUMERAL_WORDS[matches[next_index].group(1).lower()])

        next_value = adjacent_value(index)
        if value in hundreds and next_value is not None:
            if next_value in tens:
                value += next_value
                last_index += 1
                third_value = adjacent_value(last_index)
                if third_value in units:
                    value += third_value
                    last_index += 1
            elif next_value in units or 10 <= next_value <= 19:
                value += next_value
                last_index += 1
        elif value in tens and next_value in units:
            value += next_value
            last_index += 1

        output.append(text[cursor:first.start()])
        output.append(str(value))
        cursor = matches[last_index].end()
        index = last_index + 1

    output.append(text[cursor:])
    return "".join(output)


def normalize_text(text: str) -> NormalizedText:
    """Нормализует символы и фиксирует неоднозначности без угадывания данных."""
    source = text
    value = text.replace("\ufeff", "").replace("\u200b", "")
    value = value.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2009", " ")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    for marker, replacement in _MOJIBAKE_TRANSLATION:
        value = value.replace(marker, replacement)
    value = re.sub(r"(?<=\d)_(?=\d)", "-", value)
    for marker, replacement in _OPERATOR_TRANSLATION.items():
        value = value.replace(marker, replacement)
    value = re.sub(
        r"(?<=[0-9)])([⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
        lambda match: "**" + match.group(1).translate(_SUPERSCRIPT_DIGITS),
        value,
    )
    value = value.replace("Ё", "Е").replace("ё", "е").lower()
    value = _replace_numerals(value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r" *\n *", "\n", value).strip()

    numbers = tuple(re.findall(r"(?<![\w])\d+(?:[.,]\d+)?(?![\w])", value))
    words = re.findall(r"[a-zа-яё]+", value)
    units = tuple(sorted({_UNIT_ALIASES[word] for word in words if word in _UNIT_ALIASES}))
    base = None
    for candidate, markers in _BASE_MARKERS:
        if any(marker in value for marker in markers):
            base = candidate
            break
    if base is None:
        numeric_base = re.search(
            r"(?:основани(?:ем|е|и|я|ю)\s*(\d+)|в\s*(\d+)\s*[- ]?ричн\w*\s+систем)",
            value,
        )
        if numeric_base:
            raw_base = next(group for group in numeric_base.groups() if group is not None)
            candidate = int(raw_base)
            if 2 <= candidate <= 36:
                base = candidate

    # Соглашение о приставках фиксируется только при явном указании правила.
    binary_rule = bool(
        re.search(
            r"(?:2\s*(?:\*\*|\^)\s*10\s*(?:бит|байт)|"
            r"(?:киб|миб|гиб)\b|двоичн\w*\s+(?:приставк\w*|единиц\w*))",
            value,
        )
    )
    decimal_rule = bool(
        re.search(
            r"(?:10\s*(?:\*\*|\^)\s*3\s*(?:бит|байт)|"
            r"(?:си[- ]?приставк\w*|десятичн\w*\s+(?:приставк\w*|единиц\w*)))",
            value,
        )
    )
    binary_rule = binary_rule or bool(
        re.search(
            r"(?:кбайт|кб|килобайт\w*)\s*(?:=|рав\w*|составля\w*)\s*"
            r"2\s*(?:\*\*|\^)\s*10\s*байт",
            value,
        )
    )
    decimal_rule = decimal_rule or bool(
        re.search(
            r"(?:кбайт|кб|килобайт\w*)\s*(?:=|рав\w*|составля\w*)\s*"
            r"10\s*(?:\*\*|\^)\s*3\s*байт",
            value,
        )
    )
    ambiguity = []
    if binary_rule and decimal_rule:
        unit_system = "unspecified"
        unit_power_base = None
        ambiguity.append("В условии одновременно указаны двоичное и десятичное соглашения о единицах; требуется уточнение.")
    elif binary_rule:
        unit_system = "binary"
        unit_power_base = 2
    elif decimal_rule:
        unit_system = "decimal"
        unit_power_base = 10
    else:
        unit_system = "unspecified"
        unit_power_base = None
        if any(unit.startswith(("kibibyte_or_", "mebibyte_or_", "gibibyte_or_")) for unit in units):
            ambiguity.append("Приставка Кбайт/Мбайт/Гбайт неоднозначна без явного соглашения о степени основания 2 или 10.")

    if "_" in value:
        ambiguity.append("В тексте есть символ '_' — проверьте, не заменил ли OCR знак или индекс.")
    if re.search(r"(?<![a-zа-яё])\d+[a-zа-яё]{1,3}\d+(?!\w)", value):
        ambiguity.append("Возможна потеря верхнего индекса или знака умножения; степень автоматически не восстановлена.")
    return NormalizedText(
        source=source,
        text=value,
        numbers=numbers,
        units=units,
        number_system_base=base,
        unit_system=unit_system,
        unit_power_base=unit_power_base,
        ambiguous_slots=tuple(ambiguity),
    )


def normalize_task_text(text: str) -> str:
    """Возвращает только канонизированную строку для классификатора."""
    return normalize_text(text).text
