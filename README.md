# Mahakam Calm Options

Small long-premium defined-risk options: one contract each on SPY/QQQ/IWM/DIA, expiry 10-45 days, near-the-money strikes, calls and puts balanced, never naked short. Daily brake -1%, profit lock +2%, flatten before deadline. Paper only.

Entry for make.fun `predicted-options-all-week-01` (predicted.gg paper trading, Witnessed Ghost League). `main.py` copies `PREDICTED.json` to `/output/` for the sandbox; `bot.py` runs live on the entrant's machine with `CT_API_KEY` + `RACE_COMMIT8` in the environment (never committed), tagging orders `mf1.<commit8>.<n>`. `bind.py` places the far-below-touch bind order and writes `PREDICTED.json`.

MIT license.
