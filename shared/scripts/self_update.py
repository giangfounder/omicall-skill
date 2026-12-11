"""Cập nhật TOÀN BỘ bộ skill OMI (cả repo omicall-skill) trước khi dùng — gọi một skill là cập nhật mọi skill.

  python <thư mục skill>/scripts/self_update.py [--force] [--link] [--subagent] [--skill omicall-<tên> ...]

- `--skill <tên>` (lặp được): skill sắp được gọi (omicall-assistant giao việc cho skill con). Cùng lần kéo repo và mốc
  1 giờ như trên (một lần pull cập nhật mọi skill), thêm: báo đọc lại SKILL.md của skill đó nếu vừa đổi, bản chép tay
  thì so VERSION của skill đó với GitHub, và in `CALLED_SKILL=<tên> <phiên bản>` (kể cả khi bỏ qua) để ghi vào lời giao việc.

- Skill nằm trong bản git clone (cài theo README bằng junction/symlink): `git pull --ff-only` cả repo, báo mọi skill
  vừa đổi phiên bản và nhắc ĐỌC LẠI SKILL.md nếu file của skill đang gọi vừa đổi (nội dung agent đã nạp là bản cũ).
- Skill mới trong repo chưa có trong thư mục skill của agent (`~/.claude/skills`, `~/.agents/skills`, `~/.gemini/skills`,
  `~/.codex/skills`, thư mục chứa skill đang gọi): mặc định CHỈ BÁO. Chỉ tạo junction/symlink khi có `--link`
  (agent thêm cờ này sau khi user đồng ý). Đường dẫn trỏ vào thư mục không còn tồn tại: chỉ cảnh báo, không xoá.
- Skill chép tay (không phải git clone, kể cả máy không có git): so `VERSION` của skill đang gọi (và `--skill`) với
  GitHub; mới hơn thì tải bản zip nhánh main (không cần git) và thay MỌI skill chép tay cạnh nó có bản mới hơn: bản cũ
  chuyển sang `~/.cache/omicall-skill/backup/<skill>-zip-<giờ>` (giữ 3 bản gần nhất), `credentials.md`, `tok.txt`,
  `*.token` của máy được chép sang bản mới. Với `--link` (user đồng ý), máy có git: clone cả repo về `~/omicall-skill`
  (đã có thì pull), CHUYỂN thư mục chép tay sang backup (không xoá) rồi thay bằng junction/symlink vào bản clone;
  máy không có git: thêm cả skill mới trong zip chưa cài.
- Không cập nhật được (mất mạng, có sửa đổi chưa commit...): báo lý do, vẫn cho làm tiếp với bản hiện có.
- Mốc kiểm tra ghi sau MỌI lần thử (kể cả khi lỗi): trong 1 giờ sau đó mọi skill OMI bỏ qua, không gọi mạng
  (thêm `--force` để kiểm tra lại). Tránh mỗi lần nạp skill (kể cả từng subagent) lại chờ fetch (pull tối đa 30 giây).
- Chạy trong subagent: `--subagent` hoặc biến môi trường `OMI_SUBAGENT=1` → bỏ qua hẳn (không git, không mạng),
  chỉ in dòng SKILL_VERSION. Subagent vốn không cần chạy script này (khối "Chế độ subagent / hỏi đáp" trong SKILL.md).
Không sửa nội dung, không commit trong repo skill. Dòng cuối luôn là `SKILL_VERSION=<tên skill> <phiên bản>`.
`--help` chỉ in hướng dẫn (không gọi git hay mạng); tham số lạ -> exit 2; thư mục không có VERSION (ví dụ shared/) -> exit 2.
"""
import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

