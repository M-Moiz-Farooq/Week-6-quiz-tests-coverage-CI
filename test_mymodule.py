# test_mymodule.py
import math
import pytest
from mymodule import safe_divide, price_after_discounts, convert_currency


# ---------- safe_divide tests (parameterized + edge) ----------
@pytest.mark.parametrize(
    "a,b,expected",
    [
        (6, 2, 3.0),
        (5, 0, float("inf")),
        (-10, -2, 5.0),
        (0, 5, 0.0),
        (7.5, 2.5, 3.0),
    ],
)
def test_safe_divide_happy_and_edge(a, b, expected):
    out = safe_divide(a, b)
    if expected == float("inf"):
        assert math.isinf(out)
    else:
        assert out == expected


@pytest.mark.parametrize("a,b", [("6", 2), (6, "2"), ("x", "y")])
def test_safe_divide_type_errors(a, b):
    with pytest.raises(TypeError):
        safe_divide(a, b)


# ---------- price_after_discounts tests ----------
@pytest.mark.parametrize(
    "subtotal,coupon,loyalty,region,expected",
    [
        # No coupon, local shipping below threshold
        (20, None, None, "local", 25.00),
        # Local shipping free after discounts lifting total >= 50
        (50, None, None, "local", 50.00),
        # Fixed coupon with cap
        (100, {"type": "fixed", "value": 30, "cap": 20}, None, "local", 80.00),
        # Percent coupon with min spend not met -> no discount
        (40, {"type": "percent", "value": 10, "min_spend": 50}, None, "local", 45.00),
        # Percent coupon + loyalty silver + rural shipping
        (100, {"type": "percent", "value": 10}, "silver", "rural", 100 * 0.9 * 0.98 + 10),
        # Gold loyalty, intl shipping, no coupon
        (60, None, "gold", "intl", round(60 * 0.95 + 20, 2)),
        # Coupon drives negative -> floor to 0, then local shipping adds $5
        (10, {"type": "fixed", "value": 50}, None, "local", 5.00),
    ],
)
def test_price_after_discounts_branches(subtotal, coupon, loyalty, region, expected):
    assert price_after_discounts(
        subtotal, coupon=coupon, loyalty_level=loyalty, shipping_region=region
    ) == round(expected, 2)


def test_price_after_discounts_validation():
    with pytest.raises(TypeError):
        price_after_discounts("100")  # non-numeric subtotal
    with pytest.raises(ValueError):
        price_after_discounts(-1)  # negative subtotal
    with pytest.raises(ValueError):
        price_after_discounts(10, coupon={"type": "bogus", "value": 5})
    with pytest.raises(ValueError):
        price_after_discounts(10, loyalty_level="diamond")
    with pytest.raises(ValueError):
        price_after_discounts(10, shipping_region="space")


# ---------- convert_currency tests (mocking/stubbing) ----------
class DummyAPI:
    def __init__(self, rate):
        self._rate = rate

    def get_rate(self, base, quote):
        # In real life this would hit a network API.
        return self._rate


def test_convert_currency_happy_path():
    api = DummyAPI(rate=1.2345)
    assert convert_currency(10, "usd", "eur", api) == round(10 * 1.2345, 4)


def test_convert_currency_input_validation():
    api = DummyAPI(rate=1.0)
    with pytest.raises(ValueError):
        convert_currency(-1, "USD", "EUR", api)
    with pytest.raises(ValueError):
        convert_currency(1, "", "EUR", api)
    with pytest.raises(ValueError):
        convert_currency(1, "USD", "", api)


def test_convert_currency_bad_rate():
    api = DummyAPI(rate=0)
    with pytest.raises(RuntimeError):
        convert_currency(10, "USD", "EUR", api)


def test_convert_currency_monkeypatch(monkeypatch):
    # Replace a class method: replacement must accept (self, base, quote)
    class API:
        def get_rate(self, base, quote):
            raise AssertionError("should be monkeypatched")

    api = API()

    def fake_rate(self, base, quote):
        assert base == "USD" and quote == "JPY"
        return 157.33

    monkeypatch.setattr(API, "get_rate", fake_rate)
    assert convert_currency(5, "usd", "jpy", api) == round(5 * 157.33, 4)
