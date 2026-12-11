"""self_update.py: kéo cả repo, báo mọi skill đổi phiên bản, tự nối skill mới, thay bản chép tay bằng đường dẫn.
Chạy trên thư mục tạm, không gọi git hay mạng."""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load():
    spec = importlib.util.spec_from_file_location("self_update_t", ROOT / "shared" / "scripts" / "self_update.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class TestSelfUpdateAll(unittest.TestCase):
    def setUp(self):
        self.su = load()
        self.tmp = Path(tempfile.mkdtemp(prefix="omi_su_"))
        self.su.CACHE = self.tmp / "cache"
        self.repo = self.tmp / "repo"
        for n, v in (("omicall-a", "1.0.0"), ("omicall-b", "2.0.0")):
            (self.repo / n).mkdir(parents=True)
            (self.repo / n / "VERSION").write_text(v, encoding="utf-8")
        (self.repo / "shared").mkdir()  # không có VERSION -> không phải skill
        self.agent = self.tmp / "agent"
        self.agent.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_repo_skills_only_versioned_omicall_dirs(self):
        self.assertEqual(self.su.repo_skills(self.repo), {"omicall-a": "1.0.0", "omicall-b": "2.0.0"})

    def test_version_changes_lists_every_skill(self):
        lines = self.su.version_changes({"omicall-a": "1.0.0", "omicall-c": "1.0.0"},
                                        {"omicall-a": "1.1.0", "omicall-b": "2.0.0"})
        text = "\n".join(lines)
        self.assertIn("omicall-a: 1.0.0 -> 1.1.0", text)
        self.assertIn("omicall-b: mới", text)
        self.assertIn("omicall-c: đã bỏ", text)

    def test_link_new_skill_and_warn_dangling(self):
        ok, err = self.su.make_link(self.agent / "omicall-a", self.repo / "omicall-a")
        self.assertTrue(ok, err)
        self.assertIn(self.agent, [Path(d) for d in self.su.agent_dirs(self.repo, extra=[self.agent])])
        (self.repo / "omicall-old").mkdir()
        self.su.make_link(self.agent / "omicall-old", self.repo / "omicall-old")
        (self.repo / "omicall-old").rmdir()
        added, warns = self.su.link_skills(self.repo, [self.agent])
        self.assertEqual([Path(a).name for a in added], ["omicall-b"])
        self.assertEqual((self.agent / "omicall-b" / "VERSION").read_text(encoding="utf-8"), "2.0.0")
        self.assertTrue(any("omicall-old" in w for w in warns), warns)
        self.assertTrue(self.su.is_link(self.agent / "omicall-b"))

    def test_agent_dir_without_link_to_repo_is_ignored(self):
        (self.agent / "omicall-a").mkdir()  # bản chép tay, không trỏ vào repo
        self.assertEqual(self.su.agent_dirs(self.repo, extra=[self.agent]), [])

    def test_replace_copy_moves_to_backup(self):
        cp = self.agent / "omicall-a"
        cp.mkdir()
        (cp / "VERSION").write_text("0.9.0", encoding="utf-8")
        (cp / "ghi-chu.txt").write_text("giữ lại", encoding="utf-8")
        self.assertFalse(self.su.is_link(cp))
        done, warns = self.su.replace_copies(self.repo, self.agent)
        self.assertEqual(len(done), 1, warns)
        self.assertTrue(self.su.is_link(cp))
        self.assertEqual((cp / "VERSION").read_text(encoding="utf-8"), "1.0.0")
        baks = list((self.su.CACHE / "backup").iterdir())
        self.assertEqual(len(baks), 1)
        self.assertEqual((baks[0] / "ghi-chu.txt").read_text(encoding="utf-8"), "giữ lại")


class TestSelfUpdateMain(unittest.TestCase):
    """main(): mốc thời gian ghi cả khi pull lỗi; --subagent/OMI_SUBAGENT bỏ qua; không --link thì không tạo đường dẫn."""

    def setUp(self):
        self.su = load()
        self.tmp = Path(tempfile.mkdtemp(prefix="omi_su_main_"))
        self.su.CACHE = self.tmp / "cache"
        self.su.STAMP = self.su.CACHE / "all.last"
        skill = self.tmp / "repo" / "omicall-a"
        skill.mkdir(parents=True)
        (skill / "VERSION").write_text("1.0.0", encoding="utf-8")
        (self.tmp / "repo" / "omicall-moi").mkdir()
        (self.tmp / "repo" / "omicall-moi" / "VERSION").write_text("0.1.0", encoding="utf-8")
        self.su.SKILL_DIR = skill
        self.su.NAME = skill.name
        self.agent = self.tmp / "agent"
        self.agent.mkdir()
        self.calls = []
        repo = str(self.tmp / "repo")

        def fake_run(args, timeout=60):
            self.calls.append(args)
            if "rev-parse" in args and "--show-toplevel" in args:
                return 0, repo, ""
            if "pull" in args:
                return 1, "", "mất mạng"
            return 0, "abc", ""
        self.su.run = fake_run
        self.su.agent_dirs = lambda top, extra=(): [self.agent]
        self.made = []
        self.su.make_link = lambda dst, src: (self.made.append(dst) or True, "")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def out(self, argv, env=None):
        import io
        import os
        from contextlib import redirect_stdout
        from unittest import mock
        buf = io.StringIO()
        with mock.patch.dict(os.environ, env or {}, clear=False), redirect_stdout(buf):
            code = self.su.main(argv)
        return code, buf.getvalue()

    def test_stamp_before_pull_and_short_timeouts(self):
        seen = []
        orig = self.su.run

        def spy(args, timeout=60):
            seen.append((args, timeout, self.su.STAMP.exists()))
            return orig(args, timeout)
        self.su.run = spy
        self.out([], {"OMI_SUBAGENT": ""})
        git = [(a, t, s) for a, t, s in seen if a[0] == "git"]
        pulls = [s for a, t, s in git if "pull" in a]
        self.assertEqual(pulls, [True], "mốc phải ghi trước khi pull (phiên khác không pull chồng)")
        worst = sum(t for a, t, s in git)  # tất cả lệnh git trên đường cập nhật repo clone
        self.assertLessEqual(worst, 50, "chờ xấu nhất %d giây" % worst)  # 150 giây trước 11/2026

    def test_stamp_written_even_when_pull_fails(self):
        code, out = self.out([], {"OMI_SUBAGENT": ""})
        self.assertIn("KHÔNG CẬP NHẬT ĐƯỢC", out)
        self.assertTrue(self.su.STAMP.exists())
        n = len(self.calls)
        code, out = self.out([], {"OMI_SUBAGENT": ""})
        self.assertIn("bỏ qua", out)
        self.assertEqual(len(self.calls), n, "lần hai không được gọi git")
        self.assertIn("SKILL_VERSION=omicall-a 1.0.0", out)

    def test_subagent_flag_and_env_skip_everything(self):
        for argv, env in ((["--subagent"], {"OMI_SUBAGENT": ""}), ([], {"OMI_SUBAGENT": "1"})):
            self.calls.clear()
            code, out = self.out(argv, env)
            self.assertEqual(code, 0)
            self.assertEqual(self.calls, [])
            self.assertIn("Chế độ subagent", out)
            self.assertTrue(out.strip().endswith("SKILL_VERSION=omicall-a 1.0.0"))
            self.assertFalse(self.su.STAMP.exists())

    def test_cp1252_console_does_not_crash(self):
        """Console Windows cp1252: print có dấu không văng UnicodeEncodeError, vẫn in đủ dòng SKILL_VERSION."""
        import io
        from unittest import mock
        raw = io.BytesIO()
        cons = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
        with mock.patch.object(self.su.sys, "stdout", cons):
            code = self.su.main(["--subagent"])
            cons.flush()
        self.assertEqual(code, 0)
        out = raw.getvalue().decode("utf-8")
        self.assertIn("Chế độ subagent", out)
        self.assertTrue(out.strip().endswith("SKILL_VERSION=omicall-a 1.0.0"))

    def test_no_link_without_flag(self):
        code, out = self.out([], {"OMI_SUBAGENT": ""})
        self.assertEqual(self.made, [])
        self.assertIn("CÓ SKILL MỚI", out)
        self.assertIn("--link", out)
        self.assertFalse((self.agent / "omicall-moi").exists())

    def test_link_flag_creates_links(self):
        code, out = self.out(["--force", "--link"], {"OMI_SUBAGENT": ""})
        self.assertIn(self.agent / "omicall-moi", [Path(p) for p in self.made])

    def test_copy_install_not_adopted_without_link(self):
        def fake_run(args, timeout=60):
            self.calls.append(args)
            if "--show-toplevel" in args:
                return 128, "", "not a git repository"
            return 0, "git version", ""
        self.su.run = fake_run
        self.su.remote_version = lambda *a: None
        self.su.adopt_copy = lambda: self.fail("không được clone/di chuyển khi thiếu --link")
        code, out = self.out([], {"OMI_SUBAGENT": ""})
        self.assertIn("--link", out)
        self.assertTrue(self.su.STAMP.exists())


    def test_called_skill_versions_on_every_path(self):
        for argv, env in ((["--subagent", "--skill", "omicall-moi"], {}),           # subagent
                          (["--skill", "omicall-moi"], {"OMI_SUBAGENT": ""}),       # pull (lỗi)
                          (["--skill", "omicall-moi"], {"OMI_SUBAGENT": ""})):      # trong 1 giờ: bỏ qua
            code, out = self.out(argv, env)
            self.assertIn("CALLED_SKILL=omicall-moi 0.1.0", out)
            self.assertTrue(out.strip().endswith("SKILL_VERSION=omicall-a 1.0.0"), out)

    def test_called_skill_missing_and_bad_name(self):
        code, out = self.out(["--subagent", "--skill", "omicall-khong-co"])
        self.assertIn("CHƯA CÀI omicall-khong-co", out)
        for bad in ("../x", "omicall-a/../../x", "khac"):
            with self.assertRaises(SystemExit) as cm:
                self.out(["--subagent", "--skill", bad])
            self.assertEqual(cm.exception.code, 2)

    def test_called_skill_md_changed_asks_reread(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.su.report({"omicall-moi": "0.1.0"}, {"omicall-moi": "0.2.0"},
                           ["omicall-moi/SKILL.md"], self.tmp / "repo", ["omicall-moi"])
        self.assertIn("SKILL.md ĐÃ THAY ĐỔI (omicall-moi)", buf.getvalue())

    def copy_install(self, remote):
        def fake_run(args, timeout=60):
            return (128, "", "") if "--show-toplevel" in args else (0, "", "")
        self.su.run = fake_run
        self.su.remote_version = lambda name=None: remote.get(name or self.su.NAME)
        (self.tmp / "repo" / "omicall-moi" / "SKILL.md").write_text("cũ", encoding="utf-8")
        cred = self.tmp / "repo" / "omicall-moi" / "references" / "credentials.md"
        cred.parent.mkdir()
        cred.write_text("bản thật trên máy", encoding="utf-8")

    def fake_zip(self, dest):
        top = Path(dest) / "omicall-skill-main"
        for n, v, md in (("omicall-a", "1.0.0", "a"), ("omicall-moi", "9.0.0", "mới"), ("omicall-them", "1.0.0", "t")):
            (top / n / "references").mkdir(parents=True)
            (top / n / "VERSION").write_text(v, encoding="utf-8")
            (top / n / "SKILL.md").write_text(md, encoding="utf-8")
            (top / n / "references" / "credentials.md").write_text("mẫu", encoding="utf-8")
        return top

    def test_copy_install_updates_from_zip_without_git(self):
        self.copy_install({"omicall-a": "1.0.0", "omicall-moi": "9.0.0"})
        self.su.download_zip = self.fake_zip
        code, out = self.out(["--skill", "omicall-moi"], {"OMI_SUBAGENT": ""})
        moi = self.tmp / "repo" / "omicall-moi"
        self.assertIn("omicall-moi: 0.1.0 -> 9.0.0", out)
        self.assertIn("SKILL.md ĐÃ THAY ĐỔI (omicall-moi)", out)
        self.assertIn("CALLED_SKILL=omicall-moi 9.0.0", out)
        self.assertEqual((moi / "references" / "credentials.md").read_text(encoding="utf-8"), "bản thật trên máy")
        baks = list((self.su.CACHE / "backup").iterdir())
        self.assertEqual([b.name.split("-zip-")[0] for b in baks], ["omicall-moi"])
        self.assertEqual((baks[0] / "VERSION").read_text(encoding="utf-8"), "0.1.0")
        self.assertFalse((self.tmp / "repo" / "omicall-them").exists(), "skill mới chỉ thêm khi có --link")
        self.assertFalse(list(self.su.CACHE.glob("dl-*")), "thư mục tải tạm phải được xoá")

    def test_copy_install_download_fails_keeps_current(self):
        self.copy_install({"omicall-a": "2.0.0"})
        def boom(dest):
            raise OSError("mất mạng")
        self.su.download_zip = boom
        code, out = self.out([], {"OMI_SUBAGENT": ""})
        self.assertIn("không tải được từ GitHub: mất mạng", out)
        self.assertTrue(out.strip().endswith("SKILL_VERSION=omicall-a 1.0.0"), out)

    def test_copy_install_up_to_date_no_download(self):
        self.copy_install({"omicall-a": "1.0.0"})
        self.su.download_zip = lambda dest: self.fail("không được tải khi không có bản mới")
        code, out = self.out([], {"OMI_SUBAGENT": ""})
        self.assertIn("đang ở bản mới nhất", out)

    def test_download_zip_rejects_bad_paths(self):
        import io
        import zipfile
        from unittest import mock
        for bad in ("omicall-skill-main/omicall-a/../../x", "/etc/x", "C:/x"):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr(bad, "x")
            resp = mock.MagicMock()
            resp.__enter__.return_value.read.return_value = buf.getvalue()
            with mock.patch.object(self.su.urllib.request, "urlopen", return_value=resp):
                with self.assertRaises(OSError):
                    self.su.download_zip(self.tmp / "dl")

    def test_prune_keeps_last_three(self):
        for i in range(5):
            (self.su.CACHE / "backup" / f"omicall-a-zip-2026120{i}").mkdir(parents=True)
        (self.su.CACHE / "backup" / "omicall-a-20261101").mkdir()  # backup của --link: không đụng
        self.su.prune_backups("omicall-a")
        left = sorted(p.name for p in (self.su.CACHE / "backup").iterdir())
        self.assertEqual(left, ["omicall-a-20261101", "omicall-a-zip-20261202", "omicall-a-zip-20261203",
                                "omicall-a-zip-20261204"])


if __name__ == "__main__":
    unittest.main()
