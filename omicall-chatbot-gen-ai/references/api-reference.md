# OMiCALL AI Chatbot (OmiBot) — API Reference & Schemas

## Base URL & Auth
`https://chatbot-gateway-v1-stg.omicrm.com` (cùng gateway callbot). Header `Authorization: Bearer <accessToken>`. Token: chỉ lấy qua `scripts/omi_session.py` (phiên MCP OMI `login_omicall_mcp` / `login_cxhub_mcp` hoặc `omi_login.py login`, hoặc `OMI_TOKEN_FILE` do user tự đặt) — không đọc cookie bằng JS/CDP, không điền form đăng nhập hộ user (`playbook.md` mục "Đăng nhập an toàn").

> Đã verify trên tenant thật — bot kênh Zalo OA, gpt-4o-mini, SCENARIO_HANDLER.

## Endpoints (prefix `omiai_assistant/` — KHÁC callbot)
| Method | Path | Purpose |
|---|---|---|
| POST | `/omiai_assistant/get/{id}` body `{"_id":id}` | Chi tiết bot (schema chuẩn) |
| POST | `/omiai_assistant/get_list` | Danh sách bot |
| POST | `/omiai_assistant/search` | Tìm bot |
| POST | `/omiai_assistant/save_draft_v2` | Lưu BẢN NHÁP — **multipart** field `file` |
| POST | `/omiai_assistant/publish_v2` | **Xuất bản** — multipart field `file` |
| POST | `/omiai_assistant/update_info` | Cập nhật cấu hình |
| POST | `/omiai_assistant/training_data/add_v2` | (re)load 1 file training/RAG |
| POST | `/omiai_assistant/training_data/remove_v2` | Xoá 1 file training |
| POST | `/omiai_assistant/training` | Train toàn bộ |
| POST | `/omiai_assistant/training_status` | Trạng thái training |
| POST | `/omiai_assistant/bot_testing_v2` | Nhắn thử / kiểm tra bot |
| POST | `/omiai_assistant/message/search` | Lịch sử tin nhắn |
| POST | `/omiai_assistant/generate_sentences_instruction` | Sinh gợi ý câu mẫu |
| POST | `/omiai_assistant/get_evaluation_config` | Config đánh giá |
| POST | `/omiai_assistant/delete/{id}` / `delete_many` | Xoá |
| GET | `/omiai_assistant/get_attrs` | Thuộc tính |
| GET | `/omiai_assistant/get_list_for_role` | Bot theo vai trò |

## Save (save_draft_v2 / publish_v2) — multipart
```python
import requests, json
from omi_session import headers  # scripts/omi_session.py — không in token
bot = requests.post(base + "/omiai_assistant/get/{bot_id}", json={"_id": bot_id}, headers=headers()).json()["payload"]
bot["system_prompt"] = "<nội dung prompt mới>"
r = requests.post(base + "/omiai_assistant/save_draft_v2",
    headers=headers(),
    files={"file": ("blob", json.dumps(bot, ensure_ascii=False).encode("utf-8"), "application/json")}, timeout=120)
# r.json()["payload"]["_id"] — GIỮ NGUYÊN id. is_draft:true, is_newest_version:false.
```
Ví dụ trên chỉ chứng minh lưu/GET lại; prompt chính nằm ở `ai_analyze.content` (mục "Prompt chính" ngay dưới).
Đã kiểm chứng: gửi lại nguyên payload + sửa `system_prompt` → lưu 200, id không đổi, GET lại thấy prompt mới. Đường nhanh: `scripts/omi_save.py bot payload.json --domain <domain>` (lưu nháp → GET lại → `scripts/validate_bot.py --mode post --sent`).

## Prompt chính: `ai_analyze.content` và `system_prompt` (nguồn duy nhất, chỗ khác trỏ về đây)
- `campaign.nodes[BEGIN].ai_analyze.content` = ô **"Hướng dẫn & Tính cách BOT"** trong ngăn kéo Ngữ cảnh bắt đầu (✔ ghi qua API → editor hiển thị). Khu "Khách hàng bắt đầu cuộc trò chuyện" trên canvas dùng chung trường này.
- Top-level `system_prompt`: lưu và GET lại đúng (✔ round-trip ở trên). Ô hiển thị trên giao diện: Cần xác nhận.
- Runtime ưu tiên hay ghép hai trường thế nào: Cần xác nhận.
- Quy ước tới khi xác nhận: **prompt chính viết ở `ai_analyze.content`** (spec `begin_content`; nội dung theo `playbook.md` Bước 4) vì user thấy và sửa được trên editor. `system_prompt`: chép y hệt, hoặc bỏ khỏi spec để giữ giá trị cũ. Không để hai trường chứa hai prompt khác nhau. `validate_bot.py` C1 chỉ WARN khi `system_prompt` rỗng.

## RAG — "Dữ liệu khác" (warehouse_of_knowledge/other) — VERIFIED end-to-end
UI: **Đào tạo tab → Dữ liệu khác → Quản lý Dữ liệu khác → Thêm mới** (dropzone). Giới hạn: **mỗi file ≤ 15MB**; hỗ trợ `.xls,.xlsx,.doc,.docx,.pdf,.txt,.rtf`. Slot thông tin: Tên (bắt buộc), Mô tả, Ngôn ngữ (vi/en), "BOT được đào tạo" (linked bots).
Auth: các endpoint dưới ở **`external-v1-stg.omicrm.com`** + **`filestore-v1-stg.omicrm.com`** — dùng **`Authorization: Bearer <token>`** (cookie/`x-access-token` → **500 "Error Occurred!!!"**, chỉ Bearer hoạt động).