REPO = "https://github.com/giangfounder/omicall-skill"
RAW = "https://raw.githubusercontent.com/giangfounder/omicall-skill/main"
SKILL_DIR = Path(__file__).resolve().parent.parent
NAME = SKILL_DIR.name
CACHE = Path.home() / ".cache" / "omicall-skill"
STAMP = CACHE / "all.last"  # ngoài thư mục skill để không bẩn git; một dấu chung vì một lần pull cập nhật mọi skill
TTL = 3600
GIT_LOCAL = 5  # rev-parse/diff chạy cục bộ
GIT_PULL = 30  # pull qua mạng; chờ xấu nhất 5+5+30+5+5 = 50 giây (150 giây trước 11/2026)
CLONE_HOME = Path.home() / "omicall-skill"  # nơi tự clone khi skill đang là bản chép tay
PREFIX = "omicall-"
ZIP_URL = "https://codeload.github.com/giangfounder/omicall-skill/zip/refs/heads/main"  # bản chép tay, không cần git
ZIP_TIMEOUT = 30
ZIP_MAX = 50 * 2**20
LOCAL_FILES = {"credentials.md", "tok.txt"}  # file chỉ có trên máy, giữ lại khi thay bản chép tay


def run(args, timeout=60):
    try:
        p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)


def read_version(d):
    f = Path(d) / "VERSION"
    try:
        return f.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def version():
    return read_version(SKILL_DIR) or "chưa có"


def as_tuple(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except (ValueError, AttributeError):
        return (0,)


def remote_version(name=None):
    try:
        with urllib.request.urlopen(f"{RAW}/{name or NAME}/VERSION", timeout=8) as r:
            return r.read().decode("utf-8").strip()
    except Exception:
        return None


def recently_checked():
    try:
        return time.time() - STAMP.stat().st_mtime < TTL
    except OSError:
        return False


def mark_checked():
    try:
        STAMP.parent.mkdir(parents=True, exist_ok=True)
        STAMP.touch()
    except OSError:
        pass


def repo_skills(top):
    """{tên skill: phiên bản} của mọi thư mục omicall-* có VERSION trong repo."""
    out = {}
    try:
        for d in sorted(Path(top).iterdir()):
            if d.is_dir() and d.name.startswith(PREFIX):
                v = read_version(d)
                if v:
                    out[d.name] = v
    except OSError:
        pass
    return out


def version_changes(before, after):
    """Danh sách dòng mô tả skill đổi phiên bản, skill mới, skill bị bỏ khỏi repo."""
    lines = []
    for n in sorted(set(before) | set(after)):
        a, b = before.get(n), after.get(n)
        if a and b and a != b:
            lines.append(f"  {n}: {a} -> {b}")
        elif b and not a:
            lines.append(f"  {n}: mới ({b})")
        elif a and not b:
            lines.append(f"  {n}: đã bỏ khỏi repo")
    return lines


def _real(p):
    try:
        return Path(os.path.realpath(p))
    except OSError:
        return Path(p)


def _inside(p, top):
    try:
        _real(p).relative_to(_real(top))
        return True
    except ValueError:
        return False


def is_link(p):
    """Junction (Windows) hoặc symlink."""
    p = Path(p)
    if p.is_symlink():
        return True
    # Python < 3.12 không có os.path.isjunction: thư mục thật thì đường thật = đường thật của cha + tên
    return p.exists() and _real(p) != _real(p.parent) / p.name


def make_link(dst, src):
    dst, src = Path(dst), Path(src)
    if os.name == "nt":
        code, out, err = run(["cmd", "/c", "mklink", "/J", str(dst), str(src)], 30)
        return code == 0, err or out
    try:
        os.symlink(src, dst, target_is_directory=True)
        return True, ""
    except OSError as e:
        return False, str(e)


def agent_dirs(top, extra=()):
    """Thư mục skill của agent đang có ít nhất một skill omicall-* trỏ vào bản clone `top` (bỏ trùng theo đường thật)."""
    cands = [Path.home() / ".claude" / "skills", Path.home() / ".agents" / "skills",
             Path.home() / ".gemini" / "skills", Path.home() / ".codex" / "skills", *map(Path, extra)]
    seen, out = set(), []
    for d in cands:
        if not d.is_dir():
            continue
        key = str(_real(d)).lower()
        if key in seen:
            continue
        try:
            entries = [e for e in d.iterdir() if e.name.startswith(PREFIX)]
        except OSError:
            continue
        if any(_inside(e, top) for e in entries if e.exists()):
            seen.add(key)
            out.append(d)
    return out


def link_skills(top, dirs):
    """Tạo junction/symlink cho skill trong repo chưa có ở thư mục agent; trả (đã thêm, cảnh báo)."""
    added, warns = [], []
    names = repo_skills(top)
    for d in dirs:
        for n in names:
            dst = Path(d) / n
            if dst.exists() or dst.is_symlink():
                continue
            ok, err = make_link(dst, Path(top) / n)
            if ok:
                added.append(f"{dst}")
            else:
                warns.append(f"không tạo được đường dẫn {dst}: {err}")
        try:
            for e in Path(d).iterdir():
                if e.name.startswith(PREFIX) and not e.exists():
                    warns.append(f"{e} trỏ vào thư mục không còn tồn tại (skill đã bỏ hoặc đổi tên) — tự xoá đường dẫn này nếu không dùng")
        except OSError:
            pass
    return added, warns


def replace_copies(top, d):
    """Thư mục chép tay omicall-* trong `d` có bản tương ứng trong repo: chuyển sang backup rồi tạo đường dẫn."""
    done, warns = [], []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for n in repo_skills(top):
        dst = Path(d) / n
        if not dst.is_dir() or is_link(dst) or _inside(dst, top):
            continue
        bak = CACHE / "backup" / f"{n}-{stamp}"
        try:
            bak.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(bak))
        except OSError as e:
            warns.append(f"không chuyển được {dst} sang backup ({e}); giữ bản chép tay")
            continue
        ok, err = make_link(dst, Path(top) / n)
        if ok:
            done.append(f"{dst} (bản cũ: {bak})")
        else:
            try:
                shutil.move(str(bak), str(dst))
            except OSError:
                pass
            warns.append(f"không tạo được đường dẫn {dst}: {err}; đã trả lại bản chép tay")
    return done, warns


