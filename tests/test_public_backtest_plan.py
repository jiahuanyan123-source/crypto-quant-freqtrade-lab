import contextlib
import importlib.util
import io
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "ft_userdata"
SPEC = importlib.util.spec_from_file_location(
    "public_backtest_plan", ROOT / "user_data/tools/run_walkforward_validation.py"
)
plan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(plan)


class PublicBacktestPlanTests(unittest.TestCase):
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
