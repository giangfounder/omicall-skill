"""omi-mcp.md chỉ được sắp lại và bổ sung, không mất ý.

So với bản chụp trước khi sửa (fixtures/omi-mcp.baseline.md): mọi dòng không rỗng phải còn nguyên văn trong tập
omi-mcp.md (lõi) + omi-mcp-extra.md (chỉ dẫn cho skill điều phối) + omi-mcp-tools.md (bảng công cụ, tiết kiệm token,
danh mục) + README.md (cài MCP cho client khác), trừ các dòng ghi trong CHANGED (mỗi dòng ghi lý do và các cụm ý bắt
buộc còn trong bản mới).
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
NEW = ROOT / "shared" / "references" / "omi-mcp.md"
EXTRA = ROOT / "shared" / "references" / "omi-mcp-extra.md"  # chỉ dẫn cho skill điều phối (assistant)
TOOLS = ROOT / "shared" / "references" / "omi-mcp-tools.md"  # mục 3-5 cũ: công cụ theo bước, tiết kiệm token, danh mục
README = ROOT / "README.md"  # phụ lục A cũ: cài MCP cho client khác (cấu hình không chứa mật khẩu)
LOGIN = ROOT / "shared" / "references" / "omi-login.md"  # mục 2a, 2 (11/2026): chỉ đọc khi need=setup/blocked/nghi sai tenant
UI = ROOT / "shared" / "references" / "ui-recipes.md"  # mục 4b, 4c cũ (11/2026)
BASE = HERE / "fixtures" / "omi-mcp.baseline.md"
BASE2 = HERE / "fixtures" / "omi-mcp.2026-11.md"  # bản 163ff72, trước khi tách lõi ~7 KB
sys.path.insert(0, str(ROOT / "tools"))
import sync_shared  # noqa: E402

CORE_MAX = 7400  # byte; lõi omi-mcp.md nạp ở mọi skill (7000 trước 12/2026, thêm lỗi domain vừa đăng nhập; 21,5 KB trước đợt 3; 15,3 KB trước 11/2026)
NO_PW = ["không chứa mật khẩu"]

# dòng baseline được phép đổi -> (lý do, cụm phải còn ở đâu đó trong bản mới)
CHANGED = {
    3: ("nguồn chung ở shared/ + tools/sync_shared.py; dùng cho mọi skill (7 skill chuyên trách + assistant)",
        ["File dùng chung cho mọi skill OMI", "7 skill chuyên trách", "sync_shared.py"]),
    9: ("§1 chuyển xuống Phụ lục A, rồi sang README", ["Cài MCP cho client khác"]),
    11: ("agent không cầm mật khẩu: user tự chạy lệnh soạn sẵn", ["agent phải tự kiểm tra MCP OMI", "không cầm mật khẩu"]),
    14: ("mật khẩu vào kho bí mật qua form setup --ui",
         ["Không in lại mật khẩu/token", "không ghi chúng vào repo hay file tạm", "kho bí mật"]),
    19: ("cột lệnh: user tự chạy", ["Lệnh user tự chạy"]),
    21: ("lệnh server omi_login.py serve, không mật khẩu", ["codex mcp add OMICall-<domain>", "codex mcp list"]),
    22: ("lệnh server omi_login.py serve, không mật khẩu", ["claude mcp add OMICall-<domain> --scope user", "claude mcp list"]),
    23: ("lệnh server omi_login.py serve, không mật khẩu", ["gemini mcp add --scope user --transport stdio", "gemini mcp list"]),
    24: ("lệnh server omi_login.py serve, không mật khẩu", ["opencode mcp add OMICall-<domain> --global", "opencode mcp list"]),
    39: ("JSON mẫu: lệnh python omi_login.py serve", ['"command": "python"']),
    40: ("JSON mẫu: lệnh python omi_login.py serve", ['"serve", "--domain", "<domain>"']),
    41: ("JSON mẫu không còn khối env mật khẩu", NO_PW),
    42: ("JSON mẫu không còn khối env mật khẩu", NO_PW),
    43: ("JSON mẫu không còn khối env mật khẩu", NO_PW),
    44: ("JSON mẫu không còn khối env mật khẩu", NO_PW),
    45: ("JSON mẫu không còn khối env mật khẩu", NO_PW),
    51: ("VS Code/OpenCode: lệnh python omi_login.py serve", ["VS Code dùng khóa gốc `servers`", "OpenCode v2 dùng `mcp.servers`"]),
    64: ("file phiên tách theo phiên Claude Code và theo server (omicall-mcp ghi đè tenant từ session.json, 11/2026)",
         ["**Token cho API mà MCP không có**", "omi_session.py", "sessions/<CLAUDE_CODE_SESSION_ID>",
          "servers/<domain>", "Không in token ra hội thoại"]),
    65: ("không đọc cookie/token trong trang (C5), theo bảng quyết định token",
         ["Phương án dự phòng", "đăng nhập **một lần**", "Agent không tự gõ mật khẩu vào form hay API đăng nhập",
          "không đọc cookie hay token trong trang", "mở lại phiên"]),
    66: ("401 của script/API → omi_login.py login; công cụ MCP hết phiên → login_omicall_mcp",
         ["gọi lại `login_*_mcp`", "omi_login.py login --domain <domain>"]),
    147: ("401 của script/API → omi_login.py login; công cụ MCP hết phiên → login_omicall_mcp",
          ["gọi lại `login_*_mcp`", "omi_login.py login --domain <domain>"]),
    120: ("file chép sang mọi skill: đường dẫn script tóm tắt theo từng skill, không chỉ omiflow",
          ["**Không đổ JSON lớn vào hội thoại**", "flow_outline.py", "script_outline.py", "bot_outline.py",
           "hoặc chỉ in trường cần thiết"]),
    126: ("§5 chuyển xuống Phụ lục B (nay ở omi-mcp-tools.md)", ["Phụ lục B — Danh mục công cụ theo nhóm và module cần bật"]),
    # omicall-mcp 1.4.0 (18/11/2026): 101 công cụ, bỏ nhóm công cụ tạo/chuyển/webhook, thêm aiconfig và omiflow
    5: ("bản 1.4.0, 101 công cụ; MCP đọc được bot/kịch bản/flow nhưng vẫn không dựng",
        ["bản 1.4.x 18/11/2026 có 101 công cụ trong 11 nhóm", "phần dựng vẫn gọi API `chatbot-gateway` hoặc `campaign-v1`"]),  # 12/2026: thêm 1.6.0
    13: ("bản tối thiểu 1.4.x (OmiCall) hoặc 1.5.x (CX Hub)", ["phiên bản trả về là `1.4.x` hoặc mới hơn thì dùng luôn"]),
    # cxhub-mcp 1.5 (08/12/2026) kế nhiệm omicall-mcp: đổi tên gói, biến CXHUB_*, login_cxhub_mcp
    1: ("tiêu đề: gói cxhub-mcp", ["# MCP OMI (`omicall-mcp`; đại lý: `cxhub-mcp`)"]),
    7: ("nguồn npm cxhub-mcp", ["https://www.npmjs.com/package/cxhub-mcp", "https://www.npmjs.com/package/omicall-mcp"]),
    15: ("npx -y cxhub-mcp", ["Dùng `npx -y omicall-mcp` (đại lý: `npx -y cxhub-mcp`) để gói được tải tự động"]),
    53: ("biến CXHUB_*", ["`CXHUB_TENANT_ID`", "`CXHUB_API_KEY`"]),
    54: ("xác minh bằng get_current_account / login_cxhub_mcp", ["`get_version`/`login_omicall_mcp`"]),
    62: ("login_cxhub_mcp, đăng nhập tự động", ["(tham số `domain`, `tenant_id` đều tuỳ chọn", "`select_tenant(tenant_id)`"]),
    73: ("login_cxhub_mcp + get_current_account", ["`login_omicall_mcp` (CX Hub: `login_cxhub_mcp`, tự gọi ở công cụ đầu tiên), `select_tenant`, `logout`"]),
    144: ("npx cxhub-mcp@latest", ["rồi chạy `npx omicall-mcp@latest` (đại lý: `cxhub-mcp@latest`)."]),
    75: ("1.4.0: list_agents gọn, không còn contact_id (✔ 18/11/2026)", ["`agent_id` ở `get_agent`", "| `list_agents`, `get_agent` |"]),
    87: ("tham số theo schema 1.4.0", ["`update_hotline(hotline_id, inbound_script_id)`", "**chỉ khi user đồng ý**"]),
    89: ("nội dung get_call_detail theo mô tả công cụ 1.4.0", ["`search_calls`, `get_call_detail(transaction_id)`"]),
    90: ("giới hạn theo schema 1.4.0, có tính phí", ["`text_to_speech(text ≤300 ký tự, speaker_id, speed 0.8–1.2)`"]),
    107: ("1.4.0: list_agents không còn contact_id", ["| Người nhận `PUSH_NOTIFICATION`, `ASSIGN_TICKET_REPORTER` |", "`get_agent`"]),
    101: ("1.4.0 bỏ transfer_conversation", ["`set_conversation_bot`", "flow chuyển nhân viên"]),
    114: ("mục 2 cũ nay là bảng quyết định token ở omi-mcp.md", ["### Chưa có trong MCP → gọi API trực tiếp bằng token"]),
    115: ("1.4.0 đọc được bot/kịch bản/flow; dựng và lưu vẫn qua API",
          ["`chatbot-gateway …/callbot/script/*`", "`campaign-v1 …/omi_v2/campaign/*`", "`tenant-v1 …/attribute/get_all`",
           "`…/sale_allocation/search`", "template ZNS"]),
    131: ("thêm get_version và khoá toolset", ["| Auth · `auth` (luôn nạp) | — |", "`get_version`"]),
    132: ("1.4.0 bỏ create_group/ivr/script, sửa thành viên nhóm, generate_tts_audio",
          ["| Tổng đài (Call Center) · `callcenter` | `switchboard` |", "`list_groups`/`update_group`/`delete_group`",
           "`list_audio`/`delete_audio`"]),
    133: ("thêm khoá toolset; 1.6.0 (08/12/2026) bỏ nhóm autocall", ["| Gọi tự động · `autocall` | — | **Đã bỏ từ 1.6.0**"]),
    91: ("MCP 1.6.0 bỏ autocall_by_phone", ["MCP không còn (bỏ từ 1.6.0): OMIFlow Marketing `AUTOCALL`"]),
    134: ("1.4.0 bỏ transfer_tickets", ["| Phiếu ghi · `ticket` | `ticket` |", "`ticket_statistics`"]),
    135: ("1.4.0 bỏ transfer_conversation", ["| Đa kênh · `multichannel` |", "`mark_conversation_read`"]),
    136: ("thêm khoá toolset", ["| Nhân viên, thông báo · `agent` | — | `list_agents`"]),
    137: ("1.4.0 bỏ register_webhook/destroy_webhook", ["| Webhook · `webhook` | — | `list_webhooks`"]),
    138: ("1.4.0 bỏ register_stt_webhook", ["| AI · `ai` | `ai` | `text_to_speech` (4 giọng tiếng Việt"]),
    139: ("module customer; thêm update/count/filter options",
          ["| Khách hàng · `contact` | `customer` |", "`count_contacts`", "`update_contact`"]),
    141: ("công cụ ghi theo 1.4.0 (không còn tạo IVR/nhóm/webhook; thêm bật/tắt, tạm dừng)",
          ["**Công cụ ghi**", "chỉ chạy khi user đồng ý từng việc", "vẫn gom một lần mỗi phiên (mục 4)"]),
}

# dòng của BASE2 (163ff72) được phép đổi khi tách lõi -> (lý do, cụm phải còn trong bản mới)
CHANGED2 = {
    31: ("host tenant .omicrm.com/.io đọc bằng tabs_context; user đăng nhập nhầm trang web thay vì form cục bộ (12/2026)",
         ["6. **Form cục bộ chỉ cất token cho script/API, không đăng nhập trang web**", "`https://<host tenant>/<đường dẫn>`",
          "điền vào form ở địa chỉ 127.0.0.1 vừa mở"]),
    5: ("trỏ mục 2a sang omi-login.md", ["Dự phòng: `setup` không `--ui` trong terminal của user (ô nhập ẩn).",
                                          "`omi-login.md` mục 2a"]),
    8: ("danh sách CẤM chuyển sang parallel-brief.md", ["sổ chung, mẫu giao việc: `parallel.md` mục 5",
                                                         "danh sách CẤM: `parallel-brief.md`"]),
    9: ("4b chuyển sang ui-recipes.md mục 5", ["**Đọc cấu hình tenant: API trước, ảnh chụp sau cùng** — mục 4a.",
                                                "`ui-recipes.md` mục 5"]),
    15: ("file phiên ở omi-login.md mục 2 ý 3", ["`omi-login.md` mục 2 ý 3", "| agent (thông tin đăng nhập do user cất"]),
    55: ("tiêu đề 4b thành đoạn in đậm ở ui-recipes.md mục 5", ["**Ghi lại tri thức học bằng giao diện**"]),
    58: ("tiêu đề 4c thành đoạn ở ui-recipes.md mục 1", ["chuyển từ `omi-mcp.md` mục 4c cũ"]),
    59: ("câu tự trỏ: ui-recipes.md chính là nguồn", ["## 1. Giao thức (BẮT BUỘC, theo thứ tự)", "Thêm hai điều"]),
    48: ("thêm cờ --max-age của hai script khảo sát", ["3. **Script đọc bằng API**", "Một lệnh thay cho hàng chục lần mở trang."]),
    61: ("node-catalog.md mục 6 tách thành node-editor-get.md", ["2. **Dựng ít nút nhất có thể trên UI**",
                                                                  "`omicall-omiflow/references/node-editor-get.md`"]),
    67: ("trỏ mục 2a, 2 sang omi-login.md", ["(`omi-login.md` mục 2a)", "(`omi-login.md` mục 2)"]),
    4: ("bản tối thiểu: OmiCall 1.4.x hoặc CX Hub 1.5.x (đại lý), 12/2026", ["OmiCall 1.4.x+ hoặc CX Hub 1.5.x", "`route=api` thì đi đường API."]),
    1: ("tiêu đề: gói cxhub-mcp", ["# MCP OMI (`omicall-mcp`; đại lý: `cxhub-mcp`)"]),
    7: ("login_cxhub_mcp", ["- **Công cụ MCP báo hết phiên**: gọi lại `login_*_mcp`."]),
    27: ("serve chạy npx -y cxhub-mcp", ["`npx -y cxhub-mcp` (biến `CXHUB_*`", "Server cũ cùng tên (mật khẩu trong `env`) bị thay."]),
    34: ("login_cxhub_mcp, đăng nhập tự động", ["(tham số `domain`, `tenant_id` đều tuỳ chọn", "`get_current_account`"]),
    36: ("file phiên .cxhub-mcp/session-<bindKey>.json, chọn theo claim domain",
         ["**Token cho API mà MCP không có**", "sessions/<CLAUDE_CODE_SESSION_ID>", "servers/<domain>",
          ".cxhub-mcp/session-<bindKey>.json", "Không in token ra hội thoại"]),
    38: ("login_cxhub_mcp", ["gọi lại `login_*_mcp`.", "omi_login.py login --domain <domain>"]),
    64: ("npx cxhub-mcp@latest", ["rồi chạy `npx omicall-mcp@latest` (đại lý: `cxhub-mcp@latest`)."]),
    49: ("1.4.0 sửa lỗi 404 của công cụ tổng đài; mọi công cụ trả http_500 thì đăng nhập lại (✔ 18/11/2026)",
         ["4. **MCP OMI** (`get_service_package`, `list_agents`, `search_*`…).", "`http_500` → `login_*_mcp` rồi thử lại"]),
    39: ("1.4.0: list_agents gọn, không còn tenant_id → kiểm tenant bằng login_omicall_mcp hoặc get_agent",
         ["6. **Tên server MCP không bảo đảm đúng tenant**", "`Tenant: <id>`", "`tenant_id` trong `get_agent`"]),
}


def lines(p):
    return p.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")


class TestOmiMcp(unittest.TestCase):
    def setUp(self):
        self.core = lines(NEW)
        self.new = self.core + lines(EXTRA) + lines(TOOLS) + lines(README) + lines(LOGIN) + lines(UI)
        self.text = "\n".join(self.new)

    def test_no_line_lost(self):
        newset = set(self.new)
        lost = [(i, l) for i, l in enumerate(lines(BASE), 1) if l.strip() and l not in newset and i not in CHANGED]
        self.assertEqual(lost, [], "dòng baseline bị mất: %r" % lost[:5])

    def test_no_line_lost_since_core_split(self):
        newset = set(self.new)
        lost = [(i, l) for i, l in enumerate(lines(BASE2), 1) if l.strip() and l not in newset and i not in CHANGED2]
        self.assertEqual(lost, [], "dòng bản 163ff72 bị mất: %r" % lost[:5])
        for i, (why, phrases) in CHANGED2.items():
            for ph in phrases:
                self.assertIn(ph, self.text, "dòng %d (%s): thiếu cụm %r" % (i, why, ph))
        moved = self.core + lines(LOGIN) + lines(UI)
        self.assertGreaterEqual(sum(l.count("✔") for l in moved), sum(l.count("✔") for l in lines(BASE2)))

    def test_changed_lines_keep_meaning(self):
        for i, (why, phrases) in CHANGED.items():
            for ph in phrases:
                self.assertIn(ph, self.text, "dòng %d (%s): thiếu cụm %r" % (i, why, ph))

    def test_header_blocks(self):
        self.assertTrue(any("Đọc nhanh" in l for l in self.core[:15]))
        start = next(i for i, l in enumerate(self.core) if l.startswith("## Đọc nhanh"))
        end = next(i for i in range(start + 1, len(self.core)) if self.core[i].startswith("## "))
        self.assertLessEqual(len([l for l in self.core[start:end] if l.strip()]), 10)
        core = "\n".join(self.core)
        for h in ("## 4a.", "## 6. Xử lý lỗi"):
            self.assertIn(h, core, "mục được skill khác trỏ tới phải còn trong lõi")
        login = LOGIN.read_text(encoding="utf-8")
        for h in ("## 2a.", "## 2. Đăng nhập bằng MCP"):
            self.assertIn(h, login, "mục đăng nhập ở omi-login.md")
        self.assertIn("không nhận qua chat", core)  # quy tắc mật khẩu phải còn trong lõi
        self.assertIn("`tenant_id`", core)
        self.assertIn("## 7. Dựng nhiều artefact", self.text)
        self.assertIn("## 8. Mẫu giao việc cho subagent", self.text)
        self.assertIn("Bảng quyết định token", core)
        self.assertLessEqual(len(NEW.read_bytes()), CORE_MAX)

    def test_no_plain_password_and_syntax(self):
        readme = README.read_text(encoding="utf-8")
        self.assertNotRegex(self.text, r"OMICALL_PASSWORD=<")
        self.assertNotIn('"OMICALL_PASSWORD"', self.text)
        self.assertIn("npx -y cxhub-mcp", "\n".join(self.core + lines(LOGIN)))
        self.assertIn("npx -y cxhub-mcp", readme)
        self.assertNotRegex(self.text, r"CXHUB_PASSWORD=<")
        self.assertIn("OMICall-<domain>", readme)
        self.assertIn("omi_login.py serve --domain <domain>", readme)
        self.assertIn("setup --ui", readme)
        self.assertNotRegex(self.text, r"(?<!\d)[34] skill")
        head = "\n".join(self.core)
        self.assertNotIn("cookie", head.replace("Không đọc cookie hay token trong trang", ""))

    def test_401_rule_unified(self):
        core = "\n".join(self.core)
        self.assertIn("script/API gặp 401", core)
        self.assertIn("Công cụ MCP báo hết phiên", core)

    def test_identical_in_skills(self):
        for rel in ("references/omi-mcp.md", "references/omi-mcp-tools.md", "references/omi-mcp-extra.md",
                    "references/omi-login.md"):
            src = (ROOT / "shared" / rel).read_bytes()
            for s in sync_shared.MAP[rel]:
                self.assertEqual((ROOT / s / rel).read_bytes(), src, s)


if __name__ == "__main__":
    unittest.main()
