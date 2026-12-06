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
        responses = iter([False, False, True, False, False, False])
        self.assertEqual(
            supervisor.monitor(server, lambda: next(responses), lambda _: None), 1
        )
        with self.assertRaises(StopIteration):
            next(responses)

    def test_unexpected_clean_exit_is_failure(self):
        server = Server()
        server.returncode = 0
        self.assertEqual(supervisor.monitor(server, sleep=lambda _: None), 1)


if __name__ == "__main__":
    unittest.main()
