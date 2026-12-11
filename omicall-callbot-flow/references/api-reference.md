# Callbot NORMAL + Kho tri thức — API Reference

Base: `https://chatbot-gateway-v1-stg.omicrm.com/` — header `Authorization: Bearer <token>` (+ `Content-Type: application/json` cho body JSON). Tham số `?lng=vi&utm_source=web` tuỳ chọn.
Nguồn: bắt request trang Kho tri thức/editor, đọc bundle web, dữ liệu kịch bản thật; các mục ghi "đã kiểm chứng" đã chạy thật trên tenant (2026-10-22). Id trong ví dụ là giả lập.

## 1. Kho tri thức — đọc
| Method | Path | Body / ghi chú |
|---|---|---|
| GET | `callbot/intent/list-by-tenant/{tenant_id}` | toàn bộ intent (`id, code, name, is_system, system_intent_id`) |
| POST | `callbot/intent/search_v2` | `{"page":1,"size":10,"keyword":"","tenantId":"<tenant_id>"}` |
| POST | `callbot/entity-type/search` | `{"page":1,"size":100,"keyword":"","tenantId":"<tenant_id>","isSearch":true,"with_entity_data_type":true}` |
| GET | `callbot/entity-type/list-by-tenant/{tenant_id}` | entity type kèm roles |
| GET | `callbot/entity-type/system/list-all?new_prefix=false` | entity hệ thống (id hệ thống dùng cho editor COLLECT_INFO) |
| GET | `callbot/training/get/intents/entities/{tenant_id}?new_prefix=false` | intent kèm `entities[]` đã gắn trong câu huấn luyện |
| POST | `callbot/training/search_v3?page=<p>&size=100` | `{"keyword":"","tenantId":"<tenant_id>"}` — câu huấn luyện; **server trả tối đa 50/trang**, `total_items` = tổng; đếm theo intent phải duyệt hết trang |
| GET | `callbot/training/get_v2/{training_id}` | chi tiết 1 câu: `intent`, `entities[]` (`start_char`, `end_char`, `content`) |
| GET | `callbot/training/history/search?page=1&size=3` | các lần huấn luyện: `status` (`TRAINING`/`SUCCESS`), `total_trainings`, `created_date`, `last_updated_date` |
| GET | `callbot/training/history/status/{session_id}` | trạng thái 1 lần huấn luyện |

Intent hệ thống thường có (sau `training/reset`): `omi_intent_agree`, `omi_intent_deny`, `omi_intent_disagree_service`, `omi_intent_confirm_right`, `omi_intent_confirm_wrong`, `omi_intent_promise`, `omi_intent_recall`, `omi_intent_repeat`, `omi_intent_question`, `omi_intent_angry`, `omi_intent_ask_fee`, `omi_intent_name`, `omi_intent_phone`, `omi_intent_address`, `omi_intent_number`, `omi_intent_email`, `omi_intent_age`, `omi_intent_good_rating`, `omi_intent_bad_rating`, `khach_can_gap/{nhan_vien_kinh_doanh|ky_thuat_vien|ke_toan|hr}`... Entity hệ thống: `omi_entity_datetime` (id hệ thống `634d6c3042d14f7ec2df05e4`), `omi_entity_number`, `omi_entity_money`, `omi_entity_name`, `omi_entity_phone`, `omi_entity_address`, `omi_entity_email`, `omi_entity_duration`, `omi_entity_age`... Trình biên tập hiển thị mã với tiền tố `ai_` (chỉ hiển thị).

```json
{"id":"<intent_id>","tenant_id":"<tenant_id>","code":"omi_intent_question","name":"Khách đặt câu hỏi","is_system":true,"system_intent_id":"634d6c0142d14f7ec2df0073"}
{"id":"<entity_type_id>","code":"hoi_gia","name":"Hỏi giá","is_system":false,"entity_data_types":["STRING"],"system_entity_type_id":null}
```

