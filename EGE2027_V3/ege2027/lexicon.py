"""Детерминированный лексикон синонимов для формулировок ЕГЭ."""
from __future__ import annotations

from dataclasses import dataclass
import re

from .normalize import normalize_task_text


@dataclass(frozen=True)
class SynonymGroup:
    """Группа поверхностных форм с одной предметной семантикой."""

    key: str
    domain: str
    canonical: str
    variants: tuple[str, ...]


_RAW_GROUPS: tuple[tuple[str, str, str, tuple[str, ...]], ...] = (
    ("quantity.count_total", "quantity", "количество", ("количество", "число", "сколько")),
    ("quantity.count_rows", "quantity", "число строк", ("количество строк", "число строк", "сколько строк")),
    ("quantity.count_columns", "quantity", "число столбцов", ("количество столбцов", "число столбцов", "сколько столбцов")),
    ("quantity.count_digits", "quantity", "количество цифр", ("количество цифр", "число цифр", "сколько цифр")),
    ("quantity.count_places", "quantity", "количество разрядов", ("количество разрядов", "число разрядов", "сколько разрядов")),
    ("quantity.count_symbols", "quantity", "количество символов", ("количество символов", "число символов", "сколько символов")),
    ("quantity.count_words", "quantity", "количество слов", ("количество слов", "число слов", "сколько слов")),
    ("quantity.count_occurrences", "quantity", "число вхождений", ("число вхождений", "количество появлений", "сколько раз встречается")),
    ("quantity.count_matches", "quantity", "число подходящих", ("количество подходящих", "число подходящих", "сколько удовлетворяют")),
    ("quantity.count_ways", "quantity", "количество способов", ("число способов", "количество вариантов", "сколько способов")),
    ("quantity.how_many", "quantity", "сколько", ("сколько", "определите количество", "найдите число")),
    ("quantity.at_least", "quantity", "не менее", ("не менее", "как минимум", "минимум")),
    ("quantity.at_most", "quantity", "не более", ("не более", "не превышает", "не больше", "максимум")),
    ("quantity.exactly", "quantity", "ровно", ("ровно", "точно", "в точности")),
    ("quantity.more_than", "quantity", "больше", ("больше", "превышает", "свыше", "более чем")),
    ("quantity.less_than", "quantity", "меньше", ("меньше", "менее", "ниже", "не достигает")),
    ("quantity.no_more", "quantity", "не больше", ("не больше", "не выше", "не превосходит")),
    ("quantity.no_less", "quantity", "не меньше", ("не меньше", "не ниже", "не уступает")),
    ("quantity.minimum", "quantity", "минимум", ("минимум", "наименьшее", "минимальное значение")),
    ("quantity.maximum", "quantity", "максимум", ("максимум", "наибольшее", "максимальное значение")),
    ("quantity.greatest", "quantity", "наибольший", ("наибольший", "самый большой", "максимальный")),
    ("quantity.least", "quantity", "наименьший", ("наименьший", "самый маленький", "минимальный")),
    ("quantity.unique", "quantity", "различные", ("различные", "неповторяющиеся", "все разные")),
    ("quantity.distinct", "quantity", "уникальные", ("уникальные", "различные значения", "без повторений")),
    ("quantity.repeated", "quantity", "повторяющиеся", ("повторяющиеся", "дублирующиеся", "встречаются несколько раз")),
    ("quantity.integer", "quantity", "целое", ("целое число", "целочисленный", "целая часть")),
    ("quantity.natural", "quantity", "натуральное", ("натуральное число", "положительное целое")),
    ("quantity.positive", "quantity", "положительное", ("положительное", "больше нуля", "строго положительное")),
    ("quantity.negative", "quantity", "отрицательное", ("отрицательное", "меньше нуля", "строго отрицательное")),
    ("quantity.remainder", "quantity", "остаток", ("остаток", "остаток от деления", "по модулю")),
    ("quantity.quotient", "quantity", "частное", ("частное", "результат деления", "целое частное")),
    ("quantity.floor", "quantity", "целая часть", ("целая часть", "округлить вниз", "пол целой части")),
    ("quantity.ceil", "quantity", "округление вверх", ("округлить вверх", "верхнее целое", "округление к большему")),
    ("comparison.greater", "comparison", "строго больше", ("больше", "превышает", "превосходит", "строго больше", "свыше", "выше", "более чем")),
    ("comparison.greater_equal", "comparison", "не меньше", ("не меньше", "больше или равно", "не ниже", "как минимум")),
    ("comparison.less", "comparison", "строго меньше", ("меньше", "менее", "строго меньше", "ниже")),
    ("comparison.less_equal", "comparison", "не больше", ("не больше", "меньше или равно", "не превышает", "не выше")),
    ("comparison.equal", "comparison", "равно", ("равно", "равняется", "равен", "совпадает с")),
    ("comparison.not_equal", "comparison", "не равно", ("не равно", "отлично от", "не совпадает")),
    ("comparison.divisible", "comparison", "делится", ("делится", "делятся", "делится без остатка", "делятся без остатка", "кратно")),
    ("comparison.multiple", "comparison", "кратность", ("кратность", "кратно числу", "кратен")),
    ("comparison.factor", "comparison", "делитель", ("делитель", "делители", "нацело делит")),
    ("comparison.prime", "comparison", "простое", ("простое число", "простых чисел", "простые множители")),
    ("comparison.composite", "comparison", "составное", ("составное число", "непростое")),
    ("comparison.semiprime", "comparison", "полупростое", ("полупростое", "произведение двух простых")),
    ("comparison.even", "comparison", "чётное", ("чётное", "четное", "делится на два")),
    ("comparison.odd", "comparison", "нечётное", ("нечётное", "нечетное", "не делится на два")),
    ("comparison.consecutive", "comparison", "последовательные", ("последовательные", "идущие подряд", "соседние по значению")),
    ("comparison.adjacent", "comparison", "соседние", ("соседние", "смежные", "рядом друг с другом")),
    ("comparison.strict", "comparison", "строго", ("строго", "без равенства", "не включая границу")),
    ("comparison.interval_closed", "comparison", "замкнутый отрезок", ("отрезок", "включая концы", "включительно")),
    ("comparison.interval_open", "comparison", "открытый интервал", ("интервал", "не включая концы", "строго между")),
    ("number.digit", "number_system", "цифра", ("цифра", "цифры", "цифр")),
    ("number.digit_value", "number_system", "числовое значение цифры", ("значение цифры", "числовое значение разряда", "значение разряда")),
    ("number.place", "number_system", "разряд", ("разряд", "разряда", "разрядов", "позиция цифры")),
    ("number.base", "number_system", "основание системы", ("основание системы", "основание счисления", "система с основанием")),
    ("number.binary", "number_system", "двоичная система", ("двоичная система", "бинарная запись", "в двоичном виде")),
    ("number.octal", "number_system", "восьмеричная система", ("восьмеричная система", "в восьмеричном виде")),
    ("number.decimal", "number_system", "десятичная система", ("десятичная система", "в десятичном виде")),
    ("number.hex", "number_system", "шестнадцатеричная система", ("шестнадцатеричная система", "в шестнадцатеричном виде")),
    ("number.record", "number_system", "запись числа", ("запись числа", "представление числа", "изображение числа цифрами")),
    ("number.radix", "number_system", "система счисления", ("система счисления", "позиционная система", "основание")),
    ("number.power", "number_system", "степень", ("степень", "возведение в степень", "показатель степени")),
    ("number.exponent", "number_system", "показатель", ("показатель", "экспонента", "верхний индекс")),
    ("number.significant", "number_system", "значащая цифра", ("значащая цифра", "значащие цифры")),
    ("number.leading_zero", "number_system", "ведущий ноль", ("ведущий ноль", "ноль в начале записи")),
    ("number.trailing_zero", "number_system", "последний ноль", ("последний ноль", "ноль в конце записи")),
    ("table.row", "table", "строка таблицы", ("строка таблицы", "строки таблицы", "строка")),
    ("table.column", "table", "столбец таблицы", ("столбец таблицы", "столбцы", "колонка")),
    ("table.cell", "table", "ячейка", ("ячейка", "ячейки", "клетка таблицы")),
    ("table.header", "table", "заголовок", ("заголовок", "шапка таблицы", "первая строка")),
    ("table.sheet", "table", "лист", ("лист", "лист книги", "страница таблицы")),
    ("table.range", "table", "диапазон", ("диапазон", "область ячеек", "адрес ячейки")),
    ("table.merged", "table", "объединённые ячейки", ("объединённые ячейки", "слияние ячеек", "merged cells")),
    ("table.empty", "table", "пустая ячейка", ("пустая ячейка", "пустые ячейки", "незаполненная ячейка")),
    ("table.formula", "table", "формула ячейки", ("формула ячейки", "формулы", "выражение в ячейке")),
    ("table.cached", "table", "кэшированное значение", ("кэшированное значение", "сохранённый результат формулы")),
    ("table.shared_string", "table", "общая строка", ("shared strings", "общие строки", "таблица общих строк")),
    ("table.inline_string", "table", "встроенная строка", ("inline string", "встроенный текст", "строка внутри ячейки")),
    ("table.csv", "table", "csv", ("csv", "файл csv", "значения через разделитель")),
    ("table.delimiter", "table", "разделитель", ("разделитель", "знак разделения", "символ-разделитель")),
    ("table.decimal", "table", "десятичная запятая", ("десятичная запятая", "запятая в дробном числе", "десятичный разделитель")),
    ("table.encoding", "table", "кодировка", ("кодировка", "кодировка файла", "cp1251", "utf-8")),
    ("table.identifier", "table", "идентификатор", ("идентификатор", "id записи", "номер записи")),
    ("table.filter", "table", "фильтрация строк", ("отфильтровать строки", "отбор строк", "подходящие строки")),
    ("text.word", "text", "слово", ("слово", "слова", "слов")),
    ("text.token", "text", "токен", ("токен", "лексема", "единица текста")),
    ("text.letter", "text", "буква", ("буква", "буквы", "букв")),
    ("text.substring", "text", "подстрока", ("подстрока", "фрагмент строки", "часть строки")),
    ("text.fragment", "text", "фрагмент", ("фрагмент", "участок строки", "подпоследовательность")),
    ("text.contiguous", "text", "непрерывный", ("непрерывный", "подряд идущий", "без пропусков")),
    ("text.valid", "text", "корректный", ("корректный", "допустимый", "правильный")),
    ("text.arithmetic", "text", "арифметический", ("арифметический", "математическое выражение", "операнды и знаки")),
    ("text.sequence", "text", "последовательность", ("последовательность", "ряд значений", "набор по порядку")),
    ("text.pair", "text", "пара", ("пара", "двойка соседних элементов", "двухэлементная группа")),
    ("text.neighbor", "text", "соседний элемент", ("соседний элемент", "следующий элемент", "предыдущий элемент")),
    ("text.prefix", "text", "префикс", ("префикс", "начало строки", "начальная часть")),
    ("text.suffix", "text", "суффикс", ("суффикс", "конец строки", "конечная часть")),
    ("text.alphabetical", "text", "алфавитный порядок", ("алфавитный порядок", "лексикографический порядок", "по алфавиту")),
    ("text.index", "text", "номер позиции", ("номер позиции", "индекс", "порядковый номер")),
    ("text.chapter", "text", "глава", ("глава", "раздел книги", "часть произведения")),
    ("text.heading", "text", "заголовок главы", ("заголовок главы", "название главы", "метка раздела")),
    ("text.case", "text", "регистр", ("регистр", "верхний регистр", "нижний регистр")),
    ("text.whole_word", "text", "отдельное слово", ("отдельное слово", "слово целиком", "самостоятельная лексема")),
    ("text.frequency", "text", "частота", ("частота", "частотность", "сколько раз встречается")),
    ("network.address", "network", "ip адрес", ("ip-адрес", "ip адрес", "адрес узла")),
    ("network.mask", "network", "маска", ("маска сети", "маска подсети", "маска")),
    ("network.subnet", "network", "подсеть", ("подсеть", "адрес сети", "сетевая часть")),
    ("network.host", "network", "узел", ("узел", "хост", "адрес компьютера")),
    ("network.broadcast", "network", "широковещательный адрес", ("широковещательный адрес", "broadcast")),
    ("network.octet", "network", "октет", ("октет", "октеты", "байт ip адреса")),
    ("network.prefix", "network", "префикс сети", ("префикс сети", "длина маски", "cidr")),
    ("network.gateway", "network", "шлюз", ("шлюз", "шлюз по умолчанию")),
    ("network.ipv4", "network", "ipv4", ("ipv4", "ipv4 адрес", "адрес версии 4")),
    ("network.binary_mask", "network", "двоичная маска", ("двоичная маска", "маска в двоичной записи")),
    ("logic.truth_table", "logic", "таблица истинности", ("таблица истинности", "таблица значений функции")),
    ("logic.boolean", "logic", "логическая функция", ("логическая функция", "булева функция", "функция алгебры логики")),
    ("logic.expression", "logic", "логическое выражение", ("логическое выражение", "формула логики", "логическая формула")),
    ("logic.variable", "logic", "переменная", ("переменная", "логическая переменная", "аргумент функции")),
    ("logic.column_order", "logic", "порядок столбцов", ("порядок столбцов", "расположение переменных", "перестановка столбцов")),
    ("logic.implication", "logic", "импликация", ("импликация", "следование", "если то")),
    ("logic.negation", "logic", "отрицание", ("отрицание", "не", "инверсия")),
    ("logic.conjunction", "logic", "конъюнкция", ("конъюнкция", "логическое и", "одновременно")),
    ("logic.disjunction", "logic", "дизъюнкция", ("дизъюнкция", "логическое или", "хотя бы одно")),
    ("logic.equivalence", "logic", "эквивалентность", ("эквивалентность", "равносильность", "тогда и только тогда")),
    ("logic.fano", "logic", "условие фано", ("условие фано", "префиксный код", "кодовые слова")),
    ("algorithm.recurrence", "algorithm", "рекуррентная зависимость", ("рекуррентная зависимость", "рекуррентная формула", "рекуррентное соотношение")),
    ("algorithm.base_case", "algorithm", "базовое значение", ("базовое значение", "начальное значение", "условие остановки")),
    ("algorithm.iteration", "algorithm", "итерация", ("итерация", "повторение шага", "цикл")),
    ("algorithm.dynamic_programming", "algorithm", "динамическое программирование", ("динамическое программирование", "динамика", "табличное вычисление")),
    ("algorithm.graph", "algorithm", "граф", ("граф", "вершины и рёбра", "сеть вершин")),
    ("algorithm.edge", "algorithm", "ребро", ("ребро", "дуга", "соединение вершин")),
    ("algorithm.path", "algorithm", "путь", ("путь", "маршрут", "цепочка рёбер")),
    ("algorithm.shortest", "algorithm", "кратчайший путь", ("кратчайший путь", "минимальный маршрут", "наименьшая длина пути")),
    ("algorithm.dependency", "algorithm", "зависимость", ("зависимость", "предшествующий процесс", "ожидает завершения")),
    ("algorithm.parallel", "algorithm", "параллельное выполнение", ("параллельно", "одновременно", "параллельное выполнение")),
    ("algorithm.process", "algorithm", "процесс", ("процесс", "задача процесса", "операция")),
    ("algorithm.duration", "algorithm", "длительность", ("длительность", "время выполнения", "продолжительность")),
    ("algorithm.milliseconds", "algorithm", "миллисекунда", ("миллисекунда", "миллисекунд", "мс")),
    ("algorithm.robot", "algorithm", "робот", ("робот", "исполнитель робот", "перемещение робота")),
    ("algorithm.wall", "algorithm", "стена", ("стена", "стены", "внутренняя перегородка")),
    ("algorithm.turtle", "algorithm", "черепаха", ("черепаха", "исполнитель черепаха", "рисование фигуры")),
    ("algorithm.executor", "algorithm", "исполнитель", ("исполнитель", "программа исполнителя", "система команд")),
    ("algorithm.command", "algorithm", "команда", ("команда", "команды исполнителя", "оператор")),
    ("unit.bit", "unit", "бит", ("бит", "бита", "битов")),
    ("unit.byte", "unit", "байт", ("байт", "байта", "байтов")),
    ("unit.kilobyte", "unit", "килобайт", ("килобайт", "кбайт", "кб")),
    ("unit.mebibyte", "unit", "мегабайт", ("мегабайт", "мбайт", "мб")),
    ("unit.gigabyte", "unit", "гигабайт", ("гигабайт", "гбайт", "гб")),
    ("unit.millisecond", "unit", "миллисекунда", ("миллисекунда", "миллисекунд", "мс")),
    ("unit.second", "unit", "секунда", ("секунда", "секунд", "сек")),
    ("unit.minute", "unit", "минута", ("минута", "минут", "мин")),
    ("unit.hour", "unit", "час", ("час", "часа", "часов")),
    ("unit.hertz", "unit", "герц", ("герц", "гц", "частота в герцах")),
    ("unit.kilohertz", "unit", "килогерц", ("килогерц", "кгц", "частота в килогерцах")),
    ("unit.pixel", "unit", "пиксель", ("пиксель", "пикселя", "пикселей")),
    ("unit.color_depth", "unit", "глубина цвета", ("глубина цвета", "бит на пиксель", "цветность")),
    ("unit.sample_rate", "unit", "частота дискретизации", ("частота дискретизации", "частота оцифровки", "частота записи")),
    ("unit.channel", "unit", "канал", ("канал", "каналов", "стереоканал")),
    ("unit.mass", "unit", "масса", ("масса", "масса частицы", "кг")),
    ("unit.velocity", "unit", "скорость", ("скорость", "скорость движения", "вектор скорости")),
    ("unit.radius", "unit", "радиус", ("радиус", "порог расстояния", "допустимое расстояние")),
    ("unit.energy", "unit", "энергия", ("энергия", "кинетическая энергия", "джоуль")),
)


