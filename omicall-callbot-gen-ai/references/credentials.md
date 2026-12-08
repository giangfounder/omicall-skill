# OMiCall Callbot — Tenant Registry (mẫu)

KHÔNG lưu mật khẩu, token hay thông tin khách hàng vào file này (repo dùng chung). Đăng nhập bằng form cục bộ (`omi-login.md` mục 2a); token đọc bằng `scripts/omi_session.py`, không đọc cookie.

| # | Domain | Login (email) | tenant_id | agent/ext | Ghi chú / script mẫu |
|---|---|---|---|---|---|
| 1 | `<domain>.omicrm.io` | `<email>` | `<tenant_id>` | `<agent_id>` | `<tên script, id, số intent>` |

## Token extraction (áp dụng chung)
- `scripts/omi_session.py` đọc `accessToken` từ phiên MCP (`~/.omicall-mcp/sessions|servers/…/.omicall-mcp|.cxhub-mcp/session*.json`, xem `omi-login.md` mục 2 ý 3). Không đọc cookie bằng JS/CDP (`playbook.md` Bước 0).
- Base API chung: `https://chatbot-gateway-v1-stg.omicrm.com`.