def pull(top):
    before_head = run(["git", "-C", str(top), "rev-parse", "HEAD"], GIT_LOCAL)[1]
    before = repo_skills(top)
    code, out, err = run(["git", "-C", str(top), "pull", "--ff-only", "--quiet"], GIT_PULL)
    after_head = run(["git", "-C", str(top), "rev-parse", "HEAD"], GIT_LOCAL)[1]
    changed = []
    if code == 0 and before_head != after_head:
        changed = run(["git", "-C", str(top), "diff", "--name-only", before_head, after_head], GIT_LOCAL)[1].splitlines()
    return code, err or out, before, repo_skills(top), changed


def report(before, after, changed, top, called=()):
    lines = version_changes(before, after)
    if lines:
        print("ĐÃ CẬP NHẬT bộ skill OMI:")
        print("\n".join(lines))
        print(f"Xem thay đổi: {Path(top) / 'CHANGELOG.md'}")
    elif changed:
        print(f"Đã kéo bản mới của repo ({len(changed)} file đổi, không skill nào đổi phiên bản).")
    else:
        print(f"Bộ skill OMI đang ở bản mới nhất ({NAME} {after.get(NAME, version())}).")
    for n in [NAME, *called]:
        if f"{n}/SKILL.md" in changed:
            print(f"SKILL.md ĐÃ THAY ĐỔI ({n}): đọc lại {Path(top) / n / 'SKILL.md'} từ đĩa trước khi làm tiếp (bản đã nạp là bản cũ).")
    mine = [c for c in changed if c.startswith(NAME + "/") and ("/references/" in c or "/scripts/" in c)]
    if mine:
        print("File tham chiếu/script của skill này đổi: " + ", ".join(mine))


def report_links(added, warns):
    if added:
        print("ĐÃ THÊM SKILL vào thư mục của agent (mở phiên mới để dùng):")
        print("\n".join("  " + a for a in added))
    for w in warns:
        print("CẢNH BÁO: " + w)


def pending_links(top, dirs):
    """Đường dẫn skill mới sẽ tạo nếu có --link (không ghi gì)."""
    names = repo_skills(top)
    return [str(Path(d) / n) for d in dirs for n in names if not ((Path(d) / n).exists() or (Path(d) / n).is_symlink())]


