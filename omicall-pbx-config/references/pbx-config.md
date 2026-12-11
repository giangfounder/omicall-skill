# OMICall — Cấu hình tổng đài (dùng chung mọi tenant)

Nhãn nguồn: **✔ UI 10/2026** = đã xem trên giao diện một tenant thật (chỉ xem, không lưu); **[API công khai]** = tài liệu `api.omicall.com` (Public API, xác thực bằng apiKey của doanh nghiệp); **[MCP]** = mô tả công cụ `omicall-mcp`, chưa đối chiếu. Giá trị cụ thể (đầu số, máy lẻ, tên nhóm) luôn tra trong tenant.

## 1. Bản đồ màn hình ✔ UI 10/2026
Cấu hình → **Tổng đài**:
| Mục | Đường dẫn | Dùng để |
|---|---|---|
| Danh sách đầu số | `/config/switchboard/sip-number/all` | hotline: loại (Cố định, Di động, 18xx, 19xx, Đầu số ngoài), nhà cung cấp, tag, trạng thái, **ngày hết hạn**; lọc "Đầu số có vấn đề" |
| Kịch bản cuộc gọi | `/config/switchboard/call-script/list` | định tuyến cuộc gọi vào (mục 4); mỗi kịch bản có "Số nội bộ đại diện" |
| Nhóm nội bộ | `/config/switchboard/internal-group/list` | nhóm đổ chuông nhân viên (mục 3); có số nội bộ riêng |
| Nhóm bên ngoài | `/config/switchboard/outer-group/list` | đích chuyển ra số ngoài (chi tiết: Cần khảo sát) |
| Tương tác phím | `/config/switchboard/key-interaction/list` | IVR (mục 5); có số nội bộ riêng |
| Số nội bộ | `/config/switchboard/internal-number/list` | máy lẻ của nhân viên |
| Lời chào | `/config/switchboard/greeting/list` | file âm thanh (mục 2) |

Cấu hình → Doanh nghiệp → **Cuộc gọi** (`/config/company/call/list`) ✔: ưu tiên gọi nội mạng, ưu tiên gọi ra theo quốc gia, **chặn cuộc gọi** đi/đến, **Mục đích cuộc gọi** (nhân viên chọn trước khi gọi; dùng cho tiêu chí AI — `omicall-ai-insight`), random đầu số gọi ra, hạn mức cuộc gọi, **Truy vấn mở rộng** (hệ thống gọi truy vấn khi nhân viên gọi, kết quả hiện ở cửa sổ cuộc gọi — cách đưa dữ liệu hệ thống ngoài lên màn hình gọi mà không cần OMIFlow; cấu hình: mục 9b).

## 2. Lời chào ✔ UI 10/2026
- Bốn nguồn (tab): **Tải lên** (file ghi âm), **Robot đọc** (TTS), **AI Callbot**, **Khác**. Danh sách có thời lượng và phân loại.
- Lời chào dùng ở: nhạc chờ của Tương tác phím, thành phần "Lời chào" trong kịch bản cuộc gọi, hành động "Lời chào" của một phím.
- [MCP] bản 1.4.0 đã bỏ `generate_tts_audio` (tạo lời chào: API ngay dưới hoặc giao diện); nghe thử: `text_to_speech` (có tính phí); giọng `northern_female_ngocanh`, `southern_male_tienhuy`, `northern_male_anhkiet`, `southern_female_khangan`.
- **Tạo lời chào giọng Việt bằng API ✔ 11/2026** (tab "Robot đọc" = `formality_code: call_bot`; tab "Khác" chỉ là Custom AI; `greeting/text_to_speech_v2` của pbx lỗi -9999 vì là đường cũ): (1) danh sách giọng `POST chatbot /bot-accent/list-all` (vi: `northern_female_ngocanh`, `southern_male_tienhuy`, `northern_male_anhkiet`, `southern_female_khangan`; còn giọng mm/ht, bỏ qua); (2) `POST ai /ai/request` body `{url:"https://tts-api-v1-stg.omicall.com/v1/tts", body:{speed:1, speaker_id, text}, method:"POST"}` → `payload.data.{url, audioDuration}`; (3) `POST pbx /greeting/add` body `{description:null, file_upload_type:"callbot", content, speed, voice:<speaker_id>, formality:"Robot đọc", formality_code:"call_bot", greeting_name, recording_file:<url bước 2>, duration:<audioDuration>}` → `payload._id`. Không giới hạn 300 ký tự (menu 330 ký tự vẫn đọc được).
- Nội dung lời chào lấy từ tài liệu khách; không có thì soạn nháp, ghi "Cần xác nhận".
- Lời chào menu TTS dài (~19 giây) được mở đầu bằng một chuỗi dấu chấm để không mất chữ đầu khi phát (◐ 16/11/2026, áp dụng trên đầu số demo; nghe đối chứng có/không dấu chấm: Cần xác nhận).

