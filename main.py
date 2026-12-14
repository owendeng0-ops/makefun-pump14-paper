"""Pump.fun 6h paper-trading bot: filtered momentum with hard exits.

Most fresh pump.fun curves die within minutes, and the equal-weight
baseline buys all of them and holds. This bot instead:

* only buys a coin once real buyers have shown up (enough trades and
  enough real SOL in the curve), so one-wallet launches are skipped;
* requires the curve price to still be above where it started, i.e.
  early buyers are not already dumping into the launch;
* stakes a fixed slice per coin, capped by the harness size cap, and
  keeps at most the allowed number of open positions;
* exits on a take-profit, a stop-loss, a trailing give-back from the
  peak, or a maximum holding time, whichever comes first. Memecoin
  curves round-trip fast, so banking a gain beats riding it back down;
* keeps trading new qualifying coins after exits, which also clears
  the minimum-bar rule (round trips on at least 20 coins).

Price is tracked as virtual_quote / virtual_token from the curve
reserves the shim maintains; only ratios matter, so float precision is
fine and fully deterministic for identical inputs.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
STAKE = SOL // 10            # 0.10 SOL per coin; 10 SOL capital, max 5 open
MIN_BUY = SOL // 50          # 0.02 SOL: below this a round trip is noise
MIN_TRADES = 8               # real activity, not just the creator's buy
MIN_REAL_SOL = SOL // 2      # 0.5 SOL of real money already in the curve
MAX_REAL_SOL = 60 * SOL      # late curves have little upside left
TAKE_PROFIT = 1.8            # bank +80%
STOP_LOSS = 0.55             # cut at -45%
TRAIL_ARM = 1.35             # trailing stop arms after +35%
TRAIL_GIVEBACK = 0.72        # sell if price falls to 72% of the peak
MAX_HOLD_SLOTS = 9000        # ~1 hour at 2.5 slots/sec, then recycle cash
MAX_SLIPPAGE_BPS = 3000  # wide: latency moves these curves a lot in 2 slots

# Per-mint bookkeeping: first seen price, entry price, peak, entry slot.
first_price = {}
entry = {}      # mint -> (entry_price, entry_slot)
peak = {}
decided = set()  # mints already bought or permanently skipped


def price(curve):
    if curve.virtual_token_reserves <= 0:
        return None
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def on_batch(state, batch):
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    free = state.free_cash_lamports()
    slots_open = caps["max_open_positions"] - state.committed_position_count()
    orders = []

    # --- exits first, so cash and position slots recycle this batch ---
    for mint, holding in list(state.positions.items()):
        curve = state.curves.get(mint)
        if curve is None or curve.complete or mint not in entry:
            continue
        p = price(curve)
        if p is None:
            continue
        entry_price, entry_slot = entry[mint]
        peak[mint] = max(peak.get(mint, p), p)
        ratio = p / entry_price
        aged = state.slot - entry_slot > MAX_HOLD_SLOTS
        trailing = peak[mint] > entry_price * TRAIL_ARM and p < peak[mint] * TRAIL_GIVEBACK
        if ratio >= TAKE_PROFIT or ratio <= STOP_LOSS or trailing or aged:
            if len(orders) >= caps["max_orders_per_batch"]:
                break
            orders.append({
                "side": "sell",
                "mint": mint,
                "token_amount": holding.token_amount,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            })
            del entry[mint]
            peak.pop(mint, None)

    # --- entries: scan this batch's events for qualifying curves ---
    for e in batch["events"]:
        mint = e["mint"]
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        p = price(curve)
        if p is None:
            continue
        if mint not in first_price:
            first_price[mint] = p
        if mint in decided or mint in state.positions or mint in entry:
            continue
        if curve.trades < MIN_TRADES or curve.real_quote_reserves < MIN_REAL_SOL:
            continue  # not yet; may qualify on a later batch
        decided.add(mint)
        if curve.real_quote_reserves > MAX_REAL_SOL:
            continue  # already ran; upside mostly gone
        if p < first_price[mint] * 1.05:
            continue  # early buyers are dumping, not accumulating
        cap = state.max_buy_lamports(mint)
        amount = min(cap, STAKE)
        if amount < MIN_BUY:
            continue
        if len(orders) >= caps["max_orders_per_batch"] or slots_open <= 0:
            continue
        if free < amount + tx:
            continue
        orders.append({
            "side": "buy",
            "mint": mint,
            "quote_lamports": amount,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        })
        entry[mint] = (p, state.slot)
        peak[mint] = p
        free -= amount + tx
        slots_open -= 1

    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
