"""Preview or run the public V4 fixed-window backtests. Never starts trading."""

import argparse
import json
import shlex
import subprocess
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
COMPOSE = "docker-compose.eth-btc-trend-compound-4h-v4-dryrun.yml"
SERVICE = "freqtrade-eth-btc-trend-compound-4h-v4-dryrun"
CONFIG = "user_data/config_eth_btc_trend_compound_4h_v4_dryrun.json"
STRATEGY = "EthBtcTrendCompound4hV4"
PAIRS = ("ETH/USDT:USDT", "BTC/USDT:USDT")
STARTUP_CANDLES = 600
WINDOWS = {"A": "20200101-20220101", "B": "20220101-20240101", "C": "20240101-20260501"}


def download_command(window: str) -> list[str]:
    """Preview only: include the informative BTC series and 600 prior 4h bars."""
    ranges = list(WINDOWS.values()) if window == "all" else [WINDOWS[window]]
    start = datetime.strptime(ranges[0].split("-")[0], "%Y%m%d")
    end = ranges[-1].split("-")[1]
    warmup = start - timedelta(hours=4 * STARTUP_CANDLES)
    return [
        "docker", "compose", "-f", COMPOSE, "run", "--rm", SERVICE,
        "download-data", "--config", f"/freqtrade/{CONFIG}", "--pairs", *PAIRS,
        "--timeframes", "4h", "--timerange", f"{warmup:%Y%m%d}-{end}",
    ]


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
    if config.get("api_server", {}).get("enabled") or config.get("force_entry_enable"):
        raise ValueError("Public backtests must not enable API control or forced entry.")
    if config.get("strategy") != STRATEGY or config.get("timeframe") != "4h":
        raise ValueError("The fixed-window plan requires the V4 4h strategy.")
    exchange = config.get("exchange", {})
    if exchange.get("pair_whitelist") != [PAIRS[0]] or exchange.get("name") != "okx" or config.get("trading_mode") != "futures":
        raise ValueError("Expected the public OKX ETH futures configuration.")
    if any(exchange.get(key) for key in ("key", "secret", "password")):
        raise ValueError("Use the public configuration without exchange credentials.")


def check_compose(root: Path) -> None:
    result = subprocess.run(
        ["docker", "compose", "-f", COMPOSE, "config", "--format", "json"],
        cwd=root, check=True, capture_output=True, text=True,
    )
    service = json.loads(result.stdout)["services"].get(SERVICE)
    if not service or service.get("image") != "freqtradeorg/freqtrade:2026.10":
        raise ValueError("Missing V4 dry-run service or unexpected Freqtrade image.")
    if service.get("ports") or service.get("entrypoint") or service.get("environment"):
        raise ValueError("The public plan cannot use published ports, entrypoint or environment overrides.")
    if not any(v.get("target") == "/freqtrade/user_data" and v.get("type") == "bind"
               and Path(v["source"]).resolve() == (root / "user_data").resolve()
               for v in service.get("volumes", [])):
        raise ValueError("The service must bind the repository user_data directory.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", choices=(*WINDOWS, "all"), default="all")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--download-plan", action="store_true", help="Print the data command only, without running Docker.")
    mode.add_argument("--check", action="store_true", help="Validate the Compose service without running Docker containers.")
    mode.add_argument("--run", action="store_true", help="Run historical backtests with already-downloaded data.")
    args = parser.parse_args(argv)
    windows = WINDOWS if args.window == "all" else (args.window,)
    try:
        check_inputs(ROOT)
        if args.download_plan:
            print(shlex.join(download_command(args.window)))
            return 0
        if args.check or args.run:
            check_compose(ROOT)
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
