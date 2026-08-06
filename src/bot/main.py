"""Command-line entry point for the dry-run trading bot."""

from __future__ import annotations

import argparse
#argparse is a module for parsing command-line arguments and options

try:
    from .strategy import PriceRule, evaluate_price
except ImportError:
    # Allows running this file directly during early local experiments.
    from strategy import PriceRule, evaluate_price


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI parser.

    CLI means command-line interface: values passed from the terminal.
    """
    parser = argparse.ArgumentParser(description="Evaluate one dry-run trade signal.")
    parser.add_argument("--symbol", required=True, help="Ticker symbol, e.g. AAPL")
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
    args = build_parser().parse_args()
    #build_parser() creates the parser objec
    #parse_args() parses the command-line arguments and returns them as an object with attributes corresponding to the defined arguments.
    rule = PriceRule(
        symbol=args.symbol.upper(),
        buy_below=args.buy_below,
        sell_above=args.sell_above,
        stop_loss=args.stop_loss,
    )
    signal = evaluate_price(rule, args.price, shares_owned=args.shares_owned)

    print(
        f"{signal.symbol} price={signal.price:.2f} "
        f"shares_owned={args.shares_owned:g} "
        f"signal={signal.action.value} reason={signal.reason}"
    )


if __name__ == "__main__":
    main()