SYNONYM_GROUPS: tuple[SynonymGroup, ...] = tuple(
    SynonymGroup(key, domain, canonical, variants)
    for key, domain, canonical, variants in _RAW_GROUPS
)
LEXICON_GROUPS: dict[str, tuple[str, ...]] = {
    group.key: group.variants for group in SYNONYM_GROUPS
}


_MORPHOLOGICAL_ENDINGS = tuple(sorted((
    "иями", "ями", "ами", "иями", "ого", "ему", "ыми", "ими",
    "ая", "яя", "ое", "ее", "ые", "ие", "ый", "ий", "ой",
    "ую", "юю", "ами", "ями", "ах", "ях", "ов", "ев", "ей",
    "ам", "ям", "ом", "ем", "ы", "и", "а", "я", "у", "ю", "е",
), key=len, reverse=True))


def lemma_token(token: str) -> str:
    """Выполняет лёгкое отсечение русских окончаний без внешнего морфологического пакета."""
    value = token.lower().replace("ё", "е")
    for ending in _MORPHOLOGICAL_ENDINGS:
        if value.endswith(ending) and len(value) - len(ending) >= 4:
            return value[:-len(ending)]
    return value


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[a-zа-яё]+", normalize_task_text(text)))


def find_groups(text: str, *, domain: str | None = None) -> tuple[SynonymGroup, ...]:
    """Возвращает совпавшие группы; длинные фразы требуют совпадения всей фразы."""
    normalized = normalize_task_text(text)
    tokens = set(_tokens(normalized))
    lemmas = {lemma_token(token) for token in tokens}
    matches = []
    for group in SYNONYM_GROUPS:
        if domain is not None and group.domain != domain:
            continue
        found = False
        for variant in group.variants:
            phrase = normalize_task_text(variant)
            if " " in phrase or any(mark in phrase for mark in ("-", "=")):
                found = phrase in normalized
            else:
                found = phrase in tokens or lemma_token(phrase) in lemmas
            if found:
                matches.append(group)
                break
    return tuple(matches)


def has_group(text: str, key: str) -> bool:
    """Проверяет одно семантическое понятие по его поверхностным формам."""
    variants = LEXICON_GROUPS.get(key)
    if variants is None:
        return False
    normalized = normalize_task_text(text)
    tokens = set(_tokens(normalized))
    lemmas = {lemma_token(token) for token in tokens}
    for variant in variants:
        phrase = normalize_task_text(variant)
        if " " in phrase or any(mark in phrase for mark in ("-", "=")):
            if phrase in normalized:
                return True
        elif phrase in tokens or lemma_token(phrase) in lemmas:
            return True
    return False


def groups_by_domain() -> dict[str, tuple[SynonymGroup, ...]]:
    """Группирует лексикон по предметным доменам для диагностики и тестов."""
    result: dict[str, list[SynonymGroup]] = {}
    for group in SYNONYM_GROUPS:
        result.setdefault(group.domain, []).append(group)
    return {domain: tuple(groups) for domain, groups in result.items()}
