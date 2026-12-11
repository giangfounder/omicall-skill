"""omi_login call: chỉ công cụ đọc, che trường bí mật; gợi ý thêm tay Codex khi không có lệnh codex (offline, giả lập)."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[2] / "shared" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import omi_login  # noqa: E402


class FakeMcp:
    calls = []
    reply = (False, "{}")

    def __init__(self, env, package):
        pass

    def start(self):
        return self

    def call(self, tool, args):
        FakeMcp.calls.append((tool, args))
        return FakeMcp.reply

    def close(self):
        pass


class TestCall(unittest.TestCase):
    def setUp(self):
        FakeMcp.calls = []
        self.patches = [mock.patch.object(omi_login, "_Mcp", FakeMcp),
                        mock.patch.object(omi_login, "_mcp_env", lambda d, home=None, kind=None: {"X": "1"}),
                        mock.patch.object(omi_login, "_accounts", lambda: {}),
                        mock.patch.object(omi_login.omi_session, "server_home", lambda d: tempfile.gettempdir())]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def run_call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = omi_login.main(["call", "--domain", "congtyabc", *argv])
        return code, out.getvalue(), err.getvalue()

    def test_allowed_names(self):
        for t in ("list_flows", "get_flow", "search_contacts", "count_contacts"):
            self.assertTrue(omi_login.call_allowed(t), t)
        for t in ("create_contact", "update_ivr", "delete_audio", "login_omicall_mcp", "select_tenant",
                  "get_agent_pbx_info", "get_token", "get_api_secret", "send_zalo_message", "xlist_flows"):
            self.assertFalse(omi_login.call_allowed(t), t)

    def test_write_tool_refused_without_mcp(self):
        code, out, err = self.run_call("delete_contact", '{"id": "1"}')
        self.assertEqual(code, 2)
        self.assertEqual(FakeMcp.calls, [])
        self.assertIn("Từ chối", err)

    def test_bad_json_args(self):
        for bad in ("{khong", "[1, 2]"):
            self.assertEqual(self.run_call("list_flows", bad)[0], 2)
        self.assertEqual(FakeMcp.calls, [])

    def test_masks_secret_fields_recursively(self):
        jwt = "ey" + "Jhdr-gia.ey" + "Jbody-gia.chuky_gia"  # ghép lúc chạy: tránh mẫu JWT trong repo
        FakeMcp.reply = (False, json.dumps({"items": [{"name": "A", "access_token": "t1",
                                                       "sip": {"Password": "p1", "note": "Bearer " + jwt}}],
                                            "clientSecret": "s1"}))
        code, out, _ = self.run_call("list_agents", '{"page": 1}')
        self.assertEqual(code, 0)
        self.assertEqual(FakeMcp.calls, [("list_agents", {"page": 1})])
        for secret in ("t1", "p1", "s1", jwt):
            self.assertNotIn(secret, out)
        data = json.loads(out)
        self.assertEqual(data["result"]["items"][0]["name"], "A")
        self.assertEqual(data["result"]["items"][0]["sip"]["Password"], "***")

    def test_masks_plain_text_and_reports_error(self):
        FakeMcp.reply = (True, 'Lỗi: token=abc123 password: "p 2" secret=zz, ok')
        code, out, _ = self.run_call("get_flow", "{}")
        self.assertEqual(code, 1)
        for secret in ("abc123", "p 2", "zz"):
            self.assertNotIn(secret, out)
        self.assertTrue(json.loads(out)["is_error"])


class TestCodexHint(unittest.TestCase):
    def test_hint_when_no_cli_but_config_exists(self):
        home = tempfile.mkdtemp(prefix="omi_codex_")
        os.makedirs(os.path.join(home, ".codex"))
        Path(home, ".codex", "config.toml").write_text("", encoding="utf-8")
        with mock.patch.dict(os.environ, {"USERPROFILE": home, "HOME": home}), \
                mock.patch.object(omi_login.shutil, "which", lambda n: None):
            _, cmd, out = omi_login.register("congtyabc", "codex")
            hint = out.get("codex", "")
            self.assertIn("BỎ QUA", hint)
            self.assertIn("[mcp_servers.OMICall-congtyabc]", hint)
            self.assertIn('command = "python"', hint)
            self.assertIn('"serve", "--domain", "congtyabc"', hint)
            self.assertNotIn("PASSWORD", hint.upper())
            self.assertEqual(Path(home, ".codex", "config.toml").read_text(encoding="utf-8"), "")  # không tự ghi
            os.remove(os.path.join(home, ".codex", "config.toml"))
            self.assertEqual(omi_login.register("congtyabc", "codex")[2], {})


if __name__ == "__main__":
    unittest.main()