## 3. Nhóm nội bộ (nhóm đổ chuông)
- ✔ UI: danh sách có Tên nhóm, Số nội bộ, số Nhân viên. Tenant mới có sẵn "Nhóm nhân viên mặc định" và kịch bản "Chuyển đến nhóm nhân viên mặc định".
- [API công khai] `POST /api/call_center/internal_group/add`: bắt buộc `group_name`, `strategy` (`enterprise` đổ đồng loạt / `rollover` lần lượt / `random` ngẫu nhiên), `sip_members`, `timeout`; tuỳ chọn **hàng đợi** `call_queue_config {enable, is_in_call, is_offline, waiting_time}`. Nguồn: https://api.omicall.com/omicall-api/call-center
- Chọn chiến lược: ít người, ai rảnh nghe → `enterprise`; có người trực chính → `rollover`; chia đều → `random`. Bật hàng đợi khi cao điểm vượt số nhân viên.

## 4. Kịch bản cuộc gọi (định tuyến gọi vào) ✔ UI 10/2026
- Mỗi kịch bản = danh sách **Thành phần** kéo thả được. Quy tắc trên giao diện: **tối đa 3 tiêu chí, luôn đứng đầu**; sau đó là **lời chào** và **hành động chuyển tiếp**; không thêm được thành phần sau một hành động chuyển tiếp hoặc **hộp thư thoại** (thành phần cuối).
- Hành động chuyển tiếp thấy được trên tenant khảo sát: chuyển tới Nhóm nội bộ (kịch bản mặc định) và **Chuyển tiếp đến kịch bản AI Callbot** (callbot nghe máy). Danh sách đầy đủ loại thành phần: Cần khảo sát (có thể giống bộ hành động của phím ở mục 5, chưa kiểm).
- **Gắn lại callbot vào kịch bản trên giao diện** (✔ UI 11/2026; đường API `call_script/update` ở mục 7): chọn lại cùng tên callbot không được tính là thay đổi. Phải bấm x gỡ thành phần → Thêm thành phần → "Chuyển tiếp đến kịch bản AI Callbot" (tự lấy bản mới nhất) → Cập nhật → hộp "Xác nhận" hiện chậm khoảng 2 giây, đọc lại trước khi bấm, tránh bấm nhầm hộp "Mọi thay đổi có thể không được lưu". Xong chạy `../omicall-assistant/scripts/check_callin.py`.
- **Giờ làm việc không nằm trong kịch bản** mà ở đầu số (mục 7: `working_days` chọn kịch bản theo ngày/khung giờ). Loại tiêu chí của kịch bản (khách VIP, người phụ trách…): Cần khảo sát. [MCP] `create_script` (đã bỏ ở bản 1.4.0) từng gợi ý `criteria_type` 2 = nhân viên phụ trách, 3 = khách gọi lại, 4 = khách gọi nhỡ — chưa đối chiếu.
- Gắn vào đầu số: [API công khai] `POST /api/call_center/hotline/update` — **`call_script` là kịch bản gọi vào mặc định**; `extensions`/`group_ids` chỉ là **quyền dùng đầu số để gọi ra**, không định tuyến gọi vào; `allow_call_in`, `allow_call_out`, `access_type`. `/hotline/extension/update` gán đầu số cho từng máy lẻ theo chiều in/out.

## 5. Tương tác phím (IVR) ✔ UI 10/2026
Form chỉnh sửa:
- **Tên**, **Nhạc chờ bắt đầu** (lời chào)*, **Số lần cho phép nhấn sai phím***, **Nhạc chờ khi nhấn sai phím**, **Thời gian chờ*** (giây), **Nhạc chờ khi trở lại tương tác này** (khi IVR lồng nhau quay về).
- Công tắc **"Chuyển tiếp cuộc gọi đến nhân viên khi nhấn đúng số nội bộ"** (khách bấm thẳng máy lẻ; đừng bật nhầm).
- **Kịch bản kết thúc**: khi không bấm hoặc sai quá số lần → chọn hành động (mặc định "Không hành động").
- **Kích hoạt Webhook** + **URL nhận kết quả từ hook** (URL trigger API của OMIFlow). Webhook gửi `digits`, `customer_phone`, `ct_transaction_id`; phím có thể ghi `"2"` hoặc `"02"`.
- **Thao tác phím**: mỗi dòng Phím → Kịch bản. Sáu loại hành động: **Không hành động**, **Chuyển cuộc gọi** (→ Nhóm nội bộ / Nhóm bên ngoài / Nhân viên), **Kịch bản AI Callbot**, **Tương tác phím** (IVR con), **Lời chào** (phát một file), **Hộp thư thoại**.