def update_clone(top, link=False, called=()):
    code, msg, before, after, changed = pull(top)
    if code != 0:
        print(f"KHÔNG CẬP NHẬT ĐƯỢC bộ skill OMI (đang dùng {NAME} {version()}): {msg}")
        print("Báo user lý do (mất mạng, sửa đổi chưa commit trong repo skill, nhánh lệch...) rồi làm tiếp với bản hiện có."
              " Không tự sửa/xoá/commit trong thư mục skill.")
    else:
        report(before, after, changed, top, called)
    # skill còn thiếu (kể cả khi pull lỗi: repo có thể đã có skill mới từ lần pull trước)
    dirs = agent_dirs(top)
    if link:
        report_links(*link_skills(top, dirs))
    else:
        todo = pending_links(top, dirs)
        if todo:
            print("CÓ SKILL MỚI chưa nối vào thư mục của agent (chưa tạo gì):")
            print("\n".join("  " + x for x in todo))
            print("Hỏi user; đồng ý thì chạy lại với --force --link (tạo junction/symlink), rồi mở phiên mới.")
    return code == 0


def adopt_copy():
    """Skill chép tay: clone (hoặc pull) cả repo vào CLONE_HOME rồi thay bản chép tay bằng đường dẫn."""
    if run(["git", "--version"], 15)[0] != 0:
        return None  # không có git -> để nhánh báo phiên bản xử lý
    if (CLONE_HOME / ".git").exists():
        top = CLONE_HOME
        code, msg, before, after, changed = pull(top)
        if code != 0:
            print(f"KHÔNG CẬP NHẬT ĐƯỢC bản clone {top}: {msg}. Làm tiếp với bản hiện có.")
            return False
        report(before, after, changed, top)
    elif CLONE_HOME.exists():
        print(f"{CLONE_HOME} đã có nhưng không phải git clone — không đụng tới. Báo user tự cài theo README ({REPO}).")
        return False
    else:
        code, out, err = run(["git", "clone", "--quiet", REPO + ".git", str(CLONE_HOME)], 300)
        if code != 0:
            print(f"KHÔNG CLONE ĐƯỢC {REPO}: {err or out}. Làm tiếp với bản chép tay hiện có.")
            return False
        print(f"Đã tải toàn bộ bộ skill OMI về {CLONE_HOME}.")
    old = version()
    d = SKILL_DIR.parent
    done, warns = replace_copies(CLONE_HOME, d)
    added, warns2 = link_skills(CLONE_HOME, agent_dirs(CLONE_HOME, extra=[d]))
    if done:
        print("ĐÃ CHUYỂN skill chép tay sang bản git clone (tự cập nhật từ nay):")
        print("\n".join("  " + x for x in done))
    report_links(added, warns + warns2)
    new = read_version(CLONE_HOME / NAME)
    if new and new != old:
        print(f"{NAME}: {old} -> {new}. SKILL.md ĐÃ THAY ĐỔI: đọc lại {d / NAME / 'SKILL.md'} từ đĩa trước khi làm tiếp.")
    return True


def download_zip(dest):
    """Tải bản zip nhánh main (không cần git), giải nén riêng các thư mục omicall-* vào `dest`; trả thư mục gốc."""
    with urllib.request.urlopen(ZIP_URL, timeout=ZIP_TIMEOUT) as r:
        data = r.read(ZIP_MAX + 1)
    if len(data) > ZIP_MAX:
        raise OSError(f"bản zip lớn hơn {ZIP_MAX // 2**20} MB")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for m in z.infolist():
            parts = Path(m.filename).parts
            if m.filename.startswith(("/", "\\")) or ".." in parts or ":" in m.filename:
                raise OSError(f"đường dẫn lạ trong zip: {m.filename}")
            if len(parts) > 1 and parts[1].startswith(PREFIX):
                z.extract(m, dest)
    roots = [p for p in Path(dest).iterdir() if p.is_dir()]
    if len(roots) != 1:
        raise OSError("bản zip không đúng cấu trúc repo")
    return roots[0]


