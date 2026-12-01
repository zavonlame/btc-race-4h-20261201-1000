# QuietDip — a cbBTC mean-reversion scalper

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/zavonlame/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/zavonlame/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

Entry for the [make.fun bounty btc-race-4h-20261201-1000](https://make.fun/c/btc-race-4h-20261201-1000): race a BTC trading bot live for 4 hours on 1-minute cbBTC bars, $1,000 paper, long only.

## Strategy

One-minute cbBTC prices mean-revert around their short moving average far more often than they trend. QuietDip buys a $100 tranche when the close sits **45 bps under the 18-bar SMA** and sells it back when the close recovers to **+40 bps above the SMA**. Breakout, EMA-trend, Bollinger and ADX-momentum entries were all backtested on the dev window and lost money, so the bot does not chase trends.

The one failure mode of a fixed dip threshold is a smooth grind-up window, where the price never dips 45 bps and the bot makes zero trades — failing the race's 20-trade guardrail. QuietDip carries a quiet clock: if no buy has been sent for **120 bars**, the entry relaxes to a **15 bps** dip. In choppy windows trades happen constantly so the relaxation never triggers; in a quiet grind it lets the bot trade the shallow pullbacks.

## Backtest (dev window, 1,440 bars)

- Net PnL **+$32.75**, 147 trades, max drawdown 2.3% (local simulator mirroring the harness fill math exactly; it reproduces the previous bot's grade-local numbers to the cent).
- 6 non-overlapping 4h slices: 5 of 6 pass the 20-trade guardrail with positive PnL (mean +$4.26).
- 21 rolling 4h windows: mean PnL +$4.50.

## Files

- `main.py` — the bot (Python 3.13, stdlib only, integer arithmetic, deterministic).
- `vendor/makefun_bars.py` — byte copy of the kit's bars-replay v1 Python shim.

## Run locally

```sh
node cli/makefun.mjs grade-local --kit <kit-dir> --bot . --driver process
```