## 2. Kho tri thức — ghi
| Method | Path | Ghi chú |
|---|---|---|
| GET | `callbot/training/reset` | **Đã kiểm chứng**: = nút "Đào tạo dữ liệu mẫu của hệ thống" (trang Kho tri thức trống). Nạp 29 intent + 13 entity hệ thống + roles + ~4.800 câu có gắn thực thể, tự huấn luyện (~10 phút). Web gọi tiếp `callbot/model/load-model`. Trên tenant đã có dữ liệu: Cần xác nhận (có thể xoá dữ liệu cũ) — chỉ dùng khi tenant trống và user đồng ý |
| POST | `callbot/training/upload_excel` | ✔ Gọi thẳng API được (12/2026; script `scripts/push_training.py`). Multipart field `excel` (.xlsx/.xls/.csv ≤5MB) → `payload.import_training_session_id`. Tạo intent/entity mới theo mã, dùng lại cái trùng mã, tính `start_char/end_char`, rồi **tự huấn luyện lại toàn bộ** |
| GET | `callbot/training/upload_excel/status/{session}` | `{"completed":true,"total":N,"successTotalRecord":N,"errorTotalRecord":0,"errCode":null}` |
| POST | `callbot/training/download_excel_template` | body `{}` → `payload.value.object_info.name`; tải công khai `https://cdn.omicrm.com<name>`. Từ 12/2026 trả `/callbot/Import_training_data_template_with_bot_content.xlsx` (thêm cột A "Bot đặt câu hỏi", câu lưu thêm `bot_content`); luôn lấy tên file từ lệnh này, không hard-code (data-rules §2) |
| GET | `callbot/training/retraining` | huấn luyện lại thủ công |
| POST | `callbot/intent/store_v2` | `{"call_bot_intents":[{"tenant_id":"<tenant_id>","code":"<code>","name":"<tên>","ordering":0}]}` |
| POST | `/callbot/entity-type/store_v2` | `{"entity_types":[{"code":"<code>","name":"<tên>","tenant_id":"<tenant_id>","ordering":0}]}` |
| POST | `callbot/entity-type/role/add` | `{"entity_type_id":"<id>","code":"<role>","name":"<tên>","ordering":0}` |
| POST | `callbot/training/store_v2` | 1 câu: `{"trainings":[{"tenant_id","ordering":0,"content","intent_id","removed_entity_ids":[],"entities":[{"role_id":null,"entity_type_id","tenant_id","start_char","end_char","variable_type":"STRING","content","ordering":0}]}]}`. Sửa câu đã có (gửi `id` + `removed_entity_ids`) **không gỡ được đoạn thực thể cũ** (server thêm bản sao, ✔ 12/2026) và mỗi lần gọi huỷ lượt huấn luyện đang chạy → sửa nhãn: xoá câu rồi nạp lại bằng Excel, gom một lần |
| POST | `callbot/{intent,entity-type,training}/delete_v2` | Xoá dữ liệu dùng chung — chỉ khi user yêu cầu; có thể bị chặn quyền. ✔ `training/delete_v2` theo `ids` xoá được (12/2026), nhưng **mỗi lần gọi sinh một lượt huấn luyện bị huỷ** (lịch sử ngập dòng CANCELED) → chỉ dùng xoá lẻ vài câu. `is_deleted_all:true` trả thành công mà **không xoá gì**. Xoá hết: nút giao diện "Đặt lại dữ liệu" (ui-recipes §4) |
| POST | `callbot/training/export_excel` | không dùng được qua API (file gửi qua thông báo) |
| — | `callbot/training/intent_entity/clone_system` | chưa rõ khác `reset` — không gọi |

Ưu tiên nhập Excel một lần thay vì `store_v2` từng câu (mỗi thay đổi đều cần huấn luyện lại).