1) **Upload file → filestore**:
```python
r = requests.post("https://filestore-v1-stg.omicrm.com/file_store/put_v2"
    + "?business_type=warehouse_of_knowledge_files&keep_content_type=true&lng=vi&utm_source=web",
    headers={"Authorization":"Bearer "+tok},
    files={"file_0": ("rag_kienthuc_tonghop.docx", open(p,"rb").read(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
# filename viết THƯỜNG. Response payload[0].object_info:
# {"name":"<tenant_id>/warehouse_of_knowledge_files/<yyyy>/<mm>/<uuid>.docx",
#  "file_name":"rag_kienthuc_tonghop.docx","content_type":"...","length":...,...}
```

2) **Dedup theo tên** (tùy chọn, trùng sẽ hỏi xác nhận/dùng lại):
`POST external/omi_v2/warehouse_of_knowledge/other/get_id_by_name?lng=vi&utm_source=web` body `{"name":"<tên>"}` → `data` non-empty = đã tồn tại.

3) **Tạo record "Dữ liệu khác"**:
`POST external/omi_v2/warehouse_of_knowledge/other/add?lng=vi&utm_source=web`
```json
{"name":"rag_kienthuc_tonghop","language":"vi","description":"...",
 "type":"file","enable_training":true,"url_website":"","url_sitemap":"",
 "object_info":{"file_name":"rag_kienthuc_tonghop.docx",
   "content_type":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
   "url_file":"<object name bước 1>", "file_type":"docx"},
 "add_bot_uuids":["<bot uuid>"],"remove_bot_uuids":[]}
```
⚠ `object_info.url_file` = object `name` từ bước 1 (KHÔNG phải URL); `file_type` = đuôi file ("docx"). Response payload: `{"_id":"<record_id>","file_id":"file-<uuid>","status":"not_training","bots_use_file":[{"uuid","id":"<bot_id>","name","status"}],"language":"vi",...}`. `add_bot_uuids` dùng **bot `uuid`**; record sẽ hiện `bots_use_file` link bot ngay — **Cần xác nhận**: lần chạy 10/2026 (mục "Tạo bot mới + nạp RAG" bước 3) lại thấy `bots_use_file:[]` sau `add`. Không dựa vào trường này để kết luận đã gắn bot; gắn bằng `vector_store` + `vector_store_ids` (bước 5) rồi GET kiểm.

4) **List/Kiểm tra**: `POST external/omi_v2/warehouse_of_knowledge/other/search?page=1&size=10&lng=vi&utm_source=web` (body `{}`) → `payload.items[]`. ⚠ `other/get_list` trả `payload:null` — phải dùng `search`. GET `.../other/total_training/get` → tổng. `delete`/`training`/`reload_file_online` = `other/<type>/<id>`.

5) **Gắn vào Ngữ cảnh bắt đầu (Kho tri thức → Dữ liệu khác)** rồi `save_draft_v2`:
- `bot.vector_store` (đang null → thay bằng):
```json
{"vector_store_id":"vs-<uuid>",
 "vector_store_files":[{"vector_store_file_id":"vs_file-<uuid>","file_id":"file-<uuid>",
   "file_training_status":"completed","ref_id":"<record _id>","language":"vi","total_website":null,"is_post":false}],
 "all_file_ref_ids":["<record _id>"]}
```
- `campaign.nodes[BEGIN].ai_analyze.vector_store_ids = ["<record _id>"]`.
- Frontend serializer (chunk 57015): `vector_store_ids = vector_store.vector_store_files.map(e=>e.ref_id)` — **`ref_id` = record `_id` của `other/add`** (KHÔNG phải `file_id`). Sau save, GET lại: `file_training_status:"completed"` = training xong; `vector_store_id`/`vector_store_file_id` server tự sinh.

6) **Prompt trong Ngữ cảnh bắt đầu**: mục "Prompt chính" ở trên.

7) **Bot `uuid` cần cho `add_bot_uuids`** = top-level `uuid` của bot (dạng `<bot uuid>`, UUID v4), khác `_id`.

8) **Huấn luyện**: sau `add` gọi `POST external…/omi_v2/warehouse_of_knowledge/other/training/<record _id>` (mục "Tạo bot mới + nạp RAG" bước 3). Cả chuỗi 1→8 + poll `other/search` tới `completed`: `scripts/rag_upload.py <file> --bot <bot.json> [--dry-run]`.

## Bot object (top-level — 52 keys, từ GET thật)
```json
{"_id","created_date","create_by","last_updated_date","last_updated_by","is_deleted","tenant_id",
 "is_draft":true,"current_version":null,"versions_history":null,"is_newest_version":false,"is_publish":false,
 "last_publish_time":null,"uuid","assistant_id":"assistant-<uuid>_draft","assistant_name","assistant_avatar","assistant_description",
 "assistant_name_unsigned","assistant_description_unsigned","is_control":true,"is_inferences_qa":false,
 "mode_reply":"","content_reply":"","model":"gpt-4o-mini",
 "llm_config":{"enable":null,"presence_penalty":null,"frequency_penalty":null,"temperature":null,"top_p":null,"max_tokens":null},
 "system_prompt":"","is_pause":false,"iteration_config":null,"max_characters_reply":null,
 "context_kick_of_hook_ids":[],"draft_sync_last_version":false,"type":"SCENARIO_HANDLER",
 "question_answer":null,"vector_store":null,"api_knowledge":[],"is_v2":null,
 "topic_originals":null,"file_originals":null,
 "campaign":{"edges":{"connections":[]},"name_mappings":[...],"nodes":[...],"variables":[],"classifies":[]},
 "history_config":{"enable":false,"history_length":null,"conversation_history_length":null},
 "draft_key":"<tenant>_<uuid>_true","name_key":"<tenant>_<assistant_name>",
 "evaluation_configs":[],"natural_language_configs":[],"integrated_scope":{"type":"social","contact_ids":[],"contact_category_ids":[]},
 "is_public":null,"public_key":"<uuid4>"}
```

