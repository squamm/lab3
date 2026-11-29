"""Расчёт итоговой суммы покупки в целых рублях."""


def total(amount: int) -> int:
    if type(amount) is not int or amount < 0:
        raise ValueError("amount must be a non-negative integer")
    if amount >= 1000:
        return amount - amount // 10
    return amount