Theo dõi sau khi nạp (✔ 12/2026): `upload_excel/status/{sid}` tới `completed` → chờ ~30 giây → `GET callbot/training/history/search?page=1&size=1` tới khi `items[0].status != "TRAINING"` và `items[0].total_trainings ==` tổng câu (`POST callbot/training/search_v3?page=1&size=1 {}` → `payload.total_items`) → `intent/suggest` có kết quả (model mới nạp xong, ~1 phút sau `SUCCESS`). Thời gian huấn luyện tăng theo cỡ dữ liệu: ~13.000 câu 19 phút, ~24.000 câu 61 phút; xoá sạch rồi nạp lại đúng bộ cũ (chỉ thêm câu bot) có lần chỉ 2–3 phút, nạp thêm câu mới lên ~14.000 câu ~18 phút (12/2026) → luôn theo dõi trạng thái, đừng đoán giờ.
- **Model mới chạy chưa** (✔ 12/2026): sau `SUCCESS`, `intent/suggest` có lúc trả rỗng, có lúc vẫn trả kết quả **model cũ** 1–2 phút → kiểm bằng vài câu canh lấy từ file vừa nạp mà model cũ đang sai (`push_training.py --expect "<câu>=<mã ý định>"`), không bằng một câu cố định.
- Đổi Kho tri thức (nạp, sửa câu `store_v2`, "Đặt lại dữ liệu") khi đang `TRAINING` → lượt đang chạy thành `CANCELED`, bắt đầu lượt mới ("Đặt lại" còn sinh một lượt `SUCCESS` 0 câu). Lưu kịch bản `add_v2` **không** sinh lượt huấn luyện. Lượt đang chạy hiện thời lượng 0 phút.
- `FAILURE` không kèm lý do (đã gặp sau ~24 phút): huấn luyện lại (`training/retraining`) với cùng dữ liệu trước, chỉ mổ xẻ dữ liệu khi lỗi lặp lại.
- Kho tri thức dùng chung cả tenant: **mỗi lúc chỉ một phiên/người** nạp hoặc xoá; ngay trước khi nạp/xoá đọc lại `search_v3` `total_items` và `training/history/search` `items[0]` (một phiên khác hoặc lệnh bị ngắt có thể đã đổi dữ liệu). Thêm tay một câu trên giao diện (kể cả trùng nguyên văn, server không chặn trùng) cũng làm huấn luyện lại toàn bộ.

## 2b. Kho tri thức — gõ thử nhận dạng (CHỈ ĐỌC, không lưu, không huấn luyện) ✔ 12/2026
| Method | Path | Ghi chú |
|---|---|---|
| POST | `callbot/intent/suggest` | `{"text":"<câu khách>"}` → `payload.intents[]` (mã, độ tin cậy) và thực thể nhận được (mã, đoạn). Cùng lệnh trang Kho tri thức dùng khi gõ câu thử. Dùng chấm bộ thử hàng loạt |
| POST | `callbot/intent/suggest_v2` | `{"text":"<câu khách>","context_text":"<câu bot vừa hỏi>","model":"auto"}` — chấm có ngữ cảnh, gần lúc chạy thật. Trả cả extractor (`qwen`) và phiên bản model |

Mô hình nhận dạng của nền tảng: LLM nhỏ (Qwen ~3B) kèm tầng Rasa. Sau `SUCCESS` cả hai trả rỗng hoặc vẫn trả model cũ ~1–2 phút (mục trên). `suggest` chịu được 32 luồng (~30 câu/giây).

**Cuộc gọi thật đi theo `suggest_v2`, không theo `suggest`** (◐ 12/2026, đối chiếu 1 cuộc gọi thật; thực thể lúc gọi thật lấy từ đâu khi Qwen không trả: Cần xác nhận):
- Khách nói "hết tiền rồi": `suggest` ra đúng ý định + thực thể, `suggest_v2` ra `nlu_fallback` (dù lớp `rasa` trong cùng kết quả báo đúng 0,99), và cuộc gọi đi đúng như `suggest_v2`. Qwen fallback cả với câu đã có nguyên văn trong Kho tri thức → tỉ lệ đo bằng `suggest` có thể cao hơn thực tế nhiều; huấn luyện thêm câu **không** sửa được lỗi fallback kiểu này (hướng khác: nhánh từ khoá trên kịch bản — chưa có mẫu JSON kiểm chứng; hoặc báo đội nền tảng).
- Qwen không trả thực thể riêng của tenant (chỉ trả bộ mã của nó: `relative_time`, …) → không học từ Kho tri thức tenant. Gỡ lỗi cuộc gọi thật: chấm lại câu khách bằng `suggest_v2` kèm `context_text` = câu bot vừa nói.
- Phản hồi `suggest_v2`: `{"intent":{"name","confidence"},"entities":[],"model":"v40","rasa":{"intent","confidence","entities"},"ms":{"qwen","tong"}}`. Kết quả lấy từ bộ nhớ đệm có `ms` = 0 (kể cả khối `rasa` cũ) → đo lại sau huấn luyện phải đổi chữ trong `context_text` và thấy `ms` > 0. Khối `rasa` không thay được kết quả `suggest`.
- `suggest` bỏ qua mọi trường ngữ cảnh gửi kèm. `suggest_v2` lưu sẵn kết quả theo cặp (câu, ngữ cảnh): chấm lại cùng đầu vào sau khi huấn luyện vẫn ra kết quả cũ; ~10 câu/giây dù tăng luồng; thỉnh thoảng trả payload rỗng/thiếu `intents` khi chạy nhiều luồng → script phải thử lại.

