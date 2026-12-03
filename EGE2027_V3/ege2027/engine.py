from __future__ import annotations
import re
from pathlib import Path
from .model import Solution
from .solvers_714 import (parse_task7, parse_task11, parse_task14, solve_task7_audio,
                          solve_task7_image_saving, solve_task7_transfer, solve_task11_alphabet)
from .legacy import solve_task17_pairs, solve_task18_robot
from .solvers_v3 import (parse_task2, parse_task4, parse_task8, parse_task13, parse_task15, parse_task16,
                         parse_task23, parse_game, solve_task9_file, solve_task10_odt, solve_task22_file,
                         solve_task24_file, solve_task25_mask, solve_task25_semiprimes,
                         solve_task26_file, parse_task27)


def detect_task(text: str) -> int | None:
    t=text.lower().replace("ё","е")
    # Специальные формулировки распознаются до общих ключевых слов.
    if ("поединок" in t and ("глава ii" in t or "главе ii" in t or "глава 2" in t)
            and any(marker in t for marker in ("слово и", "слова и", "букву и", "отдельного слова", "подсчитайте количество слов"))): return 10
    if ("исполнитель преобразует число" in t and "прибавь 1" in t
            and "поменяй местами" in t): return 23
    if ("ip-адрес" in t and "маск" in t) or ("сеть задана" in t and "маской" in t): return 13
    if "кинетическ" in t and "кластер" in t: return 27
    if "журнал" in t and ("сервер" in t or "резервн" in t): return 26
    if (("параллельно выполняются" in t or "выполняться параллельно" in t)
            and ("процесс" in t or "зависит от процесса" in t)): return 22
    if "два наименьших значения s" in t or ("петя не может выиграть за один ход" in t and "вторым ходом" in t): return 20
    if "первым или вторым своим ходом" in t or ("у вани нет стратегии" in t and "первым ходом" in t): return 21
    if "ваня выиграл своим первым ходом" in t: return 19
    if "теория игр" in t or ("две кучи" in t and "камн" in t):
        if "вторым ходом независимо" in t or "втором ходе независимо" in t: return 20
        if "первым или вторым" in t and "первым ходом" in t: return 21
        return 19
    if "корректным арифметическим выражением" in t and ("ведущ" in t or "непрерывной последовательности" in t): return 24
    if "маской числа" in t or ("делящ" in t and "маск" in t): return 25
    if "простых множител" in t and "16" in t: return 25
    if "f(n)" in t.lower() or ("рекуррент" in t and "значение" in t): return 16
    if "дел(x" in t or ("отрезок" in t and "наибольшего натурального числа a" in t): return 15
    if "каждой строке пять натуральных чисел" in t or "удвоенная сумма максимального" in t: return 9
    if "пятибуквенные слова" in t or ("слова" in t and "алфавитном порядке" in t and "номер" in t): return 8
    if "условию фано" in t or "кодовые слова" in t and "двоичн" in t: return 4
    if "таблиц" in t and ("функции f" in t or "истинности" in t): return 2
    if ("арифметического выражения" in t or "операнды" in t) and "систем" in t: return 14
    if any(x in t for x in ("частотой дискретизации","оцифровывается","звукозапис","растровое изображение","фотограф")): return 7
    if any(x in t for x in ("серийный номер","идентификатор","мощность алфавита","символов в алфавите")) and any(x in t for x in ("байт","памят","символ")): return 11
    if "робот" in t and ("клет" in t or "стен" in t): return 18
    if "последовательност" in t and ("пара" in t or "файл" in t): return 17
    return None


