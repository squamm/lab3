"""Версия расчёта с учебным дефектом на границе скидки."""


def total(amount: int) -> int:
    if type(amount) is not int or amount < 0:
        raise ValueError("amount must be a non-negative integer")
    if amount > 1000:
        return amount - amount // 10
    return amount


if __name__ == "__main__":
    print(total(1000))
