"""BTC trend bot for make.fun btc-race-24h-20261130-0200.

Trades Coinbase Wrapped BTC (cbBTC) vs USDC on 1-minute bars, long only,
$1,000 paper money, protocol agent-fun/bars-replay/v1.

Design (two trend sleeves on one shared long-only position):
  * Slow sleeve ($1,000): long while the close sits more than 40 bps above
    its 90-minute simple moving average; exits when the close falls more
    than 100 bps below that average, or more than 80 bps below the
    highest close seen since entry (trailing stop).
  * Fast satellite ($100): long while the close sits more than 40 bps above
    its 30-minute average; exits 40 bps below it. It keeps the bot active
    on shorter moves while the slow sleeve is flat.
  * Orders move the position toward its target by at most $100 a minute,
    so a full build or exit takes up to ten bars and never chases a single
    print. A round trip costs about 26 bps in fees, slippage and impact,
    so both sleeves only trade moves well above that.

All arithmetic is exact integer arithmetic (basis-point comparisons by
cross-multiplication); no floats, no randomness, no wall clock, no
network. Two runs on the same bars produce the same orders.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# --- swept parameters (dev window, 1,440 bars) ---------------------------
SLOW_N = 90            # slow moving-average length, bars
SLOW_ENTER_BPS = 40    # enter slow sleeve when close is this far above its SMA
SLOW_SMA_EXIT_BPS = 100  # exit slow sleeve when close is this far below its SMA
SLOW_TRAIL_BPS = 80   # exit slow sleeve when close is this far below its peak
SLOW_USD = 1000        # slow sleeve size, USDC
FAST_N = 30            # fast moving-average length, bars
FAST_ENTER_BPS = 40    # enter fast sleeve when close is this far above its SMA
FAST_EXIT_BPS = 40     # exit fast sleeve when close is this far below its SMA
FAST_USD = 100         # fast sleeve size, USDC
CHUNK_USD = 100        # most the position moves toward target in one reply, USDC
MAX_SLIPPAGE_BPS = 300

MICRO = 1_000_000
MIN_DIFF_MICRO = 99 * MICRO  # only trade when at least $99 away from target


class TrendBot:
    """Keeps the closes and the two sleeves' state; one decision per batch."""

    def __init__(self):
        self.closes = []       # closes seen so far, ints (price_scale 5)
        self.slow_on = False
        self.slow_peak = 0
        self.fast_on = False

    def _sma_above(self, n, close, bps):
        """True when close is more than bps above the n-bar SMA of closes
        including this one (exact integer comparison)."""
        k = self.closes[-n:] if len(self.closes) >= n else self.closes
        total = sum(k)
        m = len(k)
        return close * 10000 * m > total * (10000 + bps)

    def _sma_below(self, n, close, bps):
        """True when close is more than bps below the n-bar SMA."""
        k = self.closes[-n:] if len(self.closes) >= n else self.closes
        total = sum(k)
        m = len(k)
        return close * 10000 * m < total * (10000 - bps)

    def decide(self, state):
        close = state.close(SYMBOL)
        if close is None or state.warming_up:
            return []
        self.closes.append(close)

        # Slow sleeve: enter above its SMA, exit below its SMA or its trail.
        if self.slow_on:
            if close > self.slow_peak:
                self.slow_peak = close
            if (close * 10000 < self.slow_peak * (10000 - SLOW_TRAIL_BPS)
                    or self._sma_below(SLOW_N, close, SLOW_SMA_EXIT_BPS)):
                self.slow_on = False
        elif self._sma_above(SLOW_N, close, SLOW_ENTER_BPS):
            self.slow_on = True
            self.slow_peak = close

        # Fast sleeve: same shape on a shorter average.
        if self.fast_on:
            if self._sma_below(FAST_N, close, FAST_EXIT_BPS):
                self.fast_on = False
        elif self._sma_above(FAST_N, close, FAST_ENTER_BPS):
            self.fast_on = True

        target_usd = (SLOW_USD if self.slow_on else 0) + (FAST_USD if self.fast_on else 0)
        if target_usd > 1000:
            target_usd = 1000
        target = target_usd * MICRO

        held = state.positions.get(SYMBOL)
        qty = held.qty if held else 0
        cur = state.value(SYMBOL, qty, close)
        cash = state.cash

        if target == 0:
            if qty > 0:
                return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []
        diff = target - cur
        if diff >= MIN_DIFF_MICRO:
            notional = min(max(diff, 100 * MICRO), CHUNK_USD * MICRO, cash)
            if notional >= 100 * MICRO:
                return [{"side": "buy", "symbol": SYMBOL,
                         "notional_quote_units": notional,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []
        if diff <= -MIN_DIFF_MICRO:
            amt = min(-diff, CHUNK_USD * MICRO, cur)
            if amt >= cur - MICRO:  # empty rather than strand under $1
                return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            q = (amt * 10 ** 7 + close - 1) // close
            if q > qty:
                q = qty
            if q > 0:
                return [{"side": "sell", "symbol": SYMBOL, "qty": q,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []


_BOT = TrendBot()


def on_batch(state, batch):
    return _BOT.decide(state)


makefun_bars.run(on_batch)