def solve_text(text: str, task: int | None = None, data_file: str | None = None, sheet: str | None = None) -> Solution:
    if not text.strip():
        return Solution(task,"unknown","unknown","needs_input",missing=["Текст условия"],confidence=0)
    detected=detect_task(text)
    chosen=task if task is not None else detected
    if task is not None and detected is not None and task != detected:
        return Solution(task,"input_validation","task_number_mismatch","needs_input",
            warnings=[f"Вручную указан номер {task}, но текст больше похож на задание {detected}. Проверьте номер; принудительный запуск не выполнялся."],
            missing=["Подтвердите правильный номер задания"],confidence=95)
    if chosen==2:return parse_task2(text)
    if chosen==4:return parse_task4(text)
    if chosen==7:return parse_task7(text)
    if chosen==8:return parse_task8(text)
    if chosen==9:
        return solve_task9_file(data_file, sheet) if data_file else Solution(9,"spreadsheet_rows","count_matching_rows","needs_input",missing=["Путь к файлу электронной таблицы (ODS/XLSX/CSV/TSV/TXT)"],confidence=70)
    if chosen==10:
        if not data_file:
            return Solution(10,"document_text","count_word_in_chapter","needs_input",missing=["Путь к файлу ODT с текстом произведения"],confidence=70)
        if Path(data_file).suffix.lower() != ".odt":
            return Solution(10,"document_text","count_word_in_chapter","needs_input",warnings=["Для стандартного варианта №10 требуется файл ODT; другой формат не будет прочитан как ODT."],missing=["Файл .odt"],confidence=55)
        try:
            return solve_task10_odt(data_file)
        except Exception as exc:
            return Solution(10,"document_text","count_word_in_chapter","needs_input",warnings=[str(exc)],confidence=40)
    if chosen==11:return parse_task11(text)
    if chosen==13:return parse_task13(text)
    if chosen==14:return parse_task14(text)
    if chosen==15:return parse_task15(text)
    if chosen==16:return parse_task16(text)
    if chosen in (19,20,21):return parse_game(text, chosen)
    if chosen==22:
        target = re.search(r"на\s+(\d+)\s*-?й\s+(?:мс|миллисекунд\w*)", text, re.I)
        if not target:
            target = re.search(r"(?:момент|время)\s*(?:t\s*=\s*)?(\d+)\s*мс", text, re.I)
        if not data_file:
            return Solution(22,"parallel_processes","count_active_at_time","needs_input",missing=["Путь к файлу с ID, длительностью и зависимостями процессов"],confidence=65)
        if not target:
            return Solution(22,"parallel_processes","count_active_at_time","needs_input",missing=["Момент времени в миллисекундах из условия"],confidence=55)
        return solve_task22_file(data_file, int(target.group(1)), sheet)
    if chosen==23:return parse_task23(text)
    if chosen==24:
        return solve_task24_file(data_file) if data_file else Solution(24,"string_analysis","longest_valid_arithmetic_fragment","needs_input",missing=["Путь к текстовому файлу со строкой"],confidence=70)
    if chosen==25:
        t=text.lower().replace("ё","е")
        if "маск" in t:
            pm = re.search(r"маск(?:а|е|у|ой)?\s+(\d[0-9?*]+)", text, re.I)
            dm = re.search(r"делящ\w*\s+на\s+(\d+)", text, re.I)
            lm = re.search(r"не\s+превышающ\w*\s+([\d\s^*⁰¹²³⁴⁵⁶⁷⁸⁹]+)", text, re.I)
            if pm and dm and lm:
                from .core import normalize_expression_text, safe_integer_expression
                raw_limit = re.sub(r"\s", "", lm.group(1))
                limit = safe_integer_expression(normalize_expression_text(raw_limit))
                return solve_task25_mask(pm.group(1), int(dm.group(1)), limit)
            return Solution(25,"number_masks","mask_divisibility","needs_input",missing=["Маска числа, делитель и верхняя граница"],confidence=45)
        startm = re.search(r"больш(?:ие|их)\s+([\d\s]+)", text, re.I)
        return solve_task25_semiprimes(int(re.sub(r"\s", "", startm.group(1)))) if startm else Solution(25,"number_masks","semiprime_digit_pattern","needs_input",missing=["Нижняя граница перебора"],confidence=40)
    if chosen==26:
        return solve_task26_file(data_file) if data_file else Solution(26,"server_log","client_and_backup_sizes","needs_input",missing=["Путь к текстовому журналу сервера"],confidence=65)
    if chosen==27:
        return parse_task27(text, data_file, sheet)
    return Solution(chosen,"unknown","unknown","unsupported",warnings=[f"Для задания {chosen if chosen is not None else 'AUTO'} нет подтверждённого решателя этого подтипа."],
                    missing=["Нужна реализация соответствующего подтипа или уточнение входных данных"],confidence=10)