def keep_local(old, new):
    """Chép file chỉ có trên máy (credentials.md thật, token) từ bản cũ sang bản mới."""
    for f in old.rglob("*"):
        if f.is_file() and (f.name in LOCAL_FILES or f.suffix == ".token"):
            t = new / f.relative_to(old)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)


def prune_backups(n, keep=3):
    try:
        olds = sorted(p for p in (CACHE / "backup").iterdir() if p.name.startswith(f"{n}-zip-"))
    except OSError:
        return
    for p in olds[:-keep]:
        shutil.rmtree(p, ignore_errors=True)


def replace_from_zip(top, d, add_new=False):
    """Thay thư mục chép tay omicall-* trong `d` bằng bản trong `top` khi bản đó mới hơn; bản cũ chuyển sang backup.
    Trả (trước, sau, đã thêm, cảnh báo, skill có SKILL.md đổi)."""
    before, after, added, warns, md = {}, {}, [], [], []
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for n, v in repo_skills(top).items():
        dst = Path(d) / n
        if not dst.exists():
            if add_new:
                try:
                    shutil.move(str(Path(top) / n), str(dst))
                    added.append(str(dst))
                except OSError as e:
                    warns.append(f"không thêm được {dst}: {e}")
            continue
        old = read_version(dst)
        if not dst.is_dir() or is_link(dst) or (old and as_tuple(v) <= as_tuple(old)):
            continue
        bak = CACHE / "backup" / f"{n}-zip-{stamp}"
        try:
            bak.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(bak))
        except OSError as e:
            if not dst.exists() and bak.exists():
                shutil.move(str(bak), str(dst))
            warns.append(f"không thay được {dst} ({e}); giữ bản {old}")
            continue
        try:
            shutil.move(str(Path(top) / n), str(dst))
            keep_local(bak, dst)
        except OSError as e:
            shutil.rmtree(dst, ignore_errors=True)
            shutil.move(str(bak), str(dst))
            warns.append(f"không chép được bản mới vào {dst} ({e}); đã trả lại bản {old}")
            continue
        before[n], after[n] = old or "chưa có", v
        try:
            if (bak / "SKILL.md").read_bytes() != (dst / "SKILL.md").read_bytes():
                md.append(n)
        except OSError:
            md.append(n)
        prune_backups(n)
    return before, after, added, warns, md


def update_from_zip(called, add_new=False):
    """Bản chép tay (máy không có git hoặc chưa --link): so VERSION với GitHub, mới hơn thì tải zip và thay."""
    d = SKILL_DIR.parent
    names = [NAME, *called]
    local = {n: read_version(d / n) for n in names}
    remote = {n: remote_version(n) for n in names if local[n]}
    newer = [n for n, r in remote.items() if r and as_tuple(r) > as_tuple(local[n])]
    if not newer:
        r, old = remote.get(NAME), local[NAME]
        if r is None:
            print(f"Không kiểm tra được bản mới (không tải được VERSION từ GitHub). Đang dùng {NAME} {old}.")
        elif as_tuple(r) < as_tuple(old):
            print(f"{NAME} trên máy ({old}) mới hơn GitHub ({r}) — bản gốc đang chỉnh, chưa đẩy lên.")
        else:
            print(f"{NAME} đang ở bản mới nhất: {old}")
        return
    tmp = CACHE / f"dl-{os.getpid()}"
    try:
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        before, after, added, warns, md = replace_from_zip(download_zip(tmp), d, add_new)
    except Exception as e:  # mạng, zip hỏng, quyền ghi: không chặn việc chính
        print(f"CÓ BẢN MỚI ({', '.join(f'{n} {remote[n]}' for n in newer)}) nhưng không tải được từ GitHub: {e}."
              " Báo user lý do rồi làm tiếp với bản hiện có.")
        return
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if after:
        print("ĐÃ CẬP NHẬT bộ skill OMI (tải zip từ GitHub, bản cũ ở " f"{CACHE / 'backup'}):")
        print("\n".join(version_changes(before, after)))
    for n in md:
        if n in names:
            print(f"SKILL.md ĐÃ THAY ĐỔI ({n}): đọc lại {d / n / 'SKILL.md'} từ đĩa trước khi làm tiếp (bản đã nạp là bản cũ).")
    report_links(added, warns)


