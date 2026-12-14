import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "src.bot.main", *arguments],
        cwd=ROOT, capture_output=True, text=True,
    )


class CliTests(unittest.TestCase):
    def test_config_and_cli_thresholds_give_identical_signals(self):
        for price, shares, action in [("175", "0", "BUY"), ("170", "0", "HOLD"),
                                      ("170", "100", "SELL")]:
            with self.subTest(price=price, shares=shares):
                inputs = ["--symbol", "600519", "--price", price, "--shares-owned", shares]
                configured = run_cli(*inputs, "--config", "config.yaml")
                manual = run_cli(*inputs, "--stop-loss", "170", "--buy-below", "180", "--sell-above", "210")
                self.assertEqual(configured.returncode, 0, configured.stderr)
                self.assertEqual(manual.returncode, 0, manual.stderr)
                self.assertIn(f"signal={action}", configured.stdout)
                self.assertEqual(configured.stdout, manual.stdout)

    def test_selects_symbol_with_leading_zeros(self):
        result = run_cli("--config", "config.yaml", "--symbol", "000001", "--price", "12",
                         "--shares-owned", "100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("000001 "))
        self.assertIn("signal=SELL", result.stdout)

    def test_cli_errors_instead_of_signals(self):
        for args, message in [
            (["--config", "config.yaml", flag, "10"], "cannot be combined")
            for flag in ("--buy-below", "--sell-above", "--stop-loss")
        ] + [
            (["--config", "config.yaml"], "unknown symbol"),
            (["--config", "nonexistent.yaml"], "nonexistent.yaml"),
            ([], "at least one price threshold"),
        ]:
            with self.subTest(args=args):
                result = run_cli("--symbol", "UNKNOWN", "--price", "10", *args)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(result.stdout, "")
