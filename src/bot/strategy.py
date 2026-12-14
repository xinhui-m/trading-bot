"""Rule-based strategy logic for the dry-run bot."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class SignalAction(str, Enum):
    """Possible actions the bot can recommend."""

    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class PriceRule:
    """User-defined price thresholds for one symbol."""

    symbol: str
    buy_below: Optional[float] = None
    sell_above: Optional[float] = None
    stop_loss: Optional[float] = None

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("symbol cannot be blank")

        thresholds = {
            "stop_loss": self.stop_loss,
            "buy_below": self.buy_below,
            "sell_above": self.sell_above,
        }
        supplied = [(name, value) for name, value in thresholds.items() if value is not None]
        if not supplied:
            raise ValueError("at least one price threshold is required")
        for name, value in supplied:
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        for (lower, low), (upper, high) in zip(supplied, supplied[1:]):
            if low >= high:
                raise ValueError(f"{lower} must be less than {upper}")


@dataclass(frozen=True)
class TradeSignal:
    """The result of evaluating a rule against the latest price."""

    symbol: str
    action: SignalAction
    price: float
    reason: str


def evaluate_price(
    rule: PriceRule,
    current_price: float,
    shares_owned: float = 0.0,
) -> TradeSignal:
    """Evaluate one price rule and return BUY, SELL, or HOLD.

    Dry-run means this function only recommends an action. It does not place orders.
    """
    if not math.isfinite(current_price) or current_price <= 0:
        raise ValueError("current_price must be finite and positive")
    if not math.isfinite(shares_owned) or shares_owned < 0:
        raise ValueError("shares_owned must be finite and non-negative")

    symbol = rule.symbol.strip().upper()
    has_position = shares_owned > 0

    if rule.stop_loss is not None and current_price <= rule.stop_loss:
        return TradeSignal(
            symbol=symbol,
            action=SignalAction.SELL if has_position else SignalAction.HOLD,
            price=current_price,
            reason=("price reached stop-loss threshold" if has_position
                    else "at or below stop-loss: no position to sell and buying is blocked"),
        )

    if rule.sell_above is not None and current_price >= rule.sell_above:
        return TradeSignal(
            symbol=symbol,
            action=SignalAction.SELL if has_position else SignalAction.HOLD,
            price=current_price,
            reason=("price reached sell threshold" if has_position
                    else "sell threshold reached but no position to sell"),
        )

    if rule.buy_below is not None and current_price <= rule.buy_below:
        return TradeSignal(
            symbol=symbol,
            action=SignalAction.HOLD if has_position else SignalAction.BUY,
            price=current_price,
            reason=("buy threshold reached but a position is already held" if has_position
                    else "price reached buy threshold"),
        )

    if has_position:
        if rule.sell_above is None and rule.stop_loss is None:
            reason = "position already held; no sell or stop-loss threshold configured"
        else:
            reason = "position held; price has not reached a configured exit threshold"
    elif rule.buy_below is None:
        reason = "no position held and no buy threshold configured"
    else:
        reason = "no position held; price is above the buy threshold"

    return TradeSignal(
        symbol=symbol,
        action=SignalAction.HOLD,
        price=current_price,
        reason=reason,
    )