### campaign.name_mappings (editor view của BEGIN)
```json
[{"id":"<node_id>","type":"BEGIN_CONTEXT",
  "conditions":[
    {"id":"bot_can_not_answer","type":"bot_can_not_answer","intent":null,"data":[]},
    {"id":"customer_not_response","type":"customer_not_response","promptEndConv":"","waitingTime":3,
     "waitingTimeUnit":"minute","repeat":{"value":"0","label":"notRepeat"},"repeatContent":[],"intent":null,"data":[]}
  ]}]
```
CUSTOM_INTENT chèn vào `conditions[]` TRƯỚC 2 system. Schema mặc định (đã kiểm chứng 10/2026): mục "Trường hợp mô tả bằng ngôn ngữ tự nhiên (CUSTOM_INTENT)" bên dưới.

### campaign.nodes[] — BEGIN_CONTEXT (runtime)
```json
{"id":"<node_id>","is_first_node":true,"description":null,"description_type":null,"color":null,
 "position":{"x":"160","y":"40"},"node_type":"BEGIN_CONTEXT","conditions":null,"actions":null,
 "next_nodes":[],"fail_next_nodes":null,"success_next_nodes":null,"name":null,"is_collapse":false,
 "collapse_obj":{},"collapse_info":null,"width":334.0,"height":287.0,"related_position":null,
 "ai_analyze":{"content":"","context":null,"conditions":[],
   "collect_variables":[],"collect_position":null,"customer_response_wrong":null,
   "customer_not_response":{"waiting_time":180,"next_node":"","id":"customer_not_response","repeat_contents":null,"prompt_end_conv":"","action_steps":null},
   "customer_has_response":null,"bot_can_not_answer":{"waiting_time":null,"next_node":"","id":null,"repeat_contents":null,"prompt_end_conv":null,"action_steps":null},
   "collect_sentence_time":null,"chat_gpt_model":null,"active_time":null,"agent_conditions":null,
   "end_call_config":null,"customize_bot_config":null,"omi_ai_bot_config":null,"partner_ai_config":null,
   "limit_config":null,"question_answer_ids":[],"vector_store_ids":[],"api_knowledge_ids":[],
   "web_hook_id":null,"type":null,"assistant_id":"assistant-<uuid>_<node_id>_draft",
   "action_status":null,"context_map":null,"hearing":null,"vision":null,
   "chatx_api_key":null,"conversation_id":null,"user_id":null,"is_use_prev_convid":null,
   "pro_ai_api_key":null,"llm_config":null},
 "types":null,"waiting_time":null,"variables":[],"single_action":null,"unit_waiting_time":null,
 "value_waiting_time":null,"prioriy_conv_id":null,"prioriy_channel_id":null,"custom_sending":null,
 "sms_number":null,"sending_option":null,"delay_node_config":null}
```

## Kịch bản (scenario) — VERIFIED build nhanh chưa có action

Editor là **React Flow canvas** (như callbot). Palette bot: Ngữ cảnh (BEGIN_CONTEXT) / Kích hoạt ngữ cảnh (KICK_OFF_CONTEXT) / Điều kiện (CONDITION) / Hành động (ACTION) / Gửi tin nhắn chung (SEND_MESSAGE) / Thu thập thông tin (`$Pl.OMI_BOT_COLLECT_INFO`) / Kết thúc trò chuyện (`$Pl.END`). Node BEGIN ("Ngữ cảnh bắt đầu") có 2 khu: **Khách hàng bắt đầu cuộc trò chuyện** (= `ai_analyze.content`, mục "Prompt chính") và **Các trường hợp BOT nhận dạng** (= intents). Tab này = "Kịch bản".

> Ký hiệu `[BEGIN]` trong tài liệu này (vd. `campaign.nodes[BEGIN]`, `campaign.name_mappings[BEGIN]`) = phần tử BEGIN_CONTEXT tìm theo `node_type`/`type`, không dựa vào vị trí `[0]` (cách `validate_bot.py`/`build_bot.py` tìm).

### Intent custom — DUAL-SCHEMA kiểu chip (đã kiểm chứng hiển thị + runtime nhận) — CHỈ ĐỂ ĐỌC BOT CŨ
Bot mới dùng kiểu ngôn ngữ tự nhiên (mục "Trường hợp mô tả bằng ngôn ngữ tự nhiên (CUSTOM_INTENT)"); giữ schema chip dưới đây để đọc/hiểu bot cũ.
- **Editor** `campaign.name_mappings[BEGIN].conditions` (CUSTOM_INTENT, 2 system CUỐI cùng):
```json
{"id":"<hid>","type":"CUSTOM_INTENT","name":"<Tên ý định>","personality":"","actionStep":[],
 "selectedIntent":null,"webhookId":"<tenant_id>-<uuid4>","webhookParam":{"bot_id":"<bot_id>","conv_id":""},
 "data":[{"isCustomComp":true,"targetType":"OMI_BOT_INTENT","id":"<uuid4>","content":"<câu khách nói>","selected":false,"chosen":false},
         {"isCustomComp":true,"targetType":"OMI_BOT_INTENT","id":"<uuid4>","content":"<câu khác>",...}]}
```
- **Runtime** `campaign.nodes[BEGIN].ai_analyze.conditions[]`:
```json
{"id":"<hid>","type":"CUSTOM_INTENT","name":"<Tên ý định>","next_node":"",
 "data":[{"id":"<uuid4>","type":"OMI_BOT_INTENT","content":"<câu khách nói>"}]}
```
- `hid` dùng CHUNG id cho cặp editor+runtime (trong quá trình làm: mỗi cái dùng uuid riêng vẫn render OK; dùng chung = sạch hơn).
- `name_mappings[BEGIN].conditions` phải kết thúc bằng đúng 2 system: `bot_can_not_answer` rồi `customer_not_response` (đừng chèn sau).
- Editor pre-fill: `"data":[{"isCustomComp":true,"targetType":"OMI_BOT_INTENT","id":...,"content":...}]` → hiển thị nhận diện; thiếu isCustomComp/targetType → hàng intent TRỐNG.
- Frontend serializer (chunk 57015, hàm G): runtime C-entry custom = `{id,type,next_node:"",name}` — không kèm data; data ở editor (`k.conditions`). Runtime thiếu `data` vẫn chạy.
- save_draft_v2 round-trip GIỮ NGUYÊN; `bot_testing_v2` trả `{"payload":true}` cho cấu hình hợp lệ (chỉ ACK, text thật chạy qua LiveTalk realtime).