def render_solution(result: Solution) -> str:
    out=[]
    out.append("\n=== РЕЗУЛЬТАТ EGE2027 ===")
    out.append(f"Номер задания: {result.task if result.task is not None else 'не определён'}")
    out.append(f"Семейство: {result.family}; операция: {result.operation}")
    out.append(f"Статус: {result.status}")
    if result.confidence:out.append(f"Оценка полноты разбора: {result.confidence}% (эвристическая оценка, не вероятность правильного ответа)")
    if result.warnings:
        out.append("\nПредупреждения:")
        out.extend("- "+x for x in result.warnings)
    if result.missing:
        out.append("\nНе хватает данных:")
        out.extend("- "+x for x in result.missing)
    if result.answer is not None:
        out.append(f"\nОТВЕТ: {result.answer}")
    if result.parameters:
        out.append("\nИзвлечённые параметры:")
        for k,v in result.parameters.items():out.append(f"- {k}: {v}")
    if result.formulas:
        out.append("\nМатематическая модель:")
        out.extend("- "+x for x in result.formulas)
    if result.steps:
        out.append("\nХод решения:")
        out.extend(f"{i}. {x}" for i,x in enumerate(result.steps,1))
    if result.checks:
        out.append("\nПроверки:")
        out.extend("- "+x for x in result.checks)
    if result.code:
        out.append("\nPYTHON-КОД ДЛЯ КОПИРОВАНИЯ (БЕЗ НОМЕРОВ СТРОК)")
        out.append("----- НАЧАЛО КОДА: КОПИРУЙ СЛЕДУЮЩИЕ СТРОКИ -----")
        out.append(result.code.rstrip())
        out.append("----- КОНЕЦ КОДА -----")
        if result.code_explanations:
            out.append("\nПОЯСНЕНИЯ К КОДУ:")
            out.extend(result.code_explanations)
    if result.status=="solved":
        out.append("\nСтатус вычисления: ответ получен. Для произвольных новых вариантов нужна независимая проверка и сверка извлечённых параметров.")
    return "\n".join(out)


def demo_task7():
    return solve_task7_audio(32000,16,147,2,"Кбайт","ceil")


def demo_task7_image_saving():
    return solve_task7_image_saving(1600,768,30,640,240,24,50,"Кбайт","floor")


def demo_task7_transfer():
    return solve_task7_transfer(480,480,1024000,color_count=2**16,rounding="ceil")


def demo_task11():
    return solve_task11_alphabet(157,12450,955,"Кбайт","at_most","max")


def demo_task14():
    return solve_text("Операнды арифметического выражения записаны в системе счисления с основанием 22: 27x98876 + 26x51 + 711x5. x — неизвестная цифра. Найдите наименьшее x, при котором сумма кратна 21, и выведите частное.",14)


def demo_task14_zeros():
    return solve_text("Значение арифметического выражения 3*3125**8 + 2*625**7 - 4*625**6 + 3*125**5 - 2*25**4 - 2025 записали в системе счисления с основанием 25. Сколько значащих нулей содержится в этой записи?",14)


def demo_task14_search_x():
    return solve_text("Значение арифметического выражения 7**170 + 7**100 - x, где x — целое положительное число, не превышающее 2030, записали в 7-ричной системе счисления. Определите наибольшее x, при котором в записи содержится ровно 71 нуль.",14)
