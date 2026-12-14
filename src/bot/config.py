"""Read dry-run rules and instrument metadata from YAML."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

if __package__:
    from .strategy import PriceRule
else:  # Support running src/bot/main.py directly.
    from strategy import PriceRule


@dataclass(frozen=True)
class SymbolConfig:
    rule: PriceRule
    market: str
    quote_currency: str
    max_position_cny: Optional[float]


def _read_yaml(path):
    try:
        import yaml
    except ModuleNotFoundError as exc:
        raise ValueError("YAML support requires PyYAML: run python -m pip install -r requirements.txt") from exc

    try:
        source = Path(path).read_text(encoding="utf-8")
        # Inspect keys before safe_load turns them into a dict and loses duplicates.
        pending = [yaml.compose(source, Loader=yaml.SafeLoader)]
        seen = set()
        while pending:
            node = pending.pop()
            if not isinstance(node, yaml.MappingNode) or node in seen:
                continue
            seen.add(node)
            keys = set()
            for key, value in node.value:
                if not isinstance(key, yaml.ScalarNode) or key.tag != "tag:yaml.org,2002:str":
                    raise ValueError("keys must be strings; quote numeric stock symbols")
                if key.value in keys:
                    raise ValueError(f"duplicate key {key.value!r} on line {key.start_mark.line + 1}")
                keys.add(key.value)
                pending.append(value)
        return yaml.safe_load(source)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _check_fields(mapping, allowed, context):
    if not isinstance(mapping, dict):
        raise ValueError(f"{context} must be a mapping")
    for key in mapping:
        if key not in allowed:
            raise ValueError(f"{context}: unknown field {key!r}")


def _number(fields, name):
    if name not in fields:
        return None
    value = fields[name]
    # YAML booleans are not prices, even though bool subclasses int in Python.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    try:
        return float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} is too large") from exc


def load_config(path) -> dict[str, SymbolConfig]:
    """Validate the entire file and return instrument settings indexed by symbol."""
    data = _read_yaml(path)
    _check_fields(data, {"mode", "base_currency", "symbols"}, "config")
    if data.get("mode") != "dry_run":
        raise ValueError("mode must be dry_run")
    if data.get("base_currency") != "CNY":
        raise ValueError("base_currency must be CNY")
    symbols = data.get("symbols")
    if not isinstance(symbols, dict) or not symbols:
        raise ValueError("symbols must be a non-empty mapping")

    instruments = {}
    thresholds = ("stop_loss", "buy_below", "sell_above")
    for label, fields in symbols.items():
        symbol = label.strip().upper()
        try:
            if symbol in instruments:
                raise ValueError("duplicate symbol after normalization")
            _check_fields(fields, {*thresholds, "market", "quote_currency", "max_position_cny"}, "rule")
            if fields.get("market") != "CN_A":
                raise ValueError("market must be CN_A (Chinese A-shares)")
            if fields.get("quote_currency") != "CNY":
                raise ValueError("quote_currency must be CNY")

            rule = PriceRule(symbol, **{name: _number(fields, name) for name in thresholds})
            limit = _number(fields, "max_position_cny")
            if limit is not None and (not math.isfinite(limit) or limit <= 0):
                raise ValueError("max_position_cny must be finite and positive")
            instruments[symbol] = SymbolConfig(rule, fields["market"], fields["quote_currency"], limit)
        except ValueError as exc:
            raise ValueError(f"symbols[{label!r}]: {exc}") from exc
    return instruments