### Quy trình build Kịch bản bằng API
1. GET bot → sửa `campaign.name_mappings[BEGIN].conditions` (custom + 2 system cuối) và `campaign.nodes[BEGIN].ai_analyze.conditions` (custom).
2. `save_draft_v2` (multipart file) → GET lại → reload editor page (CDP `Page.navigate` + sleep 4s) → đọc node text `.react-flow__node` để xác nhận.
3. Hành động đã có JSON kiểm chứng: Thu thập thông tin, case COMPARE, ACTION `SEND_WEBHOOK`, `START_OTHER_CAMPAIGN` (mục "Bot gọi kịch bản OMIFlow theo ý định" → "Bot thu SĐT rồi gọi webhook OMIFlow" bên dưới). Chuyển nhân viên không phải nút riêng: là ACTION `START_OTHER_CAMPAIGN` gọi flow phụ thuộc (mục "Bot ACTION `START_OTHER_CAMPAIGN` — JSON runtime"; spec `handoff`). Gửi tin nhắn chung, Kết thúc trò chuyện, Kích hoạt ngữ cảnh: chưa có JSON → làm trên UI (xem `references/node-status.json`).

## UI mapping (đã thấy trên editor Zalo OA Bot)
- **Kịch bản tab**: "Ngữ cảnh bắt đầu" (ngăn kéo; ô "Hướng dẫn & Tính cách BOT" = `ai_analyze.content`, mục "Prompt chính"), "Khách hàng bắt đầu cuộc trò chuyện", "Các trường hợp BOT nhận dạng" (= intents: bot_can_not_answer + customer_not_response + custom intent), nút **Xuất bản** / **Lưu lại**.
- **Đào tạo tab**: upload RAG file (docx/txt), trạng thái training.
- **Trò chuyện thử**: cửa sổ LiveTalk test (có nút "Tham gia", "Chuyển nhân viên phụ trách" — nút của cửa sổ thử, không phải nút trong kịch bản bot).
- Đường dẫn: `/ai/bot/edit/{bot_id}?lng=vi` (sửa bot), `/ai/bot/create` (tạo mới), `/ai/bot` (danh sách).

## Validation checklist (sau mỗi save — GET lại)
Tự động: `scripts/validate_bot.py <GET.json> --mode post --sent <payload.json>` (mã C1–C7 = mục 1–7 dưới đây; X1–X10 bổ sung, mô tả trong đầu script).
1. `system_prompt` = nội dung đã gửi (C1). Prompt chính `ai_analyze.content` (mục "Prompt chính") chưa có mã kiểm tự động: GET lại hoặc `bot_outline.py` (dòng độ dài `BEGIN ai_analyze.content`).
2. `is_draft:true`, `_id` giữ nguyên.
3. Intents (khi cấu hình): đủ ở `campaign.name_mappings[BEGIN].conditions` LẪN `campaign.nodes[BEGIN].ai_analyze.conditions`; 2 system CUỐI.
4. `history_config`, `max_characters_reply`, `mode_reply` đúng yêu cầu.
5. `assistant_name`/`assistant_description` hiển thị trong editor.
6. Nếu dùng RAG: `vector_store`/`question_answer`/`file_originals` có dữ liệu + training OK, test tin nhắn trả lời bằng kiến thức.
7. Không sửa `is_publish` trừ khi user yêu cầu xuất bản.