[API công khai] `POST /api/call_center/key-interaction/add`: bắt buộc `script_name` (không trùng), `max_failure`, `time_out`, `scripts` (danh sách phím), `greeting_id` (phải upload audio trước); tuỳ chọn `invalid_sound_id`, `action`/`action_type` (`Ring_group`, `Ivr_menu`, `Recording`) cho trường hợp không bấm/sai quá lần.

Gotchas ✔:
- Ô URL webhook **không lưu được khi flow đích còn nháp** (Cập nhật không báo lỗi, ngày sửa đổi không đổi) → user Xuất bản flow trước, gắn sau, tải lại để kiểm. Id/URL webhook: `omicall-omiflow/references/api-reference.md` mục *Ba loại id và URL webhook* (trước khi gắn: `flow_outline.py --list` rồi GET lại `kick_off.id`).
- Gõ xong ô nhập phải click ra ngoài rồi mới bấm Cập nhật.
- Chọn thử trong danh sách hành động **đã đổi giá trị trên form** dù chưa lưu → khảo sát xong bấm **Đóng**, mở lại danh sách kiểm cột "Ngày sửa đổi" không đổi.

## 6. Gọi tự động (Autocall) dùng lại khối tổng đài [API công khai]
- `POST /api/v2/auto-call/direct-call` (gọi ngay, không tạo phiên; `phoneNumbers`, `scripts`, `sipNumbers`, tuỳ chọn `httpCallback`) và `POST /api/v2/autoCall/executeByPhone` (tạo phiên: `sendTime`, `numberCallPerTime` ≤ CCU gói, `durationOfEachCall`, `maxRetryOfDetail`, `retryAfterSeconds`, `autoPause` khi hết nhân viên rảnh — chỉ với kịch bản chuyển vào nhóm nội bộ).
- Bước kịch bản: `recording` (lời chào), `textVariable`/`callBotTextVariable` (TTS có biến), `ivrMenu` (số nội bộ của một Tương tác phím), `ringGroup` (số nội bộ của nhóm nội bộ) → một chiến dịch gọi ra có thể đọc thông báo, cho bấm phím, rồi chuyển vào nhóm. Nguồn: https://api.omicall.com/omicall-api/autocall/goi-tu-dong-thong-thuong-api-v2
- Trong OMIFlow cùng năng lực này là nút Marketing `AUTOCALL` (`omicall-omiflow` `node-condition.md` 2.6).

## 7. Đọc hiện trạng — bằng API, không mở giao diện
`python <thư mục skill>/scripts/config_survey.py --out <scratch>/tenant_context.json --domain <domain>` → khoá `pbx` (đầu số + giờ làm việc, kịch bản cuộc gọi, Tương tác phím, nhóm nội bộ/bên ngoài, lời chào). Công cụ tổng đài của MCP (`list_groups`, `list_ivr`, `list_scripts`, `list_audio`, `list_hotlines`, `list_eval_criteria`) 10/2026 từng trả 404 trên tenant miền `.omicrm.com`; từ MCP 1.4.0 đã chạy (`omi-mcp-tools.md` mục 2, ✔ 18/11/2026) — 404 thì đăng nhập lại MCP rồi thử, vẫn lỗi mới không dùng. Public API (mục 3–6) cần **apiKey của doanh nghiệp**: bí mật, agent không tự lấy hay nhập.

