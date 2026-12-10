from decimal import Decimal
import pytest
from app.fees import calculate_fee


@pytest.mark.parametrize("amount, expected", [
    ("10.00", "2.00"),
    ("50.00", "2.00"),
    ("66.67", "2.00"),
    ("100.00", "3.00"),
    ("1000.00", "30.00"),
])
def test_brief_examples(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_rounds_half_up():
    # 83.50 * 0.03 = 2.505 -> should round up to 2.51
    assert calculate_fee("83.50") == Decimal("2.51")


def test_accepts_float_input():
    assert calculate_fee(66.67) == Decimal("2.00")


def test_rejects_zero_and_negative():
    with pytest.raises(ValueError):
        calculate_fee(0)
    with pytest.raises(ValueError):
        calculate_fee(-5)