## Học schema intent/action từ UI (captor)
Chạy `python scripts/inject_captor.py [domain]` (Chrome CDP 127.0.0.1): script gắn bộ ghi fetch/XHR vào trang editor, **che bí mật trước khi lưu** (khoá khớp authorization/token/secret/api key/password/cookie và chuỗi JWT → `***`); user thao tác trong Chrome rồi đọc `window.__omiCaps`. Ghi schema học được vào đây (không chép giá trị bí mật).
## API Knowledge ("Truy vấn" trong Kho tri thức) — VERIFIED (save_draft_v2 round-trip OK)
- Khai ở top-level `bot.api_knowledge[]` + bật cho Ngữ cảnh bắt đầu bằng `campaign.nodes[BEGIN].ai_analyze.api_knowledge_ids` (list `ref_id`). Entry không nằm trong `api_knowledge_ids` = có trong kho nhưng node không dùng.
- Biến đa kênh có sẵn ở `campaign.variables` (type `SOCIAL`): `social_phone_number_linked` (SĐT khách liên kết Zalo OA/FB), `social_customer_name_linked`. Dùng trong body dạng `{{social_phone_number_linked}}`.
```json
{"ref_id":"request_lay_thong_tin_chi_tiet_khach_hang","name":"Lấy thông tin chi tiết khách hàng từ CRM",
 "url":"https://public-v1-stg.omicall.com/api/v2/contact/search?page=1&size=1","method":"POST",
 "headers":[{"id":"<10 ký tự ngẫu nhiên>","key":"Content-Type","value":"application/json"},
            {"id":"<10 ký tự>","key":"Authorization","value":"Bearer <access_token>"}],
 "body_type":"raw","body_json":"{\n  \"keyword\": \"{{social_phone_number_linked}}\"\n}",
 "variables":null,"prompt":"<Hướng dẫn BOT: khi nào gọi>","query_prompt":"<Hướng dẫn BOT đọc kết quả>",
 "param_type":"json","time_out":60,"api_response_guide":[],"retrieve_data":null}
```
- `ref_id` = `request_` + slug tên (không dấu, `_`). Header rỗng mặc định: `[{"id":..,"key":"","value":""}]`.
- Gọi API bằng token từ `scripts/omi_session.py` (phiên MCP OMI hoặc `OMI_TOKEN_FILE` do user đặt); không lấy token từ cookie trang editor.
- Public API OMICall (contact search…): xem `omicall-public-api.md`. Header Authorization tĩnh hết hạn sau 24 giờ: quy tắc chọn hướng ở `playbook.md` mục "Bot cần dữ liệu CRM — chọn hướng".

## Diagnostic checks for customer API and LiveTalk tester — verified 2026-10-01

- When the user directly supplies an OMICall Public API Key for a customer API test, exchange it via GET `/api/auth?apiKey=<user-supplied-key>` and use `Authorization: Bearer <payload.access_token>`. Do not use a bare API Key as the Authorization value for `/api/v2/contact/search`: the verified negative test returned HTTP 401. Do not extract session cookies or JWTs.
- Invoke the active query exactly as saved and verify both HTTP status and application status. Non-sensitive excerpt of the verified search response: `{"status_code":9999,"payload":{"total_items":1}}`. Confirm the returned phone equals the requested phone. This proves the request works; it does not prove the chatbot executed it during a conversation.
- In the tested staging tenant, the user-key-derived Public API access token also authorized `omiai_assistant/get/{id}` and `save_draft_v2`. Verify authorization per tenant and operation; do not assume this works in every deployment.
- The SCENARIO_HANDLER tester wrapper in public frontend module 92318 embeds `/omi-bot-chat-live-talk` with `domain`, `botId` (bot UUID, not Mongo `_id`), `botName`, `tenantId`, `contactId`, `name`, `email`, and `phone`. The default identity comes from the signed-in profile; closing/reopening the popup only changes visibility.
- The iframe route waits for `ready`, then calls `omiLiveTalk.createConvs()`. Rooms are reused by bot UUID + contactId when active, so reloading alone does not guarantee a new conversation.
- LiveTalk sends test messages to `POST https://livetalk-v2-stg.omicrm.com/widget/message/omibot/test` as multipart fields `uuid`, `content` (URL-encoded), `room_id`, `bot_id`, `user_name`, `user_id`, `tenant_id`, and optional `quote_id`. This is separate from the gateway helper named `bot_testing_v2`.
- The inspected wrapper/iframe/widget scripts did not send `is_draft`, `is_test`, or a version number. Whether the backend selects draft or published remains unverified. Do not claim a draft test passed merely because a saved query works in a direct API call, and do not publish without a user request.
- After temporarily fixing a phone for a test, restore the exact pre-test variable and re-read the saved draft. Preserve unrelated intents, query references, and publish state.

Public implementation evidence: `_app-577b9e01f73ca56b.js` (module 92318), `pages/omi-bot-chat-live-talk-ec86399a5e373422.js`, and `https://cdn.omicrm.com/script/livetalk/main.js`. No credential values or private customer data are included here.

## Tạo bot mới + nạp RAG hoàn toàn bằng API (10/2026, đã chạy)
1. Tạo bot nháp: `/ai/bot/create` → điền Tên, chọn chế độ "Xử lý theo kịch bản" (`SCENARIO_HANDLER`) → "Lưu lại" → URL đổi thành `/ai/bot/edit/<_id>`.
2. File văn bản: `.txt` UTF-8 gọn nhất; upload `filestore…/put_v2` field `file_0` (Blob từ chuỗi trong trang, không cần đọc file máy), `object_info.content_type:"text/plain"`, `file_type:"txt"`.
3. Sau `other/add`, bản ghi hiện `status:"not_training"` và `bots_use_file:[]` trong `other/search` dù UI tab Đào tạo đã hiện "Đã đào tạo"; gọi `POST external…/omi_v2/warehouse_of_knowledge/other/training/<record _id>` (trả `payload:true`) để chạy huấn luyện. Nhớ gắn bot bằng cách ghi `vector_store` + `ai_analyze.vector_store_ids` rồi `save_draft_v2`.
4. Kiểm tra bằng UI: tab Đào tạo → "Dữ liệu khác (1)" + trạng thái; tab Kịch bản → "Dữ liệu đào tạo" liệt kê tên file.
5. Cửa sổ "Trò chuyện thử" trong browser pane dễ đóng/lệch khi pane đổi kích thước; nên cho người dùng tự thử.

