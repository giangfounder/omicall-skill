# -*- coding: utf-8 -*-
import os
import sys
import unittest

from _util import SCRIPTS, run


class TestOmiBotLib(unittest.TestCase):
    def test_no_cookie_path(self):
        with open(os.path.join(SCRIPTS, "omi_bot_lib.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("document.cookie", src)
        self.assertNotIn("token_from_cdp", src)
        self.assertNotIn('domain in t["url"]', src)

    def test_help_offline(self):
        code, out, _ = run("omi_bot_lib.py", "--help")
        self.assertEqual(code, 0)
        self.assertIn("--domain", out)

    def test_mask_secrets(self):
        sys.path.insert(0, SCRIPTS)
        try:
            import omi_bot_lib
        finally:
            sys.path.pop(0)
        m = omi_bot_lib.mask_secrets({"headers": [{"id": "x", "key": "Authorization", "value": "Bearer abc.def.ghi"}],
                                      "token": "abc"})
        self.assertNotIn("abc.def.ghi", str(m))
        self.assertNotIn("'abc'", str(m))


    def test_get_token_accepts_full_domain(self):
        import base64
        import json
        import time
        from unittest import mock
        enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
        tok = enc({"alg": "none"}) + "." + enc({"domain": "congtyabc", "exp": time.time() + 3600}) + ".x"
        sys.path.insert(0, SCRIPTS)  # get_token import omi_session lúc gọi
        try:
            import omi_bot_lib
            with mock.patch.dict(os.environ, {"OMI_TOKEN": tok}):
                for d in ("congtyabc", "congtyabc.omicrm.io", "https://congtyabc.omicrm.io"):
                    self.assertEqual(omi_bot_lib.get_token(d), tok)
                with self.assertRaises(SystemExit):
                    omi_bot_lib.get_token("other")
        finally:
            sys.path.pop(0)

if __name__ == "__main__":
    unittest.main()
