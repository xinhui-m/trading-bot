import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from bot.strategy import PriceRule, SignalAction, evaluate_price


class EvaluatePriceTests(unittest.TestCase):
    def test_buy_when_price_reaches_buy_threshold_and_no_position(self):
        rule = PriceRule(symbol="AAPL", buy_below=180.0)

        signal = evaluate_price(rule, current_price=175.0, shares_owned=0)

        self.assertEqual(signal.action, SignalAction.BUY)

    def test_buy_when_price_equals_buy_threshold_and_no_position(self):
        rule = PriceRule(symbol="AAPL", buy_below=180.0)

        signal = evaluate_price(rule, current_price=180.0, shares_owned=0)

        self.assertEqual(signal.action, SignalAction.BUY)

    def test_sell_when_price_reaches_sell_threshold_and_has_position(self):
        rule = PriceRule(symbol="AAPL", sell_above=210.0)

        signal = evaluate_price(rule, current_price=215.0, shares_owned=5)

        self.assertEqual(signal.action, SignalAction.SELL)

    def test_sell_when_price_reaches_stop_loss_and_has_position(self):
        rule = PriceRule(symbol="AAPL", sell_above=210.0, stop_loss=170.0)

        signal = evaluate_price(rule, current_price=165.0, shares_owned=5)

        self.assertEqual(signal.action, SignalAction.SELL)
        self.assertIn("stop-loss", signal.reason)

    def test_hold_when_no_rule_matches(self):
        rule = PriceRule(symbol="AAPL", buy_below=180.0, sell_above=210.0)

        signal = evaluate_price(rule, current_price=195.0, shares_owned=0)

        self.assertEqual(signal.action, SignalAction.HOLD)
        self.assertIn("above the buy threshold", signal.reason)

    def test_does_not_sell_without_position(self):
        rule = PriceRule(symbol="AAPL", sell_above=210.0, stop_loss=170.0)

        signal = evaluate_price(rule, current_price=215.0, shares_owned=0)

        self.assertEqual(signal.action, SignalAction.HOLD)
        self.assertIn("no position to sell", signal.reason)

    def test_does_not_buy_when_position_already_exists(self):
        rule = PriceRule(symbol="AAPL", buy_below=180.0)

        signal = evaluate_price(rule, current_price=175.0, shares_owned=5)

        self.assertEqual(signal.action, SignalAction.HOLD)
        self.assertIn("already held", signal.reason)

    def test_boundaries_with_and_without_a_position(self):
        rule = PriceRule("600000.SH", stop_loss=9, buy_below=10, sell_above=12)
        for price, flat, holding in [
            (8.99, "HOLD", "SELL"),
            (9, "HOLD", "SELL"),
            (9.01, "BUY", "HOLD"),
            (10, "BUY", "HOLD"),
            (10.01, "HOLD", "HOLD"),
            (11.99, "HOLD", "HOLD"),
            (12, "HOLD", "SELL"),
            (12.01, "HOLD", "SELL"),
        ]:
            for shares, expected in [(0, flat), (100, holding)]:
                with self.subTest(price=price, shares=shares):
                    signal = evaluate_price(rule, price, shares)
                    self.assertEqual(signal.action.value, expected)
                    if price <= 9:
                        self.assertIn("stop-loss", signal.reason)
                        if not shares:
                            self.assertIn("buying is blocked", signal.reason)

    def test_hold_explains_missing_or_unreached_actionable_threshold(self):
        for thresholds, shares, reason in [
            ({"stop_loss": 9}, 0, "no buy threshold configured"),
            ({"buy_below": 9}, 100, "no sell or stop-loss threshold configured"),
            ({"sell_above": 12}, 100, "not reached a configured exit threshold"),
        ]:
            with self.subTest(thresholds=thresholds, shares=shares):
                signal = evaluate_price(PriceRule("600000.SH", **thresholds), 10, shares)
                self.assertEqual(signal.action, SignalAction.HOLD)
                self.assertIn(reason, signal.reason)

    def test_rejects_nonfinite_evaluation_inputs(self):
        rule = PriceRule("600000.SH", buy_below=10)
        for field in ("current_price", "shares_owned"):
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(field=field, value=value):
                    inputs = {"current_price": 10, "shares_owned": 0, field: value}
                    with self.assertRaisesRegex(ValueError, field):
                        evaluate_price(rule, **inputs)

    def test_normalizes_symbol_in_signal(self):
        rule = PriceRule(symbol=" aapl ", buy_below=180.0)

        signal = evaluate_price(rule, current_price=175.0)

        self.assertEqual(signal.symbol, "AAPL")

    def test_rejects_blank_symbol(self):
        with self.assertRaises(ValueError):
            PriceRule(symbol=" ")

    def test_rejects_non_positive_threshold(self):
        with self.assertRaises(ValueError):
            PriceRule(symbol="AAPL", buy_below=0)

    def test_rejects_non_positive_current_price(self):
        rule = PriceRule(symbol="AAPL", buy_below=180.0)

        with self.assertRaises(ValueError):
            evaluate_price(rule, current_price=0)

    def test_rejects_negative_shares_owned(self):
        rule = PriceRule(symbol="AAPL", sell_above=210.0)

        with self.assertRaises(ValueError):
            evaluate_price(rule, current_price=200.0, shares_owned=-1)


class PriceRuleTests(unittest.TestCase):
    def test_requires_a_threshold(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            PriceRule("600000.SH")

    def test_each_threshold_must_be_finite_and_positive(self):
        for field in ("stop_loss", "buy_below", "sell_above"):
            for value in (float("nan"), float("inf"), float("-inf"), 0, -1):
                with self.subTest(field=field, value=value):
                    with self.assertRaisesRegex(ValueError, field):
                        PriceRule("600000.SH", **{field: value})

    def test_threshold_order_for_partial_rules(self):
        for lower, upper in [
            ("stop_loss", "buy_below"),
            ("buy_below", "sell_above"),
            ("stop_loss", "sell_above"),
        ]:
            for high in (9, 10, 11):
                with self.subTest(lower=lower, upper=upper, high=high):
                    thresholds = {lower: 10, upper: high}
                    if high > 10:
                        PriceRule("600000.SH", **thresholds)
                    else:
                        with self.assertRaisesRegex(ValueError, f"{lower}.*{upper}"):
                            PriceRule("600000.SH", **thresholds)


if __name__ == "__main__":
    unittest.main()