### Bot gọi kịch bản OMIFlow theo ý định (đã kiểm chứng 2026-10)
- Ví dụ case ý định hệ thống dưới đây **chỉ để đọc bot cũ**; bot mới dùng `CUSTOM_INTENT` mô tả tự nhiên (mục "Trường hợp mô tả bằng ngôn ngữ tự nhiên" ngay dưới), `build_bot.py` từ chối ý định hệ thống. Case cũ: `name_mappings[].conditions[]` dạng `{id, type:"INTENT", intent:{value:<intentId>, label, code:"omi_intent_phone", is_tenant:true, is_system:true}, data:[]}`; edge `sourceHandle` = case id → node ACTION.
- Node ACTION gọi flow: schema runtime (`data.ids`) và editor (`datas.selected`) xem mục "Bot ACTION `START_OTHER_CAMPAIGN` — JSON runtime" bên dưới. Chỉ liệt kê flow có `dependent_config.is_dependent:true`; flow phải xuất bản mới chạy.
- Gotcha UI: nút X đóng ngăn kéo nằm trùng icon menu "Tổng đài" — cú bấm X cuối cùng xuyên qua và rời trang (mất thay đổi). Đóng ngăn kéo ngoài cùng bằng cách bấm vùng mờ bên trái (vd. x≈150,y≈300); Esc không đóng.

### Trường hợp mô tả bằng ngôn ngữ tự nhiên (CUSTOM_INTENT) — MẶC ĐỊNH dùng kiểu này (đã kiểm chứng 2026-10)
Quy ước của user: trường hợp trong Ngữ cảnh bắt đầu **luôn** dùng chế độ **"Nhận dạng ý định"** + ô "Hướng dẫn BOT" viết bằng ngôn ngữ tự nhiên (khi nào chọn, khi nào KHÔNG chọn, ví dụ câu khách). **Không** dùng chế độ "Chủ đề / Ý định mong muốn" (chọn ý định hệ thống như `omi_intent_phone`).
- Runtime `campaign.nodes[BEGIN].ai_analyze.conditions[]`: `{"id":"<case>","type":"CUSTOM_INTENT","intent_code":null,"intent_name":"<mô tả tự nhiên>","percent":40,"next_node":"<node id>"}`
- Editor `name_mappings[BEGIN_CONTEXT].conditions[]`: `{"id":"<case>","type":"CUSTOM_INTENT","name":"","personality":"<mô tả tự nhiên>","data":[]}` (đổi chế độ trên UI có thể để sót object `intent` cũ — vô hại).
- Đổi chế độ trên UI giữ nguyên "Nút kế tiếp". Sau khi bấm "Lưu lại" phải thấy toast "Cập nhật thành công" và nút chuyển "Đã lưu"; nếu không thấy thì GET lại — cú bấm đầu sau khi đóng ngăn kéo có thể không ăn.

### Bot → ACTION `START_OTHER_CAMPAIGN` (gọi flow phụ thuộc): flow KHÔNG nhận biến hội thoại (đã chạy thật 10/2026)
- Bot nhận đúng trường hợp và flow phụ thuộc chạy ("Hoàn thành"), nhưng trong log flow mọi biến đều trống: `{{social_content}}`, `{{social_customer_name}}`, biến COLLECT_INFO → "-".
- Nút "Thêm khách hàng" khi đó tạo khách từ danh tính hội thoại (tên/SĐT/email khách điền ở form LiveTalk), KHÔNG phải số khách nhắn trong chat.
- Nút ACTION không có "Bước tiếp theo" → bot không đi tiếp kịch bản sau hành động. ⚠ Không có nghĩa bot im lặng: test LiveTalk thật 11/2026 (gpt-4o-mini, claude-3-haiku) bot vẫn gửi 1 câu LLM tự soạn trước khi chạy hành động (xem `ui-gotchas.md` mục "Bot không im lặng được").
- Muốn truyền SĐT khách nhắn: cho bot thu biến (nút Thu thập thông tin trong bot) rồi truyền giá trị qua hành động có tham số (vd. API → webhook OMIFlow với body chứa biến), không dựa vào biến hội thoại trong flow phụ thuộc.