### API nội bộ của giao diện (token phiên, host `pbx-v1-stg.omicrm.com`, ✔ GET 10/2026)
| Đối tượng | Đọc | Ghi (chỉ khi user đồng ý từng việc; dòng không ghi ✔ = mới thấy trong mã giao diện, chưa chạy) |
|---|---|---|
| Đầu số | `GET public_number_of_tenant/list_active` → `payload.items[]` | `public_number_of_tenant/update/with_set_job_v2/<id>` (chưa chạy) |
| Kịch bản cuộc gọi | `GET call_script/get?page=0&size=0` → `payload.items[]` (hoặc `POST call_script/getV2?page=&size=`) | `call_script/add` ✔ 11/2026 (mục 9); `call_script/update/<id>` ✔ 13/11 và 16/11/2026 (mục 9) |
| Tương tác phím | `POST key_interactive_script/get/list` body `{}`; `GET key_interactive_script/get/id/<id>` | `key_interactive_script/add`, `…/update/<id>` ✔ 11/2026 (mục 9) |
| Nhóm nội bộ | `POST internal_group/get/list`; `…/get/id/<id>` | `internal_group/add` ✔ 11/2026 (mục 9, bắt buộc ≥1 thành viên); `…/update/<id>` ✔ (mục 9b: gửi cả object GET) |
| Nhóm bên ngoài | `POST outer_group/get/list` | `outer_group/add` (chưa chạy) |
| Lời chào | `POST greeting/get/list` | `greeting/add` ✔ 11/2026 (mục 2); `greeting/text_to_speech_v2` lỗi -9999 (đường cũ), không dùng |

Xoá (`…/delete/<id>`, `…/delete_many`) không bao giờ gọi.

Khuôn dữ liệu đáng nhớ:
- **Giờ làm việc nằm ở đầu số**: `configs = {allow_call_in, allow_call_out, default_script, working_days[], special_days[]}`; mỗi `working_days[i] = {weekday (2 = Thứ 2…; mã Chủ nhật: Cần xác nhận), type ("full_day" hoặc theo khung giờ), script, time_frames[{from, to, script}]}`. Định tuyến theo giờ = **mỗi ngày/khung giờ chọn một kịch bản cuộc gọi**; ngày lễ ở `special_days`. Đây là chỗ cấu hình "ngoài giờ → hộp thư thoại / callbot". Đã thấy (✔ đọc 11/2026): `type: "time_frame"`, `weekday` nhận đủ 1…7, `from`/`to` là chuỗi `"HH:MM"` (khác điều kiện `TIME_FRAME` của OMIFlow dùng epoch ms), một ngày có thêm khung `from: ""`, `to: ""` trỏ cùng kịch bản với `script` cấp ngày (hiểu là kịch bản cho phần giờ còn lại: Cần xác nhận). Đã thấy đầu số có `default_script: null` trong khi `working_days` chọn đủ kịch bản: không báo là "chưa gắn kịch bản" (chưa gọi thử để kiểm định tuyến thật).
- Kịch bản cuộc gọi: `{script_name, extension (số nội bộ đại diện), enable_criteria, criterias[], scripts[{order, action_type, action_id, callbot_script_uuid}]}`; `action_type` đã thấy `Ivr_menu`, `Callbot`, `Ring_group`; mã giao diện còn có `Recording`, `Voice_mail`. Bước `Callbot` lưu cả `action_id` (id bản đã xuất bản, đổi sau mỗi lần xuất bản) lẫn `callbot_script_uuid` (không đổi): khi `action_id` không còn trong danh sách kịch bản callbot thì dò bản mới nhất theo uuid (`check_callin.py` làm việc này).
- Tương tác phím: `{script_name, script_number, greeting_id, greeting_short_id, time_out, max_failure, invalid_sound_id, action_type/action (kịch bản kết thúc), ivr_direct_menu_dial (chuyển khi bấm đúng số nội bộ), webhook{url, enable}, scripts[{ivr: "<phím>", action_type, action}]}` — **phím nằm ở `ivr`**, trường `key` để trống. `action_type` của phím: `Recording` (lời chào), `Callbot`, `Ring_group`, `Ivr_menu`, `Voice_mail`.
- Nhóm nội bộ: `{group_name, group_number, strategy, members[{agent_id, contact_id, order, timeout}], timeout, call_queue_config, max_wait_time, ring_back_id, is_forward_to_user_owner, is_forward_to_outer_group, outer_group_id, target_timeout_type, target_timeout, enable_criteria, criterias, repeat_config, agent_tags, agent_groups}` — có chuyển cho người phụ trách khách, chuyển sang nhóm bên ngoài, đích khi hết giờ chờ.
- Lời chào: `formality_code` `upload_file` | `call_bot` | (TTS), `content`, `voice`, `speed`, `duration`.

