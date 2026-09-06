Project:
Personal Trading Assistant

Goal:
Automatically monitor stocks and execute user-defined strategies.

Currency: 
RMB ¥

Features:
- Price monitoring
- Rule-based signals
- Paper trading (current stage)
- Portfolio tracking

Current MVP:
Dry-run strategy engine. The bot evaluates one symbol against user-defined price
thresholds and prints BUY, SELL, or HOLD. It does not connect to a broker, place
orders, fetch live prices, or store trades yet.

Run examples:

```bash
python -m src.bot.main --symbol AAPL --price 175 --buy-below 180
```

Expected result: BUY, because the current price is at or below the buy threshold
and shares owned defaults to 0.

```bash
python -m src.bot.main --symbol AAPL --price 215 --sell-above 210 --shares-owned 5
```

Expected result: SELL, because there is an existing position and the current
price is at or above the sell threshold.

```bash
python -m src.bot.main --symbol AAPL --price 195 --buy-below 180 --sell-above 210
```

Expected result: HOLD, because the current price did not reach a threshold.

Run tests:

```bash
python -m unittest discover -s tests
```