### Bot thu SĐT rồi gọi webhook OMIFlow (đã chạy thật end-to-end 10/2026)
Luồng: Trường hợp (CUSTOM_INTENT) → `OMI_BOT_COLLECT_INFO` → (case biến != "") → `ACTION` `SEND_WEBHOOK` → flow `WEB_HOOK` tạo khách. Lead nhận đúng số khách nhắn.
- Nút thu thập — runtime: `ai_analyze.content` = hướng dẫn; `ai_analyze.collect_variables:[{"variable_code":"var_sodienthoai","variable_name":"so_dien_thoai","variable_value":"<mô tả biến>","option":"ENTITY","save_to_conv":false}]`. Editor (`name_mappings`): `{"type":"OMI_BOT_COLLECT_INFO","collect_data":[{"variable_code","variable_name","variable_value","save_to_conv"}]}`. Mã biến sinh từ tên (`var_<tên bỏ dấu, bỏ _>`) → tham chiếu `{{var_sodienthoai}}`.
- Case theo dữ liệu thu thập — runtime: `{"id":"<case>","type":"CUSTOM_INTENT","next_node":"<action>","data":[{"type":"COMPARE","compare_conditions":[{"operator":"NOT_EQUAL","values":[{"start_value":"","end_value":""}],"target_type":"COLLECT_INFO","is_dynamic_field":true,"field_code":"var_sodienthoai"}]}],"operator_type":"AND"}`; node `next_nodes:[action]`; edge `sourceHandle`=case id, `targetHandle:"1"`.
- Hành động API — runtime `{"type":"SEND_WEBHOOK","data":{"url","method":"POST","headers":[{"key":"Content-Type","value":"application/json"}],"param_type":"json","body_type":"raw","body_json":"<chuỗi JSON có {{var_...}}, {{social_customer_name}}>"}}`; editor `datas.bodyJson.text` = cùng chuỗi. Trình soạn body không tự đóng `}`.
- Thời điểm: nút thu thập trả lời khách (theo hướng dẫn) rồi ở trạng thái `waiting_reply`; case được xét và webhook chạy **ở tin nhắn kế tiếp của khách**, không phải ngay tin có số. Lượt test ghi nhận 2 lần gọi webhook cùng giây (lần 2 trùng khách → CONTACT_EXIST).
- Gotcha UI: tạo nút con bằng "Nút kế tiếp" ngay trong ngăn kéo cha rồi đi tiếp sang nút cháu → cấu hình nút con bị mất khi lưu. Mỗi nút: điền → đóng hết ngăn kéo → "Lưu lại" → GET kiểm tra, rồi mới mở nút kế. Nối cạnh còn thiếu thì sửa bằng API (`save_draft_v2`).
- **Khác biệt kênh thật (10/2026, chỉ ghi nhận với `SEND_WEBHOOK` sau nút Thu thập thông tin)**: cùng bot, chat qua "Trò chuyện thử" thì SEND_WEBHOOK chạy; chat qua widget LiveTalk đi qua OMIFlow (`OMI_BOT_AI` node) thì bot trả lời bình thường nhưng **webhook không được gọi** sau 3 lượt khách (log flow ở `waiting_reply`, flow webhook không có lượt chạy). Chưa xác định nguyên nhân. Không suy rộng cho mọi hành động: `START_OTHER_CAMPAIGN` nối thẳng từ trường hợp đã chạy qua `OMI_BOT_AI` trên LiveTalk (✔ 11/2026, `ui-gotchas.md`). Dựa vào `SEND_WEBHOOK` cho kênh thật thì phải test qua đúng kênh. ("2 lượt chạy cùng giây" trong log flow webhook = bước CONDITION + ACTION của một lượt, không phải gọi trùng.)

### Bot ACTION `START_OTHER_CAMPAIGN` — JSON runtime (✔ GET 11/2026)
- Node: `{"node_type":"ACTION","actions":[{"id":"<10 ký tự>","type":"START_OTHER_CAMPAIGN","data":{"ids":["<flow uuid>"]}}],"next_nodes":[]}` (`ids` là **uuid** của flow, không phải `_id`). Editor: `{"type":"START_OTHER_CAMPAIGN","datas":{"selected":{"value":"<flow uuid>","_id":"<id>","label":"<tên flow>","isDependent":true}}}`.
- Một nút ACTION chứa được nhiều hành động (vd. `ADD_CLASSIFY` + `START_OTHER_CAMPAIGN`). Bỏ "Nút kế tiếp" ngay trong ngăn (nút ✕ đỏ) → `next_nodes:[]`, cạnh tự gỡ; nút `END_BOT` cũ còn lại mồ côi, vô hại.
- **Chuyển nhân viên = cách này** (không có nút "chuyển nhân viên" riêng trong kịch bản bot): trường hợp → ACTION (không bước tiếp) → flow phụ thuộc làm khung giờ/gửi tin/`RE_DISTRIBUTE` + tắt chatbot (`UPDATE_SOCIAL_CHATBOT_STATUS` `enable_chatbot:false`, skill `omicall-omiflow` node-catalog). Spec `build_bot.py`: `{"type":"handoff","flow":{...}}` = `start_other_campaign`. Bot vẫn gửi 1 câu LLM tự soạn (`ui-gotchas.md` mục "Bot không im lặng được").
- Chỉ một schema: runtime `campaign.nodes[].actions[].data.ids` (nền tảng chạy theo đây), editor `name_mappings[].actions[].datas.selected` (chỉ hiển thị). `build_bot.py` gán cả hai; `validate_bot.py` FAIL X10 khi `data.ids` rỗng hoặc lệch `datas.selected.value`.

