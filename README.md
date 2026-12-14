# Personal Trading Assistant

V0.5 is a dry-run price-rule evaluator for a personal project targeting Chinese
A-shares and Hong Kong stocks, with CNY as the base currency. Each CLI run takes
one symbol, one manually supplied price and a share count (default: zero). It
prints one BUY, SELL or HOLD signal with a reason, then exits. It does not fetch
prices, monitor continuously, simulate fills, track holdings or place orders.

## Run with a configuration file

From the repository root, install the YAML dependency in a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

[config.yaml](config.yaml) includes this hypothetical A-share rule:

```yaml
mode: dry_run
base_currency: CNY
symbols:
  "600519":
    market: CN_A
    quote_currency: CNY
    buy_below: 180.0
    sell_above: 210.0
    stop_loss: 170.0
    max_position_cny: 7000.0
```

```bash
python -m src.bot.main --config config.yaml --symbol 600519 --price 175 --shares-owned 0
```

Output: `600519 price=175.00 shares_owned=0 signal=BUY reason=price reached buy threshold`.
The example prices are not market quotes. Change the price or share count on the
next run without retyping the thresholds.

- Quote numeric stock codes in YAML (e.g. `"000001"`). They are identifiers,
  not numbers: the leading zeros are part of the code.
- Each entry requires `market: CN_A`, `quote_currency: CNY` and at least one
  numeric threshold. Write numbers without quotes. The entire file is checked;
  a duplicate key, misspelled field or invalid rule stops the run.
- Optional `max_position_cny` must be a finite, positive number. It is metadata
  only: it does **not** size orders or block signals. Position limits are not
  enforced until risk management is implemented.
- Only `dry_run` and CNY-priced A-share configurations are supported. The
  market and currency fields reserve space for future Hong Kong support; there
  is no exchange lookup or currency conversion.

## Run without YAML

From the repository root, run this hypothetical A-share example. All prices are
in CNY per share; the numbers are examples, not market quotes.

```bash
python3 -m src.bot.main --symbol 600000.SH --price 9 --stop-loss 9 --buy-below 10 --sell-above 12
```

Expected output:

```text
600000.SH price=9.00 shares_owned=0 signal=HOLD reason=at or below stop-loss: no position to sell and buying is blocked
```

With those same thresholds, change `--price` and add `--shares-owned 100` to
compare a held position with an empty one:

| Price (CNY) | No shares | 100 shares |
| --- | --- | --- |
| 9.00 | HOLD: buying blocked at stop-loss | SELL: stop-loss reached |
| 9.01 | BUY | HOLD: already holding |
| 10.00 | BUY: buy threshold is inclusive | HOLD: already holding |
| 11.00 | HOLD: above buy threshold | HOLD: neither exit reached |
| 12.00 | HOLD: nothing to sell | SELL: sell threshold is inclusive |

## Rule validation

- Supply thresholds either in YAML or on the command line, never both.
  Without `--config`, supply at least one of `--stop-loss`, `--buy-below`, or `--sell-above`.
  Supplied thresholds must follow `stop_loss < buy_below < sell_above`; skip
  missing values when comparing. For example, a stop-loss and a sell threshold
  alone are valid only when the stop-loss is lower.
- Prices and thresholds must be finite and positive. Shares owned must be
  finite and non-negative. Invalid inputs produce an error, not a HOLD signal.
- Enter the current price and thresholds in CNY per share. The bot does not
  check whether a symbol or a manually supplied price is correct.

## Run tests

After installing the dependency above:

```bash
python3 -m unittest discover -s tests -v
```