## 8. Kiểm thử
- Sau khi tạo: mở lại từng màn hình, đối chiếu từng phím, thành viên nhóm, lời chào, kịch bản gắn đầu số.
- Gọi thử chỉ khi user đồng ý và đưa số; xem Lịch sử cuộc gọi (đường đi, phím đã bấm); flow nhận webhook TTP → tab Lịch sử của flow.
- Gọi thử callbot không cần gắn hotline: tạo kịch bản cuộc gọi thử (`call_script/add` với bước `Callbot`, mục 9) rồi gọi máy lẻ 7 chữ số nó trả về (`omicall-callbot-gen-ai` `webcall-test.md`); cần user duyệt, xong thì xoá kịch bản thử. [đã kiểm 12/2026]
- Báo lỗi cuộc gọi cho OMI cần gửi: email nhân viên thực hiện, SĐT gọi ra/vào hoặc Call ID, thời gian (ngày giờ phút), mô tả, ảnh hoặc video. Lấy nhanh: Lịch sử cuộc gọi → chuột phải vào cuộc gọi → Thông tin cuộc gọi → chụp màn hình (theo user mô tả, Cần xác nhận). Lỗi hệ thống (Ticket, Khách hàng, Đa kênh): email nhân viên, tính năng và thao tác dẫn tới lỗi, ảnh hoặc video.
- Lỗi rè, giật: theo tài liệu kiểm tra tín hiệu mạng của OMI, chạy `ping <IP tổng đài OMI> -t` liên tục 3 phút; đạt khi không có "Request timed out" và cột time thấp, đều (tài liệu không đưa ngưỡng số, không tự điền). Khuyến nghị: ưu tiên dây mạng, không tải file nặng trong giờ trực, trình duyệt chỉ mở 5–10 tab, khởi động lại đầu ca. IP để ping có giống nhau cho mọi tenant: Cần xác nhận.

## 9. Cấu trúc thật của Tương tác phím (✔ UI + API 11/2026, tenant .omicrm.io)
- Lưu: `POST pbx/key_interactive_script/add` (body bắt từ giao diện), sửa `POST …/update/<id>` (thành công trả `status_code` 9999 kèm bản ghi).
- Body: `{script_name, max_failure, time_out, greeting_id, invalid_sound_id, greeting_short_id, action, action_type, ivr_direct_menu_dial:"false", webhook{enable,url}, scripts[{ivr:"<phím>", action_type, action}]}`.
- Phím → bot: `action_type:"Callbot"`, `action` = **id** kịch bản callbot (`id` của `GET chatbot/callbot/script/list-by-tenant/<tenant>`, không phải uuid). Phím → nhóm: `Ring_group` + id nhóm nội bộ. Phím nghe lại: `Ivr_menu` + id chính menu. `action`/`action_type` ở gốc = kịch bản kết thúc (không bấm/quá số lần sai).
- Form giao diện: nhấn "+" thêm dòng phím; dòng đầu trống `ivr:""` là dòng mặc định. Lời chào (ba ô nhạc chờ) chỉ chọn từ danh sách Lời chào có sẵn; form Lời chào "Khác" chỉ có giọng tiếng Anh (Roger, Sarah…).
- Nhóm nội bộ: `internal_group/add` bắt buộc ≥1 thành viên.
- Kịch bản cuộc gọi (✔ API 11/2026): `POST pbx/call_script/add` body `{script_name, enable_criteria:false, criterias:[], scripts:[{order:0, action_type:"Ivr_menu", action_id:"<id Tương tác phím>"}]}` → trả `_id` và `extension` (số nội bộ đại diện); thành công `status_code` 9999. Gắn đầu số vẫn là bước riêng. Bước Callbot: `scripts:[{order:0, action_type:"Callbot", action_id:<id bản callbot mới nhất>, callbot_script_uuid:<uuid>}]` (✔ API 12/2026).
- **Đổi Callbot cho đầu số** (✔ API 11/2026, user duyệt cổng gắn số): `POST pbx/call_script/update/<id kịch bản cuộc gọi>` body `{script_name, enable_criteria:false, criterias:[], scripts:[{order:0, action_type:"Callbot", action_id:"<id bản callbot mới nhất>", callbot_script_uuid:"<uuid>"}]}` → `status_code` 9999. Lưu bản GET cũ trước để chuyển lại; mỗi lần lưu/xuất bản callbot id đổi → cập nhật lại bước này rồi chạy `../omicall-assistant/scripts/check_callin.py`.

