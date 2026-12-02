import contextlib
import io
import os
import runpy
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from core.config import (
    REQUIRED_ENVIRONMENT_VARIABLES,
    missing_required_environment_variables,
)


MAIN_PATH = Path(__file__).resolve().parents[1] / "main.py"


class RequiredEnvironmentTests(unittest.TestCase):
    def test_reports_missing_keys_in_stable_order(self):
        self.assertEqual(
            missing_required_environment_variables({}),
            list(REQUIRED_ENVIRONMENT_VARIABLES),
        )

    def test_treats_whitespace_only_values_as_missing(self):
        environment = {name: "configured" for name in REQUIRED_ENVIRONMENT_VARIABLES}
        environment["LANGFUSE_SECRET_KEY"] = "  \t "

        self.assertEqual(
            missing_required_environment_variables(environment),
            ["LANGFUSE_SECRET_KEY"],
        )

    def test_accepts_non_blank_values(self):
        environment = {name: "configured" for name in REQUIRED_ENVIRONMENT_VARIABLES}
        self.assertEqual(missing_required_environment_variables(environment), [])


class CliExitStatusTests(unittest.TestCase):
    def run_cli(self, environment):
        graph = Mock()
        graph.stream.return_value = []
        handler = Mock()
        build_graph = Mock(return_value=graph)
        callback_handler = Mock(return_value=handler)

        dotenv_module = types.ModuleType("dotenv")
        dotenv_module.load_dotenv = Mock()
        graph_module = types.ModuleType("core.graph")
        graph_module.build_graph = build_graph
        langfuse_module = types.ModuleType("langfuse")
        langfuse_module.__path__ = []
        callback_module = types.ModuleType("langfuse.callback")
        callback_module.CallbackHandler = callback_handler

        modules = {
            "dotenv": dotenv_module,
            "core.graph": graph_module,
            "langfuse": langfuse_module,
            "langfuse.callback": callback_module,
        }
        output = io.StringIO()
        with (
            patch.dict(sys.modules, modules),
            patch.dict(os.environ, environment, clear=True),
            patch.object(sys, "argv", [str(MAIN_PATH)]),
            contextlib.redirect_stdout(output),
            self.assertRaises(SystemExit) as raised,
        ):
            runpy.run_path(str(MAIN_PATH), run_name="__main__")

        return raised.exception.code, output.getvalue(), build_graph, callback_handler, handler

    def test_missing_keys_exit_nonzero_before_starting_agents(self):
        code, output, build_graph, callback_handler, _ = self.run_cli({})

        self.assertEqual(code, 1)
        self.assertIn("OPENAI_API_KEY", output)
        self.assertEqual(build_graph.call_count, 0)
        self.assertEqual(callback_handler.call_count, 0)

    def test_successful_run_exits_zero_and_flushes_trace(self):
        environment = {name: "configured" for name in REQUIRED_ENVIRONMENT_VARIABLES}
        code, _, build_graph, callback_handler, handler = self.run_cli(environment)

        self.assertEqual(code, 0)
        build_graph.assert_called_once()
        callback_handler.assert_called_once()
        handler.flush.assert_called_once()


if __name__ == "__main__":
    unittest.main()
