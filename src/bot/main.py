"""Command-line entry point for the dry-run trading bot."""

from __future__ import annotations

import argparse

if __package__:
    from .config import load_config
    from .strategy import PriceRule, evaluate_price
else:
    # Allows running this file directly during early local experiments.
    from config import load_config
    from strategy import PriceRule, evaluate_price


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser.

    CLI means command-line interface: values passed from the terminal.
    """
    parser = argparse.ArgumentParser(description="Evaluate one dry-run trade signal.")
    parser.add_argument("--config", help="Read price thresholds from this YAML file")
    parser.add_argument("--symbol", required=True, help="Ticker symbol, e.g. 600519")
    parser.add_argument("--price", required=True, type=float, help="Current stock price")
    parser.add_argument("--buy-below", type=float, help="Buy when price is at/below this")
    parser.add_argument("--sell-above", type=float, help="Sell when price is at/above this")
    parser.add_argument("--stop-loss", type=float, help="Sell to limit loss at/below this")
    parser.add_argument(
        "--shares-owned",
        type=float,
        default=0.0,
        help="Current shares owned; use 0 if we do not hold the stock",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.config is not None:
            if any(value is not None for value in (args.buy_below, args.sell_above, args.stop_loss)):
                raise ValueError("--config cannot be combined with --buy-below, --sell-above or --stop-loss")
            instruments = load_config(args.config)
            symbol = args.symbol.strip().upper()
            if symbol not in instruments:
                raise ValueError(f"unknown symbol {args.symbol!r} in {args.config}")
            rule = instruments[symbol].rule
        else:
            rule = PriceRule(args.symbol, args.buy_below, args.sell_above, args.stop_loss)
        signal = evaluate_price(rule, args.price, shares_owned=args.shares_owned)
    except ValueError as exc:
        parser.error(str(exc))

    print(
        f"{signal.symbol} price={signal.price:.2f} "
        f"shares_owned={args.shares_owned:g} "
        f"signal={signal.action.value} reason={signal.reason}"
    )


if __name__ == "__main__":
    main()
