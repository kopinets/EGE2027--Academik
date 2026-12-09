"""Точная десятичная и рациональная арифметика с ограничителями ресурсов."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
import math
import re


_DECIMAL_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
MAX_EXACT_DIGITS = 1_000
MAX_INTEGER_BITS = 16_384
MAX_FRACTION_BITS = 16_384


def parse_decimal(text: str, *, max_digits: int = MAX_EXACT_DIGITS) -> Decimal:
    """Разбирает конечное десятичное число без float и ограничивает длину ввода."""
    value_text = text.strip().replace(",", ".")
    if len(value_text) > max_digits + 32 or not _DECIMAL_RE.fullmatch(value_text):
        raise ValueError("Некорректная или чрезмерно длинная десятичная запись")
    try:
        value = Decimal(value_text)
    except InvalidOperation as exc:
        raise ValueError("Некорректное десятичное число") from exc
    if not value.is_finite():
        raise ValueError("NaN и бесконечность запрещены")
    if len(value.as_tuple().digits) > max_digits:
        raise ValueError("Количество десятичных цифр превышает лимит")
    return value


def parse_fraction(text: str, *, max_digits: int = MAX_EXACT_DIGITS) -> Fraction:
    """Преобразует целое, дробное или конечное десятичное число точно."""
    token = text.strip()
    if not token or len(token) > max_digits + 32:
        raise ValueError("Пустая или чрезмерно длинная запись рационального числа")
    if "/" in token:
        parts = token.split("/")
        if len(parts) != 2 or not all(re.fullmatch(r"[+-]?\d+", part.strip()) for part in parts):
            raise ValueError("Ожидается дробь вида numerator/denominator")
        numerator, denominator = (int(part.strip()) for part in parts)
        if denominator == 0:
            raise ValueError("Знаменатель не может быть равен нулю")
        return guard_fraction(Fraction(numerator, denominator))
    return guard_fraction(Fraction(parse_decimal(token, max_digits=max_digits)))


def guard_integer(value: int, *, max_bits: int = MAX_INTEGER_BITS) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Ожидалось целое число")
    if value.bit_length() > max_bits:
        raise ValueError("Целое число превышает битовый лимит")
    return value


def guard_fraction(
    value: Fraction, *, max_bits: int = MAX_FRACTION_BITS
) -> Fraction:
    if not isinstance(value, Fraction):
        raise TypeError("Ожидалось Fraction")
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > max_bits:
        raise ValueError("Рациональное число превышает битовый лимит")
    return value


def floor_fraction(value: Fraction) -> int:
    return value.numerator // value.denominator


def ceil_fraction(value: Fraction) -> int:
    return -((-value.numerator) // value.denominator)


def decimal_from_fraction(value: Fraction, *, precision: int = 50) -> Decimal:
    """Делает Decimal с явно заданной точностью; исходное Fraction не теряется."""
    guard_fraction(value)
    if precision < 1 or precision > 10_000:
        raise ValueError("Точность Decimal должна находиться в диапазоне 1..10000")
    with localcontext() as context:
        context.prec = precision
        return Decimal(value.numerator) / Decimal(value.denominator)


def lcm_checked(left: int, right: int, *, max_bits: int = MAX_INTEGER_BITS) -> int:
    guard_integer(left, max_bits=max_bits)
    guard_integer(right, max_bits=max_bits)
    if left == 0 or right == 0:
        return 0
    return guard_integer(abs(left // math.gcd(left, right) * right), max_bits=max_bits)
