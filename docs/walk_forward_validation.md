# Fixed-Window Backtest Plan

This plan reruns the checked-in `EthBtcTrendCompound4hV4` strategy in three
historical windows. It does not retrain or freeze parameters before an
unseen test segment, so these runs are not independent out-of-sample
evidence or proof of future returns.

From the repository root:

```bash
python ft_userdata/user_data/tools/run_walkforward_validation.py
python ft_userdata/user_data/tools/run_walkforward_validation.py --check
python ft_userdata/user_data/tools/run_walkforward_validation.py --download-plan
```

The first command only prints the plan. The second checks the resolved
service, image, bind mount and configuration without starting a container.
The third prints a download command for both ETH and the BTC reference
series, including 100 days of warmup before the first requested window.
Execute that command inside `ft_userdata`, not at the repository root.
None of these checks verifies that the market history is available. The
runner selects the checked-in 4h dry-run config and the versioned 2026.10
Freqtrade image. This replaces the earlier wrapper for unshipped 5m models.

To run historical backtests, first follow the README data-download guide.
Then start one explicit window:

```bash
python ft_userdata/user_data/tools/run_walkforward_validation.py --window A --run
```

Substitute `B`, `C` or `all` as needed. Inspect the effective start/end
dates, including startup-candle history and any data gaps, rather than
assuming the requested span matches coverage.

| Window | Requested range (exclusive end) | Return | Drawdown | Trades | Profit factor |
| --- | --- | --- | --- | --- | --- |
| A | 20200101-20220101 | pending | pending | pending | pending |
| B | 20220101-20240101 | pending | pending | pending | pending |
| C | 20240101-20260501 | pending | pending | pending | pending |

Record the public commit SHA, engine version, exact command, data coverage,
measured outputs and failure notes before replacing any pending field. Do
not publish raw data, logs, SQLite files, or backtest ZIPs. The automated
checks validate syntax, the command plan and Compose configuration, not
historical strategy performance.
