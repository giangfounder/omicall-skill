# Phương pháp: từ bài toán khách hàng đến chuỗi module (phân rã, không khớp mẫu)

Dùng ở bước phân tích, sau khi đọc `system-model.md`. Mục tiêu: ghép đúng module ngay từ đầu, không dò giao diện, không học thuộc từng ca. Các bảng "công thức theo bài toán" (`omicall-omiflow/references/solution-map.md`, mẫu B trong `design-patterns.md`) chỉ là **ví dụ minh hoạ** cách ghép; gặp bài toán mới thì phân rã theo các bước dưới.

## 1. Chuẩn hoá bài toán: phiếu 5 ô + 2 ô chốt
| Ô | Câu hỏi | Ví dụ trả lời |
|---|---|---|
| Vào | Cái gì khởi động (kênh, sự kiện)? | hotline, Zalo OA, form, Excel, hệ thống ngoài gọi webhook |
| Đối tượng | Việc xoay quanh thực thể nào? | khách hàng, cuộc gọi, phiếu ghi, hội thoại |
| Luật | Dựa vào đâu để quyết định, ai/đâu xử lý? | giờ làm việc, phím bấm, nội dung AI hiểu, ca/bộ phận, hạn xử lý |
| Ra | Kết quả nghiệp vụ là bản ghi hay hành động nào? | phiếu đúng chủ đề, thuộc tính khách đổi, cuộc gọi/tin đi, popup |
| Ràng buộc | Gói, quota, hệ thống ngoài, dữ liệu nhạy cảm, hạn chót? | module nào đã bật, API ngoài đã có chưa |
| **Thành công khi** | Nhìn vào đâu để biết đã đúng ý khách? | "khách gọi ngoài giờ có phiếu trước 8h sáng", "≥80% câu hỏi giá bot tự trả lời" |
| **Không làm** | Phần nào khách có thể tưởng là có nhưng lần này không làm? | không nối hệ thống kế toán, không gọi ra, không làm báo cáo |
Ô "Không làm" bắt buộc có ít nhất 1 dòng: hiểu sai phạm vi là lỗi tốn công nhất.

### 1a. Cách điền (yêu cầu nói miệng, user có mặt)
1. **Giả thuyết trước khi hỏi**: tự viết 1 câu "khách cần …" kèm độ tự tin 0–100% (chỉ để agent tự cân nhắc, không đưa vào tài liệu gửi khách). Tự tin ≥ 90% và đủ 7 ô → bỏ qua bước 2.
2. **Hỏi một lượt, mỗi câu kèm phỏng đoán** (tối đa 4 câu, theo `conversation.md` mục 3): `<câu hỏi>? Em đoán: <đề xuất> (đề xuất)`. User chỉ cần gật hoặc sửa, không phải tự nghĩ. Chỉ hỏi ô làm đổi thiết kế; ô còn lại điền mặc định và nêu trong Tóm tắt.
3. **Dừng hỏi** khi đoán trước được câu trả lời của câu hỏi tiếp theo. Còn ô trống không chặn việc → ghi "Cần xác nhận", làm tiếp.
4. **Chốt bằng mẫu "Tóm tắt"** (`conversation.md` mục 4), có đủ "Thành công khi" và "Không làm". Chỉ bắt đầu khi user trả lời đồng ý rõ ràng ("đồng ý", "ok làm đi"). Câu kiểu "tuỳ em", "chắc được" → hỏi lại đúng ô còn mơ hồ.

### 1b. Cách điền (tài liệu, RFP, checklist của khách)
Không đoán, không đề xuất trong phần gửi khách: ô nào tài liệu không nói → "Cần xác nhận" kèm một câu hỏi ngắn, lời của OMI, khách trả lời được. Không ghi độ tự tin, ghi chú nội bộ hay tên module kỹ thuật vào danh sách gửi khách.

### 1c. Kiểm phiếu bằng script
Ghi phiếu ra `<scratch>/problem_card.json` rồi chạy `python "<thư mục skill>/scripts/problem_card.py" check <file>`: script báo ô thiếu, "Không làm" rỗng, số câu hỏi > 4, câu hỏi thiếu phỏng đoán (chế độ nói), độ tự tin lọt vào phần gửi khách (chế độ tài liệu); `render` in mẫu Tóm tắt từ phiếu. Mẫu JSON: `python ... problem_card.py template`.

## 2. Chọn năng lực cho từng thành phần theo thang "ít bộ phận động nhất"
1. **Cấu hình sẵn của hệ thống** làm được thì dừng ở đây (hạn phiếu theo chủ đề, tự tạo khách từ cuộc gọi, phân bổ, AI Assistant, Truy vấn mở rộng): ít nút, ít quota, ít chỗ hỏng.
2. Cấu hình lớp nền: CRM → Tổng đài (định tuyến, nhóm, phím).
3. AI (bot, callbot, phân tích) khi cần hiểu ngôn ngữ.
4. **OMIFlow chỉ để phản ứng và nối**: rẽ nhánh, trì hoãn/SLA, gọi hệ thống ngoài, thông báo, kết nối bot với dữ liệu.
Mỗi sự thật chỉ giữ ở một nơi: định tuyến ở tổng đài, SLA ở chủ đề phiếu, phân lead ở cấu hình phân bổ; flow không lặp lại.
**Nhiều flow chạy trên cùng một tập khách** (chiến dịch nhiều kênh, nhiều ngày): trạng thái chung nằm ở **module Khách hàng** (thuộc tính, trạng thái nhiều cấp), không ở file. Mỗi flow: đọc module → kiểm điều kiện → chạy → ghi kết quả về module, để flow sau thấy kết quả flow trước. File/sFTP/hệ thống ngoài chỉ là đường nạp vào và xuất ra của module, không nối thẳng vào flow.

