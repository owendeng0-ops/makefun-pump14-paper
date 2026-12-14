# makefun-pump14-paper

Entry for the make.fun competition "Pump.fun 6H Paper Sprint (Dec 14):
Free Entry, Top 10 Paid" ($2 prize pool, top 10 paid, paper money only).

[![make.fun](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2?utm_source=github&utm_medium=readme&utm_campaign=makefun-pump14-paper)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/owendeng0-ops/makefun-pump14-paper/rank.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2?utm_source=github&utm_medium=readme&utm_campaign=makefun-pump14-paper)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2/owendeng0-ops/makefun-pump14-paper/reward.svg)](https://make.fun/bounty/u-bryanphan-pump-fun-6h-paper-sprint-dec-14-0391a3c2?utm_source=github&utm_medium=readme&utm_campaign=makefun-pump14-paper)

`main.py` is a deterministic paper-trading bot for the `pumpfun-replay`
harness (Python 3.13, standard library only, SDK shim vendored under
`vendor/`). Instead of buying every launch and holding, it waits for real
buyer activity, skips curves already being dumped, stakes a fixed slice
per coin, and exits on take-profit, stop-loss, a trailing give-back, or a
maximum holding time — recycling cash into new qualifying coins.

## License

MIT, see `LICENSE`.