### Bot nhiều ngữ cảnh: KICK_OFF_CONTEXT, CONTEXT, MULTI_CHANNEL_MESSAGE, END_BOT, PUSH_NOTIFICATION (mẫu đã thấy qua GET 11/2026, chưa kiểm chạy)
Nguồn: GET một bot bản nháp ở tenant demo (đọc, không ghi). Chỉ là **hình dạng JSON**; chưa thử lưu qua `save_draft_v2` và chưa chat thử, nên `build_bot.py` không dựng các nút này (dựng trên UI rồi GET). Không thay quy tắc DUAL/trường hợp ở BEGIN.
- **Kiểu định tuyến khác**: BEGIN chỉ có 2 điều kiện hệ thống (không CUSTOM_INTENT), trả lời FAQ bằng RAG; mỗi chủ đề là một nút `KICK_OFF_CONTEXT` đứng riêng, **không có cạnh vào** (kích hoạt từ bất kỳ đâu trong hội thoại theo mô tả). Chuỗi mỗi chủ đề: KICK_OFF → ACTION `ADD_CLASSIFY` → `OMI_BOT_COLLECT_INFO` → ACTION `PUSH_NOTIFICATION` → `CONTEXT` (ngữ cảnh con có prompt riêng) hoặc `MULTI_CHANNEL_MESSAGE` → `END_BOT`. `bot_can_not_answer` của BEGIN nối thẳng vào nhánh thu liên hệ (thay vì chuyển nhân viên).
- **KICK_OFF_CONTEXT** — runtime: `{"node_type":"KICK_OFF_CONTEXT","next_nodes":["<id>"],"ai_analyze":{"context":"Kích hoạt khi khách muốn <mô tả chủ đề>…","type":"CUSTOM_INTENT"}}`. Editor: `{"type":"KICK_OFF_CONTEXT","data_type":"CUSTOM_INTENT","content":"<cùng mô tả>","web_hook_id":null,"intent":null}`. Mô tả viết dạng "Kích hoạt khi khách …, bao gồm …". Top-level `context_kick_of_hook_ids:[]`; `web_hook_id` có giá trị ở 1/4 nút (chuỗi `<tenant khác>-<mã>`, có vẻ sót lại khi chép bot): ý nghĩa Cần xác nhận.
- **CONTEXT** (Ngữ cảnh con, có `name`) — runtime `ai_analyze` giống BEGIN: `content` (prompt riêng, dài được — đã thấy ~10 nghìn ký tự chia mục `#` theo từng trạng thái kết quả tra cứu), `conditions:[{"id","type":"CUSTOM_INTENT","intent_name":"<mô tả>","percent":40,"next_node":"<id>"}]`, `customer_not_response:{"waiting_time":180,"id","prompt_end_conv":"<câu chào kết>"}`, `bot_can_not_answer:{"next_node":""}`, `vector_store_ids`, `api_knowledge_ids`. Editor: `conditions:[{"id","type":"CUSTOM_INTENT","personality":"<mô tả>"},{"id","type":"bot_can_not_answer"},{"id","type":"customer_not_response","promptEndConv","waitingTime":3,"waitingTimeUnit":"minute","repeat":{"value":"0","label":"notRepeat"}}]`; RAG riêng của ngữ cảnh khai ở `name_mappings[CONTEXT].training_data[{value:<ref_id>,label,file_type:"file",file_info}]` + runtime `ai_analyze.vector_store_ids`. Nút CONTEXT không có `next_nodes` = điểm dừng, khách tiếp tục hỏi trong ngữ cảnh đó.
- **Cần xác nhận (thấy lệch trong bot mẫu)**: CONTEXT tham chiếu `api_knowledge_ids:["<ref>"]` trong khi `bot.api_knowledge:[]`; `vector_store_ids` của CONTEXT không nằm trong `bot.vector_store.all_file_ref_ids`, `file_info.urlFile` mang tenant id khác. Chưa rõ nền tảng có chạy được tham chiếu như vậy không → khi dựng, khai Truy vấn/RAG ở top-level như mục "API Knowledge"/"RAG" rồi mới bật cho nút.
- **MULTI_CHANNEL_MESSAGE** (Gửi tin nhắn chung, tên trên palette SEND_MESSAGE) — runtime: `{"node_type":"MULTI_CHANNEL_MESSAGE","actions":[{"id","type":"TEXT","data":{"id","message_type":"TEXT","message":"<lời cố định, có {{biến}}>","payload":[],"zlp_urgency":0,"quick_reply":[]}}],"next_nodes":["<id>"]}`. Tin cố định, không qua LLM.
- **END_BOT** (Kết thúc trò chuyện) — runtime: `{"node_type":"END_BOT"}`, không `next_nodes`. MULTI_CHANNEL_MESSAGE và END_BOT **không có phần tử trong `name_mappings`** (đã thấy 22 name_mappings / 27 nodes).
- **ACTION PUSH_NOTIFICATION** (Tạo thông báo cho nhân viên) — runtime `data`: `{"title","content":"<HTML, có {{biến}}>","send_to_agent_contact":true,"agent_contact_ids":["<contact_id nhân viên>"],"agent_contact_group_ids":[],"send_to_user_owner_of_contact":false,"send_to_ticket_assignee":false,"send_to_agent_contact_make_call":false,"send_to_agent_contact_receive_conversation":false,"send_to_agent_in_session":false,"enable_platforms":["web"],"sound_noti_config":{}}`; node có `variables:[{"name":"<biến dùng trong nội dung>"}]`, `single_action:true`. Editor `datas`: `noticeEmployee/noticeTicket/noticeCustomer/noticeCall/noticeConv/noticeEmpInSession` (bool), `employee:[{value:<contact_id>,label,…}]`, `employeeGroup:[]`, `enablePlatforms:["web"]`. contact_id lấy bằng MCP `list_agents`.
- **OMI_BOT_COLLECT_INFO nhiều biến**: một case `CUSTOM_INTENT` chứa nhiều `compare_conditions` NOT_EQUAL nối AND (chỉ đi tiếp khi đủ mọi biến bắt buộc); biến tuỳ chọn không đưa vào case. `collect_variables[].option:"ENTITY"`, `save_to_conv:false`. Mô tả biến hiệu quả bắt đầu bằng "Bắt buộc."/"Tùy chọn." + quy tắc tách (vd. "trong 'từ A đến B', chỉ lấy phần A") + ví dụ thu/không thu. Một nút thu liên hệ dùng chung được nối từ nhiều nhánh.
- **Biến** `campaign.variables[].type`: `COLLECT_INFO` (biến thu), `CONTACT` (thuộc tính khách, vd. danh xưng dùng `{{tên}}` trong lời bot), `OTHER` (biến hệ thống/khác, vd. `current_date_time`; nguồn của từng biến OTHER: Cần xác nhận).
- **Cạnh sót**: sau khi sửa case trên UI, `edges.connections` có thể còn cạnh có `sourceHandle` = id case cũ không còn trong `conditions` (cùng đích với cạnh đúng). Khi dựng spec từ bot có sẵn, chỉ chép cạnh có `sourceHandle` là `"2"` hoặc id case còn tồn tại. `validate_bot.py` cảnh báo X11 và `bot_outline.py` liệt kê mục "Cạnh sót"; tham chiếu Truy vấn/RAG treo ở nút khác BEGIN → WARN X3.