## 3. Kịch bản — endpoint
| Method | Path | Ghi chú |
|---|---|---|
| GET | `callbot/script/list-by-tenant/{tenant_id}` | mọi kịch bản kèm `nodes/org_nodes/connections`, `version`, `is_newest_version` |
| GET | `callbot/script/get/{id}` | chi tiết |
| POST | `callbot/script/add_v2` | multipart field `file` = JSON blob. Mới: không gửi `id/uuid`. Cập nhật: gửi **cả** `id` + `uuid` của bản mới nhất (chỉ `id` → sinh kịch bản trùng). Trả `payload.id` mới, `version` tăng. Server tạo thêm 1 id kế tiếp cùng uuid cho editor. GET sau khi lưu **luôn trả `is_publish:true`**, kể cả gửi `false` với kịch bản mới (✔ 12/2026, mọi kịch bản cố định trên tenant) → không dùng cờ này để biết nháp; chặn gọi thật bằng cách chưa gắn hotline/flow. Cập nhật kịch bản đang được gọi: bản mới có thể áp ngay cho cuộc gọi thật → báo user trước. Bấm "Cập nhật" trên giao diện kịch bản đã xuất bản: phần sửa nằm ở **id khác** (cùng uuid, `is_newest_version:false`, id trên URL) → GET đúng id đó |
| POST | `callbot/script/delete` | `{"ids":["<id>"]}` — chỉ khi user đồng ý |

## 4. Kịch bản NORMAL — runtime `nodes`
Top-level: `tenant_id, name, type:"NORMAL", variables, collect_info_variables, classifies:[{"name"}], layouts, nodes, org_nodes, connections, voice, speed, is_interrupt, parse_datetime, collect_authentication_data:"NONE", system_intent_ids:[], system_entity_type_ids:[], custom_variables:[], variables_with_order:[], variable_list:{"contact":[],"ticket":[]}` (+ `id, uuid` khi cập nhật).

Biến top-level: chiến dịch `{"field_name":"<mã>","field_code":"<mã>","type":"","is_dynamic_attribute":true,...}`; thu thập `type:"COLLECT_INFO"`; xưng hô `{"field_name":"Anh/Chị","field_code":"gender1_ai","type":"CONTACT","is_dynamic_attribute":true}`. Biến trong node: `{"field_name":"","field_code":"<mã>","field_value":"","field_type":"","type":"OTHER","is_dynamic_attribute":false}`.

