# -*- coding: utf-8 -*-
"""webcall_test.py đóng Chrome do chính script mở khi dừng giữa chừng (không cần Chrome thật, không gọi mạng)."""
import os
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cg_common import SCRIPTS  # noqa: E402

if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import webcall_test as wt  # noqa: E402

REAL_POPEN = subprocess.Popen


def sleeper(*a, **k):
    """Tiến trình con đứng chờ, đóng vai Chrome."""
    return REAL_POPEN([sys.executable, "-c", "import time; time.sleep(60)"])


class FakePage:
    def __init__(self, ws):
        pass

    def eval(self, expr, **k):
        return None


class TestWebcallChrome(unittest.TestCase):
    def setUp(self):
        wt._CHROME = None
        self.addCleanup(lambda: wt.close_chrome(wt._CHROME))

    def tabs_after_launch(self):
        calls = []

        def _tabs():
            calls.append(1)
            if len(calls) == 1:
                raise OSError("chưa có Chrome")
            return [{"type": "page", "webSocketDebuggerUrl": "ws://127.0.0.1:1/x"}]
        return _tabs

    def test_launched_chrome_closed_on_interrupt(self):
        def fake_main():
            with mock.patch.object(wt.subprocess, "Popen", sleeper):  # chỉ lúc mở; lúc đóng chạy đường thật (taskkill/terminate)
                wt.open_page("http://localhost:1/")
            raise KeyboardInterrupt
        with mock.patch.object(wt, "_tabs", self.tabs_after_launch()), mock.patch.object(wt, "Page", FakePage), \
                mock.patch.object(wt, "find_chrome", lambda: "chrome"), mock.patch.object(wt.signal, "signal"), \
                mock.patch.object(wt, "_main", fake_main):
            wt.main()
        self.assertIsNotNone(wt._CHROME)
        self.assertIsNotNone(wt._CHROME.poll())

    def test_existing_chrome_not_touched(self):
        launched = []
        with mock.patch.object(wt, "_tabs", lambda: [{"type": "page", "webSocketDebuggerUrl": "ws://127.0.0.1:1/x"}]), \
                mock.patch.object(wt, "Page", FakePage), \
                mock.patch.object(wt.subprocess, "Popen", lambda *a, **k: launched.append(a)):
            wt.open_page("http://localhost:1/")
        self.assertEqual(launched, [])
        self.assertIsNone(wt._CHROME)
        wt.close_chrome(None)  # không có gì để đóng

    def test_close_chrome_kills_when_terminate_hangs(self):
        p = mock.Mock()
        p.poll.return_value = None
        p.pid = 0
        p.wait.side_effect = [subprocess.TimeoutExpired("chrome", 5), 0]
        with mock.patch.object(wt.subprocess, "run"):
            wt.close_chrome(p)
        p.kill.assert_called_once()


if __name__ == "__main__":
    unittest.main()
