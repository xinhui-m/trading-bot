import tempfile
import unittest
from pathlib import Path

from src.bot.config import load_config
from src.bot.strategy import PriceRule


HEADER = "mode: dry_run\nbase_currency: CNY\nsymbols:\n"
RULE = ('  "000001":\n    market: CN_A\n    quote_currency: CNY\n'
        '    buy_below: 10\n    max_position_cny: 7000\n')


class ConfigTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "rules.yaml"

    def load(self, source):
        self.path.write_text(source, encoding="utf-8")
        return load_config(self.path)

    def test_loads_rules_and_metadata_without_losing_leading_zeros(self):
        # Identifiers are labels, not a lookup of an instrument's actual market.
        second = RULE.replace("000001", "00700").replace("    max_position_cny: 7000\n", "")
        result = self.load(HEADER + RULE + second)
        self.assertEqual(set(result), {"000001", "00700"})
        self.assertEqual(result["00700"].rule, PriceRule("00700", buy_below=10))
        self.assertIsNone(result["00700"].max_position_cny)
        instrument = result["000001"]
        self.assertEqual((instrument.market, instrument.quote_currency), ("CN_A", "CNY"))
        self.assertEqual(instrument.max_position_cny, 7000)

    def test_missing_file(self):
        with self.assertRaisesRegex(ValueError, "rules.yaml"):
            load_config(self.path)

    def test_invalid_yaml_or_shape(self):
        for source in ("mode: [", "!!python/object:example {}", "", "[]",
                       HEADER + "  []", HEADER + "  {}", HEADER + '  "000001": 10'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.load(source)

    def test_rejects_duplicate_keys_at_each_level(self):
        for source in ("mode: live\n" + HEADER + RULE, HEADER + RULE + RULE,
                       HEADER + RULE + "    buy_below: 20\n"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "duplicate key"):
                self.load(source)

    def test_invalid_fields_values_and_thresholds(self):
        for before, after, message in [
            ("dry_run", "live", "mode"),
            ("base_currency: CNY", "base_currency: HKD", "base_currency"),
            ("CN_A", "HK", "market"),
            ("quote_currency: CNY", "quote_currency: HKD", "quote_currency"),
            ('"000001"', "000001", "quote numeric"),
            ("buy_below: 10", "buy_bellow: 10", "unknown field"),
            ("buy_below: 10", "", "at least one"),
            ("buy_below: 10", "buy_below: 10\n    stop_loss: 10", "less than"),
        ]:
            with self.subTest(after=after), self.assertRaisesRegex(ValueError, message):
                self.load((HEADER + RULE).replace(before, after))

    def test_invalid_numbers_are_not_coerced_or_ignored(self):
        for field in ("buy_below", "sell_above", "stop_loss", "max_position_cny"):
            for value in ('"10"', "true", "null", "[]", ".nan", ".inf", "0", "-1"):
                source = RULE.replace("    max_position_cny: 7000\n", "")
                if field == "buy_below":
                    source = source.replace("    buy_below: 10\n", "")
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    self.load(HEADER + source + f"    {field}: {value}\n")