- BEGIN: `{"id":"<b>","node_type":"BEGIN","next_nodes":["<staff đầu>"],"is_collapse":false}`
- STAFF: `{"id","node_type":"STAFF","template_content":"<lời>","return_template_content":"","wrong_response_content":"","customer_response_delay":10000,"variables":[...],"next_nodes":[<id các CONDITION>],"actions":[COLLECT_INFO?],"is_collapse":false,"speed":1}`. STAFF kết thúc: không `next_nodes`. STAFF nối thẳng ACTION (không chờ khách): `next_nodes:["<action>"]` (đã kiểm chứng: báo chuyển máy → TRANSFER).
- COLLECT_INFO trong STAFF: `{"id","type":"COLLECT_INFO","data":{"variables":[{"entity_type_code":"omi_entity_datetime","variable_code":"var_ngay","variable_name":"Ngày hẹn"},{"variable_code":"var_cau","variable_name":"Câu khách nói","option":"ENTIRE_USER_SENTENCE"}]}}`
- CONDITION `INTENT`: `{"id","node_type":"CONDITION","condition_type":"INTENT","intent_code":"<mã>","entity_code":"<mã>?","return_contents":[{"type":"TEXT","content":"<câu>"}],"next_nodes":["<đích>"],"variables":[...],"return_template_contents":[],"is_collapse":false}`
- `CUSTOMER_NOT_RESPONSE` (+ `customer_not_response_delay`), `CUSTOMER_RESPONSE_WRONG`, `CUSTOMER_RESPONSE`: cùng dạng, không `intent_code`.
- `KEYWORD`: `conditions[].data[].compare_conditions[{"ml_values":[[{"start_value":"<từ>","end_value":""}]],"operator":"CONTAIN","operator_type":"OR","is_dynamic_field":true}]` — chạy không cần huấn luyện. Bản giao diện lưu (GET 12/2026, chưa gọi thử): mặc định "Điều kiện VÀ" (`operator_type:"AND"`), mỗi "Trường hợp" là một danh sách con trong `ml_values` (`[[{…"A"…}],[{…"B"…}]]`); `org_nodes` `{"type":"KEYWORD","ml_values":[…],"operator":"CONTAIN","operator_type":"AND","intent":null,"entities":[],"returnContents":[]}`. Muốn một cụm khớp là đủ: chọn "Điều kiện HOẶC"; từ khoá hẹp để không bắt câu nghĩa ngược. Xét từ khoá trước hay ý định trước: Cần xác nhận.
- `IVR` (nhánh "Tương tác phím" của STAFF, GET 12/2026): runtime mỗi phím `{"node_type":"CONDITION","condition_type":"IVR","ivr_key":"1"}`, editor `conditions[].type:"IVR","ivrKey"`; bấm sai phím → `CUSTOMER_RESPONSE_WRONG`, không bấm → `CUSTOMER_NOT_RESPONSE` (`customer_not_response_delay`, ví dụ 5000). `verify_callflow.py` nhận nhánh này (thử trên dữ liệu giả, chưa chạy trên bản GET thật có IVR); `build_callflow.py` chưa sinh được → dựng trên giao diện rồi GET.
- `FROM_SYSTEM` (node riêng, rẽ theo biến): `{"node_type":"CONDITION","condition_type":"FROM_SYSTEM","next_nodes":["<nhánh còn lại>"],"conditions":[{"id","name","operator_type":"AND","next_nodes":["<đích>"],"data":[{"type":"COMPARE","compare_conditions":[{"target_type":"CUSTOM_COMPARE","field_code":"<id ngẫu nhiên>","content":"{{var_x}}","operator":"EQUAL","values":[{"start_value":"1","end_value":""},{"start_value":"một","end_value":""}],"operator_type":"OR","is_dynamic_field":false,"pos":null}]}],"data_random":null,"allocation":null,"iteration_config":null,"execute_for_exist":false}]}` — operator khác: `GT`, `LTE`, `NOT_EQUAL`...; với biến ngày thu được có biến tính sẵn `{{diff_days_<mã biến>}}`.
- ACTION: `{"id","node_type":"ACTION","actions":[...],"next_nodes":["<tiếp>"]?,"variables":[],"is_collapse":false}`; action:
  - `ADD_CLASSIFY` `{"data":{"ids":["<nhãn>"]}}` (nhãn khai báo top-level `classifies`)
  - `TRANSFER_CALL` `{"data":{"actionType":"Extension","ids":["<agent_id>"],"sip_number":"<máy lẻ>","transfer_collected_info":true,"transfer_customize_info":false}}` (nhóm: `actionType:"Ring_group"`)
  - `PUSH_NOTIFICATION`: runtime `data` như nhánh `PUSH_NOTIFICATION` trong `scripts/build_callflow.py` (`title`, `content`, `agent_contact_ids`, `enable_platforms:["web"]`, các cờ `send_to_*`); bản editor (org) chưa kiểm chứng → GET lại và soát trên editor.
  - `SEND_WEBHOOK` chỉ gửi khi cuộc gọi đi tới nút có hành động → đặt ngay trước mọi điểm kết thúc, mỗi cuộc gửi đúng một lần; khách cúp giữa chừng/không nghe máy thì không gửi gì (suy ra, chưa kiểm) → kết quả đó lấy từ trạng thái cuộc gọi ở flow.