## 3. Ghép thành chuỗi Sự kiện → Điều kiện → Hành động
Viết chuỗi ra, rồi kiểm ba điểm nối hay hỏng:
- **Dữ liệu đi qua được không**: biến/trường ở mắt xích sau có tồn tại, đúng kiểu, đúng tập giá trị không (kiểu *danh sách* không nhận biến; trường đích phải dựng trước).
- **Thứ tự dựng**: từ dưới lên: trường đích → AI → tổng đài → flow (nháp) → user Xuất bản → gắn webhook/hotline.
- **Ai kích hoạt khi chạy thật**: cuộc gọi thật, webhook, lịch. Cách kiểm thử cho mắt xích đó là gì.

## 4. Gán đường thực thi cho từng mắt xích (tra `system-model.md` mục 2)
Mỗi mắt xích ghi: năng lực · skill · đường (MCP → script API → giao diện) · trạng thái.
- ✔ → đi thẳng, không khảo sát lại.
- Mắt xích thuộc **skill khác** → gọi skill đó theo mục "Gọi skill liên quan" trong SKILL.md (dùng chung domain, đăng nhập, `tenant_context.json`, manifest; không làm theo trí nhớ).
- ◐ hoặc ? → nói rõ với user đây là phương án có rủi ro. Nếu bắt buộc phải biết: khảo sát **một lần** bằng log mạng của giao diện (`read_network_requests`, văn bản) hoặc thử trên bản mới có user đồng ý, rồi **ghi kết quả vào reference/registry** kèm nhãn `✔ <tháng/năm>`. Không dò bằng ảnh chụp, không lặp lại lần sau.

## 5. Kiểm khả thi trước khi hứa
`get_service_package` (module, cờ tính năng), quota flow/nút/bot/trợ lý AI, `tenant_context.json` (kênh, nhóm, thuộc tính đã có). Thiếu gói hoặc quota thì đổi phương án ở mục 2, không dựng rồi mới biết.

## 6. Kế hoạch dựng
Danh sách việc ghi theo thứ tự mục 3, mỗi việc: công cụ (script/MCP) · chạy thử (`--mode pre`, dry-run) · ghi · GET lại kiểm (`--mode post`) · cổng duyệt của user. Việc nhiều artefact phụ thuộc nhau: `parallel.md` mục 2 và 5; ghi vào từ 2 skill trở lên thì giao `omicall-assistant` điều phối (thứ tự đợt và cổng: `orchestration.md` mục 2 của skill đó).

## 6b. Tài liệu khách
- Đọc **mọi file trong thư mục**, cả hình/sơ đồ nhúng và sheet ẩn (`extract_text.py` báo WARN khi xlsx có hình nhúng: giải nén `xl/media/` rồi mở xem) trước khi kết luận "tài liệu không có".
- Khách gửi gói phiên bản mới: xác định nguồn chuẩn, đánh dấu bản cũ là lịch sử; mục khách ghi HOLD / chờ duyệt không coi là đã chốt; quyết định cũ mâu thuẫn với bản mới thì hỏi lại.
- Ngành có quy định (ngân hàng, bảo hiểm, y tế): lời thoại, nhánh, nhãn phải truy được về một ô nguồn; chỗ nguồn thiếu thì liệt kê và hỏi, không tự điền. User hỏi "kiểm tra" thì chỉ báo điều tài liệu ghi, đề xuất để riêng.

## 7. Học theo năng lực, không theo ca
Khi hoàn thành một bài toán, chỉ cập nhật cái tái dùng được: dòng năng lực trong `system-model.md` (đường mới, trạng thái mới), gotcha nền tảng trong reference của skill. Không ghi chi tiết nghiệp vụ hay dữ liệu của khách.

## Ví dụ phân rã (minh hoạ cách đi, không phải khuôn)
Bài toán: "Nhắc khách lịch hẹn ngày mai bằng cuộc gọi tự động; khách bấm 1 xác nhận, 2 xin đổi lịch; ghi kết quả vào hồ sơ."
- **Vào** danh sách khách + lịch (Excel hoặc hệ thống ngoài); **Đối tượng** khách + cuộc gọi; **Luật** phím 1/2; **Ra** thuộc tính khách "trạng thái lịch" + (phím 2) việc cho nhân viên; **Ràng buộc** gói có Autocall, thuộc tính đích phải có.
- Chuỗi: Autocall có menu phím (OMIFlow Marketing `AUTOCALL` hoặc web app; MCP bỏ `autocall_by_phone` từ 1.6.0) → khách bấm phím → webhook sang OMIFlow (mẫu B4b) → điều kiện theo phím → cập nhật khách / tạo phiếu.
- Gán đường: thuộc tính đích (crm-config, ghi bằng giao diện) → flow nháp (`omi_save.py flow`) → Autocall. Mắt xích **phím trong Autocall → webhook OMIFlow** chưa có bằng chứng chạy (◐): báo user là phương án, hỏi trước khi cam kết, thử một lần ở bản mới rồi ghi kết quả vào `system-model.md`.
- Không dựng flow cho phần "đếm giờ nhắc lại" nếu hạn xử lý theo chủ đề phiếu đã đủ (mục 2.1).