## 9b. Truy vấn mở rộng: tra hệ thống ngoài theo SĐT gọi đến, hiện cho nhân viên (✔ dựng 16–17/11/2026; ✔ cuộc gọi vào thật: khung "Truy vấn mở rộng" hiện kết quả ngay lúc đổ chuông, API ngoài trả ~2,5 giây)
- Giao diện: `/config/company/call/list` → "Truy vấn mở rộng" → Chỉnh sửa → Thêm mới; 4 kiểu: Liên kết, Văn bản, API, Website. Kiểu Website (form "Cập nhật", ✔ ảnh giao diện 11/2026): Tên*, URL* (gõ thẳng biến vào URL, ví dụ `https://<trang ngoài>/<đường dẫn>?phone={{ct_phone_number}}`), dưới ô URL có chip "Sử dụng biến liên kết" Khách hàng / Cuộc gọi, "Điều kiện kích hoạt" → Đầu số (+); danh sách hiện kiểu ở dòng phụ dưới tên. Trang ngoài nhúng bằng iframe ở màn hình cuộc gọi; site chặn nhúng (`X-Frame-Options`, CSP `frame-ancestors`) hoặc cookie không `SameSite=None; Secure` thì khung có thể trống: Cần xác nhận (suy luận, chưa gọi thử). Kiểu API: Tên → "Cách thức định nghĩa API" (bấm mũi tên mở ngăn: method, URL/cURL, body, headers; ngăn không có nút lưu, đóng X vẫn giữ) → "Khai báo biến liên kết" (+): tên biến, "Truy vấn từ Response" + khoá JSON (vd `tom_tat`) hoặc "Toàn bộ Response" → hiển thị Bảng/Tuỳ chỉnh → điều kiện kích hoạt (đầu số / nhân viên / nhóm, tuỳ chọn) → "Thêm mới".
- Biến SĐT người gọi: `{{ct_phone_number}}` (chip "Cuộc gọi"), gõ thẳng vào URL được. Google Apps Script `/exec` (trả 302): dùng **GET**.
- API: đọc `GET cdr /call_transaction/api_retrieve/get_by_id?id=<id>`; sửa `POST cdr /call_transaction/api_retrieve/update` body = cả object GET + `"id"` (thiếu `id` → not_exists). Biến: `{field_name, field_code(10 ký tự), whole_response:false, query:[{type:"",key:"lich_hen",filter:"=",pos:null},{type:"",key:"khoa",filter:"=",pos:null}], shorthand_query:"lich_hen.khoa"}` (khoá lồng chạy được). `display_config {type:"table"}`: mỗi biến một dòng.
- Chạy thử không cần cuộc gọi: `POST cdr /call_transaction/api_retrieve/do_request` body `{id, request_data:{phone_number, ct_phone_number}}` → `payload.variables {field_code: giá trị}`; thiếu `request_data` thì API ngoài không nhận SĐT.
- Nhóm nội bộ: `POST pbx /internal_group/update/<id>` với cả object GET chạy được (vd đổi `ring_back_id` = lời chờ máy).

## 9c. Đấu nối hệ thống thoại bên ngoài (theo đội kỹ thuật OMI, 12/2026)
- Voicebot hoặc AI Voice Agent của bên ngoài (Asterisk/PJSIP, LiveKit…) chỉ đấu nối bằng **IP SIP Trunk** (trunk theo IP, không dùng tài khoản SIP của máy lẻ). Lỗi phía hệ thống khách (NAT, codec, âm thanh) do bên khách chịu.
- Luồng AI qua trunk và luồng hotline/IVR là **hai luồng tách biệt, không chuyển cuộc gọi qua lại được** → không có kiểu "tạo máy lẻ cho AI rồi chuyển một phần cuộc gọi hotline sang". Muốn AI nghe máy ngay trên hotline hiện có: đề xuất Callbot của OMI.
- Không trả lời "được" chỉ vì máy lẻ là tài khoản SIP chuẩn. Asterisk về kỹ thuật không đăng ký được vào máy lẻ, hay chỉ là OMI không hỗ trợ cách đó: Cần xác nhận.

## 10. Còn phải khảo sát
Danh sách loại **tiêu chí** (`criterias`) của kịch bản cuộc gọi và nhóm nội bộ (theo khách, theo người phụ trách), mã `weekday` của Chủ nhật, Nhóm bên ngoài, Hộp thư thoại (nghe ở đâu), ghi âm. Khảo sát được mục nào thì ghi vào đây kèm ✔ và tháng.