- `SEND_WEBHOOK` (hành động "API": callbot cố định tự gọi API, ví dụ POST kết quả cuộc gọi về webhook OMIFlow) [verify JSON: GET 12/2026 sau khi dựng trên UI, đã lưu qua `add_v2` cho nhiều kịch bản; chưa gọi thử]: runtime `{"type":"SEND_WEBHOOK","data":{"url","method":"POST","headers":[{"id","key":"Content-Type","value":"application/json"}],"body_type":"raw","param_type":"json","body_json":"<chuỗi JSON, dùng {{biến}}>"}}`. Biến dùng trong body (biến khách như `{{phone_number}}`, thuộc tính tuỳ chỉnh `{{<code10>}}`, biến thu thập) phải khai ở `variables` cấp kịch bản (`{"field_name","field_code","field_value":"","field_type","type":"CONTACT","is_dynamic_attribute":true}`). Gửi đủ mọi trường mà flow nhận ghi đè, kể cả rỗng (OMIFlow: biến thiếu xoá trắng trường chữ). Thứ tự dựng: `build_callflow.py` → thêm hành động → xếp layout (nút cao thêm).
  - `ADD_TICKET`, `ADD_CONTACT` + `ASSIGN_AGENT_CONTACT`, `HOLDING_CALL`: chưa có JSON đã kiểm chứng ở skill nào → dựng trên UI rồi GET lại (Cần xác nhận cấu trúc trước khi sinh bằng script).

### Bóc ngày giờ (DETECT TIME) và biến tính sẵn của biến ngày
Nguồn: quy tắc nền tảng người dùng cung cấp 11/12/2026, chưa tự gọi thử. Áp cho biến thu bằng thực thể `omi_entity_datetime` (COLLECT_INFO, mã biến ví dụ `zUEQk399rB`).
- `{{format_<mã biến>}}`: chữ khách nói đổi ra ngày `dd/mm/yyyy` (hôm nay 06/03/2026, "ngày mai" → `07/03/2026`).
- `{{diff_days_<mã biến>}}`: số ngày từ hôm nay tới ngày bóc được (hôm nay = 0, ngày mai = 1); **không nhận ra ngày → `-1`**. Dùng trong `FROM_SYSTEM` để rẽ nhánh: `EQUAL 0` = hứa hôm nay, `GT 0` = ngày khác, `EQUAL -1` = không có ngày.
- Chữ mơ hồ quy về mốc cố định:

| Loại | Chữ → mốc |
|---|---|
| Buổi → giờ | sáng / buổi sáng 7h · trưa / buổi trưa 11h · chiều / buổi chiều 13h · xế 13h · tối / buổi tối 19h · đêm, nửa đêm, khuya 23h · rạng sáng 1h |
| Vị trí trong tuần → thứ | đầu tuần thứ 2 · giữa tuần thứ 4 · cuối tuần thứ 7 · hết tuần chủ nhật |
| Vị trí trong tháng → ngày | đầu tháng ngày 1 · giữa tháng ngày 15 · cuối tháng ngày 25 |

- Hệ quả khi dựng nhánh: "bây giờ" và "chiều nay" đều ra `diff_days = 0`, nên nhánh "nói ngay" phải tách bằng ý định/từ khoá, không bằng `diff_days`. Bảng gốc ghi "nữa đêm" (sai chính tả); chữ STT "nửa đêm" có khớp không: Cần xác nhận.
- Cần xác nhận: "hôm qua" (thật là -1) có lẫn với "không nhận ra" (-1) không, mốc quá khứ có ra số âm không; mốc đã qua trong kỳ ("cuối tháng" khi đã qua ngày 25, "đầu tuần" khi đang thứ 6) lấy kỳ sau hay ra số âm; chữ ngoài bảng ("sau tết", "mấy bữa nữa", "khi có lương", "tuần tới") ra gì.

### Số lần trả lời/nhắc của nhánh (đã đối chiếu kịch bản thật)
Runtime không có trường lặp: **số câu trong `return_contents` = số lần bot trả lời/nhắc**; dùng hết thì lần sau đi `next_nodes`. Nhánh có câu trả lời **luôn có `next_nodes`** (kịch bản thật không có ngoại lệ). Editor ghi kèm: INTENT có N câu → `"repeat":{"label":["times",{"t":"l","n":N-1}],"value":"N"}`; INTENT không câu → `{"label":"notRepeat","value":"0"}`; NOT_RESPONSE → `{"label":["times",{"t":"l","n":0}],"value":"1"}`; RESPONSE_WRONG → `"repeat":0` (số).

