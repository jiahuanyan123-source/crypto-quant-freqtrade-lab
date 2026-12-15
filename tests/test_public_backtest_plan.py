import contextlib
import importlib.util
import io
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "ft_userdata"
SPEC = importlib.util.spec_from_file_location(
    "public_backtest_plan", ROOT / "user_data/tools/run_walkforward_validation.py"
)
plan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(plan)


class PublicBacktestPlanTests(unittest.TestCase):
    def test_public_templates_have_no_enabled_api_or_exchange_credentials(self):
        for path in (ROOT / "user_data").glob("config_eth_btc_trend_compound_4h_v4_*.json"):
            config = json.loads(path.read_text(encoding="utf-8"))
            self.assertIs(config["dry_run"], True)
            self.assertFalse(config.get("api_server", {}).get("enabled"))
            self.assertFalse(any(config["exchange"].get(k) for k in ("key", "secret", "password")))
            if "template" in path.name:
                self.assertEqual(config["initial_state"], "stopped")

    def test_download_plan_includes_informative_pair_and_startup_history(self):
        for window in [*plan.WINDOWS, "all"]:
            cmd = plan.download_command(window)
            self.assertEqual(cmd[cmd.index("--pairs") + 1:cmd.index("--timeframes")],
                             ["ETH/USDT:USDT", "BTC/USDT:USDT"])
            start, end = cmd[-1].split("-")
            first, last = ("A", "C") if window == "all" else (window, window)
            first_date = datetime.strptime(plan.WINDOWS[first][:8], "%Y%m%d")
            self.assertEqual(first_date - datetime.strptime(start, "%Y%m%d"), timedelta(days=100))
            self.assertEqual(end, plan.WINDOWS[last][-8:])
        with patch.object(plan.subprocess, "run") as execute, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(plan.main(["--download-plan"]), 0)
        execute.assert_not_called()

    def test_wrong_compose_image_or_mount_blocks_execution(self):
        for service in ({"image": "freqtradeorg/freqtrade:stable"},
                        {"image": "freqtradeorg/freqtrade:2026.10", "volumes": []}):
            with patch.object(plan.subprocess, "run") as execute, contextlib.redirect_stderr(io.StringIO()):
                execute.return_value.stdout = json.dumps({"services": {plan.SERVICE: service}})
                with self.assertRaises(SystemExit):
                    plan.main(["--run", "--window", "A"])
                execute.assert_called_once()
                self.assertIn("config", execute.call_args.args[0])

    def test_repository_inputs_exist_and_use_dry_run(self):
        plan.check_inputs(ROOT)

    def test_commands_use_public_strategy_and_contiguous_ranges(self):
        ranges = list(plan.WINDOWS.values())
        self.assertEqual(ranges[0].split("-")[1], ranges[1].split("-")[0])
        self.assertEqual(ranges[1].split("-")[1], ranges[2].split("-")[0])
        for window in plan.WINDOWS:
            command = plan.backtest_command(window)
            self.assertIn("backtesting", command)
            self.assertNotIn("trade", command)
            self.assertIn(plan.COMPOSE, command)
            self.assertIn(f"/freqtrade/{plan.CONFIG}", command)
            self.assertIn(plan.STRATEGY, command)

    def test_preview_never_invokes_docker(self):
        with patch.object(plan.subprocess, "run") as execute, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(plan.main(["--window", "A"]), 0)
        execute.assert_not_called()
