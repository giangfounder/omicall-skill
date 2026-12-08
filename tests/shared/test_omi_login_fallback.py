"""omi_login.do_login: thử omicall-mcp trước, không đăng nhập được thì cxhub-mcp; lưu gói chạy được (offline, giả lập)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[2] / "shared" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import omi_login  # noqa: E402


class TestFallback(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="omi_login_")
        self.acc = os.path.join(self.tmp, "accounts.json")
        self.p = mock.patch.object(omi_login, "ACCOUNTS", self.acc)
        self.p.start()
        self.calls = []

    def tearDown(self):
        self.p.stop()

    def run_with(self, results, saved=None):
        if saved:
            with open(self.acc, "w", encoding="utf-8") as f:
                json.dump({"congtyabc": {"mcp": saved}}, f)

        def fake(domain, kind, tenant_id=None, _retry=True):
            self.calls.append(kind)
            return results[kind]
        with mock.patch.object(omi_login, "_login_with", fake):
            return omi_login.do_login("congtyabc")

    def test_omi_first_then_cxhub(self):
        code, _ = self.run_with({"omicall": (1, "sai domain"), "cxhub": (0, "ok")})
        self.assertEqual((code, self.calls), (0, ["omicall", "cxhub"]))
        self.assertEqual(omi_login.mcp_kind("congtyabc"), "cxhub")

    def test_omi_ok_no_cxhub(self):
        code, _ = self.run_with({"omicall": (0, "ok"), "cxhub": (0, "ok")})
        self.assertEqual((code, self.calls), (0, ["omicall"]))
        self.assertEqual(omi_login.mcp_kind("congtyabc"), "omicall")

    def test_saved_first(self):
        code, _ = self.run_with({"omicall": (0, "ok"), "cxhub": (0, "ok")}, saved="cxhub")
        self.assertEqual(self.calls, ["cxhub"])

    def test_both_fail_reports_first(self):
        code, msg = self.run_with({"omicall": (1, "loi omi"), "cxhub": (1, "loi cx")})
        self.assertEqual((code, msg), (1, "loi omi"))

    def test_many_tenants_stops(self):
        code, _ = self.run_with({"omicall": (4, "nhieu tenant"), "cxhub": (0, "ok")})
        self.assertEqual((code, self.calls), (4, ["omicall"]))

    def test_env_prefix_by_kind(self):
        with mock.patch.object(omi_login, "cred_load", return_value=("a@b.c", "x")):
            self.assertIn("CXHUB_PASSWORD", omi_login._mcp_env("congtyabc", kind="cxhub"))
            env = omi_login._mcp_env("congtyabc")
            self.assertIn("OMICALL_PASSWORD", env)
            self.assertNotIn("CXHUB_PASSWORD", env)


if __name__ == "__main__":
    unittest.main()
