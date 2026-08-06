"""Rule-based strategy logic for the dry-run bot."""

from __future__ import annotations

from dataclasses import dataclass #automatically generate init, repr, eq, etc. methods for classes
from enum import Enum  #Enum is a set of symbolic names (members) bound to unique, constant values
from typing import Optional


class SignalAction(str, Enum):
    """Possible actions the bot can recommend."""

    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True) #frozen means that the instances of this class are immutable after creation
class PriceRule:
    """User-defined price thresholds for one symbol."""

    symbol: str                           #symbol is the ticker symbol of the stock being evaluated
    buy_below: Optional[float] = None     # defalt value is None
    sell_above: Optional[float] = None
    stop_loss: Optional[float] = None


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
    #Validate inputs
    if current_price <= 0:
        raise ValueError("current_price must be positive")
    if shares_owned < 0:
        raise ValueError("shares_owned cannot be negative")

    symbol = rule.symbol.upper()    
    has_position = shares_owned > 0

    if has_position and rule.stop_loss is not None and current_price <= rule.stop_loss:
        return TradeSignal(
            symbol=symbol,
            action=SignalAction.SELL,
            price=current_price,
            reason="price reached stop-loss threshold",
        )

    if has_position and rule.sell_above is not None and current_price >= rule.sell_above:
        return TradeSignal(
            symbol=symbol,
            action=SignalAction.SELL,
            price=current_price,
            reason="price reached sell threshold",
        )

    if not has_position and rule.buy_below is not None and current_price <= rule.buy_below:
        return TradeSignal(
            symbol=symbol,
            action=SignalAction.BUY,
            price=current_price,
            reason="price reached buy threshold",
        )

    return TradeSignal(
        symbol=symbol,
        action=SignalAction.HOLD,
        price=current_price,
        reason="price did not reach any threshold",
    )