def print_called(called):
    """Dòng CALLED_SKILL cho skill sắp gọi (ở thư mục cạnh skill này: repo clone hoặc thư mục skill của agent)."""
    for n in called:
        v = read_version(SKILL_DIR.parent / n)
        if v:
            print(f"CALLED_SKILL={n} {v}")
        else:
            print(f"CHƯA CÀI {n} cạnh {SKILL_DIR.parent}: hỏi user, đồng ý thì chạy lại với --force --link rồi mở phiên mới.")


def skill_name(s):
    # tên đi vào đường dẫn và URL GitHub: chỉ nhận omicall-<chữ thường, số, gạch ngang>
    if not re.fullmatch(r"omicall-[a-z0-9-]+", s):
        raise argparse.ArgumentTypeError(f"tên skill không hợp lệ: {s!r} (cần dạng omicall-<tên>)")
    return s


def main(argv=None):
    for s in (sys.stdout, sys.stderr):  # console cp1252 (Windows): print có dấu không được văng lỗi sau khi đã pull
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="kiểm tra lại dù vừa kiểm trong 1 giờ")
    ap.add_argument("--link", action="store_true",
                    help="user đã đồng ý: tạo junction/symlink cho skill mới, thay bản chép tay bằng bản clone")
    ap.add_argument("--subagent", action="store_true", help="đang chạy trong subagent: bỏ qua, không git/mạng")
    ap.add_argument("--skill", action="append", default=[], type=skill_name, metavar="omicall-<tên>",
                    help="skill sắp được gọi (lặp được): báo đọc lại SKILL.md, so phiên bản, in CALLED_SKILL")
    a = ap.parse_args(argv)  # --help -> in hướng dẫn, exit 0; tham số lạ -> exit 2 (không gọi git hay mạng)
    called = [n for n in dict.fromkeys(a.skill) if n != NAME]
    if not (SKILL_DIR / "VERSION").is_file():
        print(f"DỪNG: {SKILL_DIR} không có file VERSION — không phải thư mục skill (ví dụ shared/ là nguồn dùng chung). "
              "Chạy bản trong thư mục skill: <thư mục skill>/scripts/self_update.py")
        return 2
    if a.subagent or os.environ.get("OMI_SUBAGENT") == "1":
        print("Chế độ subagent: bỏ qua cập nhật skill (không git, không mạng).")
        print_called(called)
        print(f"SKILL_VERSION={NAME} {version()}")
        return 0
    if not a.force and recently_checked():
        print(f"Bộ skill OMI đã kiểm tra cập nhật lúc {time.strftime('%H:%M', time.localtime(STAMP.stat().st_mtime))} (dưới 1 giờ) — bỏ qua.")
        print_called(called)
        print(f"SKILL_VERSION={NAME} {version()}")
        return
    mark_checked()  # ghi mốc TRƯỚC khi pull: phiên khác nạp skill trong lúc này không pull chồng; lỗi cũng không thử lại trong 1 giờ
    code, top, _ = run(["git", "-C", str(SKILL_DIR), "rev-parse", "--show-toplevel"], GIT_LOCAL)
    if code == 0 and top:
        update_clone(Path(top), link=a.link, called=called)
    else:
        ok = adopt_copy() if a.link else None
        if ok is None:
            update_from_zip(called, add_new=a.link)
            if not a.link:
                print("Skill đang là bản chép tay (tự cập nhật bằng bản zip từ GitHub). Máy có git và muốn chuyển sang "
                      "git clone: hỏi user, đồng ý thì chạy lại với --force --link (clone repo về ~/omicall-skill, "
                      "chuyển bản chép tay sang backup, tạo đường dẫn).")
    final = read_version(SKILL_DIR) or read_version(SKILL_DIR.parent / NAME) or "chưa có"
    print_called(called)
    print(f"SKILL_VERSION={NAME} {final}")


if __name__ == "__main__":
    sys.exit(main())