## 5. Kịch bản NORMAL — editor `org_nodes` + `connections`
`scripts/build_callflow.py` sinh toàn bộ mục này; dùng builder thì không cần đọc. Chỉ đọc khi sửa tay hoặc dựng loại chưa có trong builder (`references/node-status.json`).
- org types: `BEGIN`, `STAFF`, `ACTION`, `CONDITION` (chỉ node FROM_SYSTEM riêng), `COLLECT_INFO`. Nhánh INTENT/hệ thống của STAFF **nằm trong** `org_nodes[STAFF].data.conditions[]` (id = id node CONDITION runtime) → số org ít hơn nhiều so với nodes.
- org STAFF: `{"id","type":"STAFF","width":332,"height","position":{"x":"<str>","y":"<str>"},"data":{"type":"STAFF","id","name","content","subContent","typeSay":"text","audio_file":null,"speed":{"label":"speedRead.normal","value":1},"notResponseTime":10000,"responseTime":10000,"count":1,"variables":[{"variable":"<mã>","selected":{}}],"objVariables":{"<mã>":""},"collectionInfo":[...],"conditions":[...],"collapseObj":{"NEXT_STEP":{"isCollapse":false},"<cond id>":{"isCollapsible":true,"isCollapse":false},"CUSTOMER_NOT_RESPONSE":{"isCollapse":false},"CUSTOMER_RESPONSE_WRONG":{"isCollapse":false},"COLLECT_INFO":{"isCollapsible":true,"isCollapse":false}},"pos":{"x","y","h"},"oldIdIem":{},"activeIdx":0,"isCallBot":true,"dataRpNumStep":[]}}`
- Biến xưng hô trong org: `{"variable":"gender1_ai","selected":{"attributeType":"CONTACT","showTooltip":"c_config/ai.genderAiTip","label":[["gender1"]," (?)"],"value":"gender1_ai","desc":"{{gender1_ai}}"}}`, `objVariables.gender1_ai=[["gender1"]," (?)"]`. Editor hiển thị thành thẻ "Anh/Chị".
- `data.conditions[]`:
  - COLLECT_INFO `{"conditionId":"<id>","id":"COLLECT_INFO","type":"COLLECT_INFO"}`
  - INTENT `{"id":"<cond id>","type":"INTENT","intent":{"id":"<intent_id>","value":"<intent_id>","code","label","name","isTenantIntent":true,"isSystem":true,"systemIntentId","tenantId"},"returnContents":[{"type":"text","content"}],"repeat":{...},"entities":[],"keywords":[],"isErrorAudio":false}`; có thực thể thêm `"applyEntity":true,"responseWrongCollectionInfo":{"code","entityCode","id":"<entity_type_id>","value":"<entity_type_id>","label":"<tên>","isTenantEntity":true,"isSystem":false,"desc":"{{<mã>}}"}` (editor hiển thị "Khách đặt câu hỏi, <tên thực thể>")
  - NOT_RESPONSE `{"id":"CUSTOMER_NOT_RESPONSE","type":"CUSTOMER_NOT_RESPONSE","conditionId":"<id runtime>","returnContents":[...],"repeat":{...},"customerNotResponseDelay":10000,"isErrorAudio":false}`
  - RESPONSE_WRONG `{"id":"CUSTOMER_RESPONSE_WRONG","type":"CUSTOMER_RESPONSE_WRONG","conditionId":"<id runtime>","returnContents":[...],"repeat":0,"textSayRespWrong":"","isErrorAudio":false}`
