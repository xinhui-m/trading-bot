# Personal Trading Assistant

V0.1 is a dry-run price-rule evaluator for a personal project targeting Chinese
A-shares and Hong Kong stocks, with CNY as the base currency. Each CLI run takes
one symbol, one manually supplied price and a share count (default: zero). It
prints one BUY, SELL or HOLD signal with a reason, then exits. It does not fetch
prices, monitor continuously, simulate fills, track holdings or place orders.

## Try it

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

- Supply at least one of `--stop-loss`, `--buy-below`, or `--sell-above`.
  Supplied thresholds must follow `stop_loss < buy_below < sell_above`; skip
  missing values when comparing. For example, a stop-loss and a sell threshold
  alone are valid only when the stop-loss is lower.
- Prices and thresholds must be finite and positive. Shares owned must be
  finite and non-negative. Invalid inputs produce an error, not a HOLD signal.
- Symbols are labels. There is no exchange or currency lookup, HKD conversion,
  YAML loading or broker connection. Use the same currency for price and thresholds.

## Run tests

Only the Python standard library is required.

```bash
python3 -m unittest discover -s tests -v
```
