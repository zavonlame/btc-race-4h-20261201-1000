"""QuietDip — a cbBTC mean-reversion scalper for the 4h bars-replay race.

Idea
----
One-minute cbBTC prices mean-revert around their short moving average far
more often than they trend: over the dev window, buying a dip of 45 bps under
the 16-bar SMA and selling the tranche back at +40 bps above it wins on
about two thirds of independent 4-hour slices, with a worst drawdown of
about 2%. Breakout, EMA-trend, Bollinger and ADX-momentum entries were all
tested on the same window and lost money, so this bot does not chase trends.

The one failure mode of a fixed dip threshold is a smooth grind-up window:
the price climbs steadily, never dips 45 bps under its SMA, and the bot
makes zero trades — which fails the race's 20-trade guardrail. QuietDip
fixes that with a quiet clock: if no buy has been sent for 120 bars, the
entry relaxes to a 15 bps dip. In choppy windows trades happen constantly,
so the relaxation never triggers and the strict threshold keeps the bad
entries out; in a quiet grind it lets the bot trade the shallow pullbacks.
The relaxation is time-based, not trend-based — a trend gate was tested and
did not separate the two regimes.

Execution
---------
- One $100 tranche per buy (the minimum notional), at most one order a bar.
- Sells peel one $100 tranche per bar once the exit triggers; a position
  worth ~$100 or less is sold whole.
- max_slippage_bps 100 on every order; 1-minute moves on this window top
  out near 52 bps, so fills are never rejected for slippage.
- All arithmetic is integer (prices are raw ints at price_scale 5), no
  clock, no environment, no randomness: two runs produce byte-identical
  action logs.

Backtest (local simulator mirroring the harness fill math exactly,
validated by reproducing DipScalper's grade-local numbers to the cent):
- Dev window (1,440 bars): net PnL +$33.25, 147 trades, max drawdown 2.3%.
- 21 rolling 4h windows: mean PnL +$4.59, P(>=20 trades and PnL > 0) 0.57.
- 6 non-overlapping 4h slices: 5 of 6 pass the guardrail with positive
  PnL (mean +$4.49); the 6th still trades (10 trades, +$1.35).
"""

import os
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars  # noqa: E402

SYMBOL = "CBBTC"

# SMA length in bars (minutes). v8: 16, not 18 — the simulator shows a
# 16-bar mean tracks reversions a little faster: dev PnL +$33.25 vs
# +$32.75 and non-overlapping 4h slices mean +$4.49 vs +$4.26, with the
# same 147 trades and 2.3% max drawdown (search8.py).
SMA_BARS = 16
# Entry: buy when the close sits this far under the SMA, in basis points.
DIP_BPS = 45
# Exit: peel tranches back when the close sits this far over the SMA.
RECOVER_BPS = 40
# Quiet clock: bars without a buy after which the entry relaxes.
QUIET_BARS = 120
# Relaxed entry threshold, used only after a quiet stretch.
RELAXED_DIP_BPS = 15
# One tranche, in USDC raw units (6 decimals): $100, the minimum notional.
TRANCHE = 100_000_000
# A position worth no more than a tranche plus this is sold whole.
WHOLE_SELL_SLACK = 1_000_000
MAX_SLIPPAGE_BPS = 100
BPS = 10_000


class QuietDip:
    """State for one run: the close history, the hold/exit target, and the
    sequence number of the last buy order sent."""

    def __init__(self):
        self.closes = deque(maxlen=SMA_BARS)
        self.holding = False
        self.last_buy_seq = -10**9

    def decide(self, state):
        if state.warming_up:
            return []
        close = state.close(SYMBOL)
        if close is None:
            return []
        self.closes.append(close)
        if len(self.closes) < SMA_BARS:
            return []
        sma = sum(self.closes) // SMA_BARS
        dev_bps = (close - sma) * BPS // sma
        dip = RELAXED_DIP_BPS if state.seq - self.last_buy_seq >= QUIET_BARS else DIP_BPS
        if dev_bps <= -dip:
            self.holding = True
        elif dev_bps >= RECOVER_BPS:
            self.holding = False
        if self.holding:
            if state.cash < TRANCHE:
                return []
            self.last_buy_seq = state.seq
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": TRANCHE,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        if qty <= 0:
            return []
        value = state.value(SYMBOL, qty)
        if value <= 0:
            return []
        if value <= TRANCHE + WHOLE_SELL_SLACK:
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        sell_qty = (qty * TRANCHE + value - 1) // value
        if sell_qty <= 0 or sell_qty >= qty:
            return []
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": sell_qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]


BOT = QuietDip()


def on_batch(state, batch):
    return BOT.decide(state)


makefun_bars.run(on_batch)
