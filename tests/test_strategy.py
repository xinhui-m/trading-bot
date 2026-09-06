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

    def test_does_not_sell_without_position(self):
        rule = PriceRule(symbol="AAPL", sell_above=210.0, stop_loss=170.0)

        signal = evaluate_price(rule, current_price=215.0, shares_owned=0)

        self.assertEqual(signal.action, SignalAction.HOLD)

    def test_does_not_buy_when_position_already_exists(self):
        rule = PriceRule(symbol="AAPL", buy_below=180.0)

        signal = evaluate_price(rule, current_price=175.0, shares_owned=5)

        self.assertEqual(signal.action, SignalAction.HOLD)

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


if __name__ == "__main__":
    unittest.main()
