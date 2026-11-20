"""Preview or run the public V4 fixed-window backtests. Never starts trading."""

import argparse
import json
import shlex
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
COMPOSE = "docker-compose.eth-btc-trend-compound-4h-v4-dryrun.yml"
SERVICE = "freqtrade-eth-btc-trend-compound-4h-v4-dryrun"
CONFIG = "user_data/config_eth_btc_trend_compound_4h_v4_dryrun.json"
STRATEGY = "EthBtcTrendCompound4hV4"
WINDOWS = {"A": "20200101-20220101", "B": "20220101-20240101", "C": "20240101-20260501"}


def backtest_command(window: str) -> list[str]:
    return [
        "docker", "compose", "-f", COMPOSE, "run", "--rm", SERVICE,
        "backtesting", "--config", f"/freqtrade/{CONFIG}", "--strategy", STRATEGY,
        "--timerange", WINDOWS[window], "--enable-protections", "--cache", "none",
    ]


def check_inputs(root: Path) -> None:
    for name in (COMPOSE, CONFIG, f"user_data/strategies/{STRATEGY}.py"):
        if not (root / name).is_file():
            raise ValueError(f"Missing public input: {name}")
    config = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    if config.get("dry_run") is not True:
        raise ValueError("The public configuration must use dry_run=true.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", choices=(*WINDOWS, "all"), default="all")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Validate the Compose service without running Docker containers.")
    mode.add_argument("--run", action="store_true", help="Run historical backtests with already-downloaded data.")
    args = parser.parse_args(argv)
    windows = WINDOWS if args.window == "all" else (args.window,)
    try:
        check_inputs(ROOT)
        if args.check or args.run:
            services = subprocess.run(
                ["docker", "compose", "-f", COMPOSE, "config", "--services"],
                cwd=ROOT, check=True, capture_output=True, text=True,
            ).stdout.splitlines()
            if SERVICE not in services:
                raise ValueError(f"Compose service missing: {SERVICE}")
        for window in windows:
            command = backtest_command(window)
            print(f"{window}: {shlex.join(command)}", flush=True)
            if args.run:
                subprocess.run(command, cwd=ROOT, check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Backtest setup failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
