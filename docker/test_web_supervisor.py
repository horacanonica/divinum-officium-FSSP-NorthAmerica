import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "supervisor", Path(__file__).with_name("web-supervisor.py")
)
supervisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supervisor)


class Server:
    returncode = None

    def poll(self):
        return self.returncode


class WatchdogTests(unittest.TestCase):
    def test_sustained_failure(self):
        server = Server()
        self.assertEqual(supervisor.monitor(server, lambda: False, lambda _: None), 1)

    def test_success_resets_failure_count(self):
        server = Server()
        # One short of the limit, a success, then a full run of failures.
        responses = iter(
            [False] * (supervisor.FAILURE_LIMIT - 1)
            + [True]
            + [False] * supervisor.FAILURE_LIMIT
        )
        self.assertEqual(
            supervisor.monitor(server, lambda: next(responses), lambda _: None), 1
        )
        with self.assertRaises(StopIteration):
            next(responses)

    def test_failures_below_limit_do_not_exit(self):
        server = Server()
        remaining = {"n": supervisor.FAILURE_LIMIT - 1}

        def probe():
            if remaining["n"] > 0:
                remaining["n"] -= 1
                return False
            server.returncode = 0
            return True

        self.assertEqual(supervisor.monitor(server, probe, lambda _: None), 1)
        self.assertEqual(remaining["n"], 0)

    def test_unexpected_clean_exit_is_failure(self):
        server = Server()
        server.returncode = 0
        self.assertEqual(supervisor.monitor(server, sleep=lambda _: None), 1)


if __name__ == "__main__":
    unittest.main()
