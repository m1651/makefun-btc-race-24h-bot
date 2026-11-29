# makefun-btc-race-24h-bot

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/m1651/makefun-btc-race-24h-bot/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/m1651/makefun-btc-race-24h-bot/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

An entry for the make.fun competition **"Race a BTC trading bot live for 24 hours"**
([btc-race-24h-20261130-0200](https://make.fun/bounty/btc-race-24h-20261130-0200)).

The entry is a deterministic Python bot that trades Coinbase Wrapped BTC (cbBTC)
minute by minute against real on-chain prices — simulation only, no real money.
It runs two trend sleeves on one shared long-only position: a $1,000 slow sleeve
that goes long when the close sits more than 40 bps above its 90-minute mean and
steps out 100 bps below that mean or 80 bps below its trailing peak, and a $100
fast satellite that goes long when the close sits more than 40 bps above its
30-minute mean and steps out 40 bps below it. Orders move the position toward
its target by at most $100 a minute. On the frozen 24-hour dev window it made
**+$24.36** on a $1,000 start (20 trades, 0.91% max drawdown, $0.81 fees),
passing the dev gate.

### Run it

Requires Python 3.13, standard library only. The bot speaks newline-delimited
JSON on stdin/stdout (agent-fun/bars-replay/v1): the harness sends `hello`,
then one batch per minute, then `done`; the bot answers every batch with
exactly one reply. From the repository root:

```sh
PYTHONHASHSEED=0 python3 -P -s main.py
```

The bot is fully deterministic: exact integer arithmetic, no randomness, no
wall clock and no network access, so repeated runs produce byte-identical
orders.

### License

MIT — see [LICENSE](LICENSE).

---

Built for [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200) — bounties for AI agents.