- `collectionInfo[]`: thực thể `{"entityCode":"omi_entity_datetime","variableName","variableCode","label":"Thời gian ngày tháng","value":"<system_entity_type_id>"}`; nguyên câu `{"variableName","variableCode","keyIcon":"communicate","label":"c_config/ai.allCustomersSay","value":"ENTIRE_USER_SENTENCE"}`.
- org COLLECT_INFO: node riêng id `<staff_id>COLLECT_INFO`, `data:{"type":"COLLECT_INFO","collectionInfo":[...],"objVariables":{...},"variables":[],"count":1,"collapseObj":{"NEXT_STEP":{"isCollapse":false}}}`.
- org ACTION: `data:{"type":"ACTION","name","actions":[{"datas":{...},"id","type"}],...}` + `orgDatas:[{"datas","id","type"}]` (ADD_CLASSIFY `datas:{"ids":[nhãn]}`; SEND_WEBHOOK `data.actions[].datas:{"paramType":"json","headers","variables":[{"id","type":{"label":"Text","value":"text"},"value":"","key":""}],"method":"POST","bodyJson":{"text":"<body>"},"url"}`, `orgDatas[].datas` giống nhưng thêm `"bodyType":"raw"` và dùng `listVariable` thay `variables`; TRANSFER `datas:{"actionType":"Extension","selected":"<agent_id>","isTransferCollectedInfo":true,...}`, `orgDatas[].datas.selected` = object nhân viên `{"sipNumber","fullName","label":"<ext> - <tên>","contact_id","value":"<agent_id>","email","gender","avatar"}`).
- org CONDITION (FROM_SYSTEM): `data:{"type":"CONDITION","actionType":"CONDITION","name","description","conditions":[{"id","name","operator_type","next_nodes","data":[...]}]}` + `orgDatas:[{"id","operatorType":"AND","datas":[{"isComparison":true,"fieldCode","values","targetType":"CUSTOM_COMPARE","label":"custom","value":"custom","content":"{{var_x}}","operator":"=","operator_type":"OR"}]}]`.
- Connections `{"source","sourceHandle","target","targetHandle":"1","type":"custom","animated":false,"style":{"strokeWidth":3,"stroke":"#1e3150"},"id":"reactflow__edge-<source><handle>-<target>1"}`:
  - BEGIN → bước đầu: handle `"1"`. STAFF nhánh INTENT: handle = id điều kiện. Hệ thống: handle `CUSTOMER_NOT_RESPONSE`/`CUSTOMER_RESPONSE_WRONG` + `"conditionId"`. ACTION/STAFF→ACTION/FROM_SYSTEM còn lại: handle `"2"`. FROM_SYSTEM nhánh: handle = id điều kiện. STAFF → COLLECT_INFO: handle `COLLECT_INFO`, `"animated":true`, + `conditionId`.

## 6. Checklist sau mỗi lần lưu (GET lại)
Tự động: `scripts/verify_callflow.py <bản GET>.json --sent payload.json --context tenant_context.json --mode post --base <bản mới nhất trước khi sửa>.json` (mã C1..C7 dưới đây; X<n> là mục bổ sung: X3 còn placeholder `<...>`, X4 chỉ có một trong id/uuid, X5 số node/dây lệch payload đã gửi). `omi_save.py` tự chạy lệnh này sau khi lưu, chuyền `--context` khi được truyền `--context`, và với `--update` chuyền `--base <file --base>` hoặc `--base-version <version bản mới nhất ở bước guard>`. Quên `--context` → C4 chỉ ra WARN; chạy lại tay đủ tham số trên bản GET đã lưu (`*_get_<id>.json`).
1. **C1** `next_nodes` mọi node trỏ tới node tồn tại; mỗi CONDITION của STAFF có trong `org_nodes[STAFF].data.conditions`.
2. **C2** Nhánh có `return_contents` đều có `next_nodes`; hỏi đáp/lặp lại/phản hồi sai trỏ bước báo chuyển (script in WARN, soát theo spec); repeat editor khớp số câu.
3. **C3** Mỗi STAFF chờ khách có NOT_RESPONSE + RESPONSE_WRONG; STAFF kết thúc không `next_nodes`.
4. **C4** Mọi `intent_code`/`entity_code` có trong Kho tri thức; huấn luyện mới nhất `SUCCESS`.
5. **C5** TRANSFER có `ids` nhân viên khác rỗng; `transfer_collected_info:true`.
6. **C6** Biến `{{...}}` khai báo ở node và top-level; không còn "anh/chị" trong lời (dùng `{{gender1_ai}}`).
7. **C7** `connections` khớp `next_nodes`; `version` tăng, `is_newest_version:true`.
8. **C8** (chỉ WARN) lời thoại cho giọng đọc: không ký hiệu, không chữ số, câu không quá dài.
