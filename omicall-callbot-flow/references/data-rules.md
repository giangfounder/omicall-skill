# Quy tắc dữ liệu huấn luyện Kho tri thức (Callbot NORMAL)

Áp dụng cho mọi nghiệp vụ. Mục tiêu: mô hình NLU của tenant nhận đúng ý định/thực thể từ **chữ do STT ghi ra trong cuộc gọi thật**.

## 1. Phạm vi và số lượng
- Chỉ gồm **ý định và thực thể kịch bản dùng**. Không thêm ý định cho câu hỏi đáp (dùng ý định "khách đặt câu hỏi" + thực thể chủ đề).
- **≥200 câu mới cho mỗi ý định và mỗi thực thể** (không tính câu mẫu hệ thống). Ý định chỉ đi kèm thực thể (đặt câu hỏi, lời hẹn có thời gian) được tính bằng tổng câu của các thực thể đó; ý định có cả câu không thực thể thì phần không thực thể cũng ≥200.
- Tenant trống (`training/search_v3` `total_items == 0`) → **sau khi user đồng ý riêng**, nạp dữ liệu mẫu hệ thống (`training/reset`), rồi bổ sung bằng file của dự án. Tenant đã có câu huấn luyện → không reset.
- **Ít mà gọn tốt hơn nhiều mà trùng khung** (✔ đo 12/2026, chấm 10.000 câu thử): bộ gọn ~13.000 câu (mỗi khung câu giữ 1 câu + ~1.500 câu phương ngữ) đạt 90,3%, huấn luyện 19 phút; bộ ~24.000 câu nhiều câu cùng khung chỉ 82,3%, huấn luyện 61 phút. Đường cong học bão hoà sau ~8.000–12.000 câu. "Khung câu" = câu sau khi bỏ từ đệm, xưng hô, giá trị số; cùng ý định + cùng bộ thực thể.
- **Cân bằng lớp**: ý định nhiều câu nhất ≤ 2,5 lần ý định ít nhất; thực thể tương tự. Lệch 3–7 lần gây lỗi thật: "ô kê em" bị nhận thành Tên, câu báo đã trả không ra thực thể, câu hỏi bị nhận là từ chối.
- **Cấp thêm câu theo lỗi**: sau mỗi lần chấm bộ thử (mục 8), nhóm (ý định, thực thể) nào sai nhiều thì thêm câu cho nhóm đó, vẫn giữ trần tỉ lệ ở trên. Nhóm không thực thể cần nhiều cách nói hơn nên nền cao hơn.
- **Gom vào một file, đẩy một lần** (mỗi lần nhập = huấn luyện lại toàn bộ 10–20 phút). Lần bổ sung sau: lọc trùng với mọi file đã đẩy (`--existing`).

## 2. Mẫu Excel hệ thống
File mẫu: `POST callbot/training/download_excel_template` → `https://cdn.omicrm.com/callbot/Import_training_data_template.xlsx` (tải công khai). Giữ nguyên file mẫu (sheet đầu, tiêu đề 2 dòng gộp ô), điền từ dòng 3:

| A | B | C | D | E | F | G | H–K, L–O |
|---|---|---|---|---|---|---|---|
| Câu khách nói | Tên ý định | **Mã** ý định | Tên thực thể | **Mã** thực thể | Đoạn thực thể (nằm nguyên vẹn trong cột A) | Kiểu: `STRING`/`NUMBER` | thực thể 2, 3 |

- Ý định/thực thể đã có: ghi đúng tên + mã đang có trong tenant (thực thể hệ thống trùng mã được dùng lại, không tạo trùng). Mã mới → hệ thống tạo mới.
- Hệ thống tự tính `start_char/end_char` từ cột F (lấy lần xuất hiện đầu) → đoạn thực thể không được lặp lại sớm hơn trong câu.

## 3. Câu phải giống chữ STT tổng đài
STT chỉ ra tiếng Việt, âm thanh điện thoại 8kHz, giọng vùng miền, khách nói tự nhiên. Bộ giả lập: `scripts/stt_noise.py`.
- **Phiên âm tiếng Anh/tên riêng** (luôn áp dụng): "ok" → "ô kê", "hotline" → "hót lai", "app" → "áp", "free" → "phri", "zalo" → "da lô", "online" → "on lai", "voucher" → "vau chơ", "ship" → "síp"... Tên sản phẩm/thương hiệu/ứng dụng của dự án: tự lập bảng phiên âm trong spec (`en_vi_extra`), mỗi tên 2–3 cách ghi.
- **Nghe nhầm âm gần** (~45% câu, 1–2 chỗ): gi/d ("giùm" → "dùm", "giấy" → "dấy"), "không" → "hông/hổng", "vậy" → "dậy/dị", "nghen" → "nhen", n/ng và t/c cuối ("chút" → "chúc", "biết" → "biếc"), hỏi/ngã ("bảo dưỡng" → "bảo dưởng"), "bao nhiêu" → "bao nhiu". Từ chuyên ngành của dự án hay bị nghe nhầm → thêm vào `confuse_extra`.
- **Không** đổi từ phổ biến mà mô hình ngôn ngữ của STT luôn sửa đúng ("rồi", "giờ"); **không** đổi làm câu lệch sang ý định khác ("quà" → "qua").
- **Lời nói tự nhiên** (ngoài đoạn thực thể): từ đệm đầu câu ("ờ ờ", "à à", "alo alo", "ừm", "dạ dạ"), lặp từ đầu ("em em ơi"), ngắt lời ("khoan khoan", "từ từ"), câu bị cắt chữ cuối (~10%).
- **Số luôn viết bằng chữ số, viết liền** (✔ đo 12/2026; STT tổng đài trả chữ số): "600 thì cô chịu", "1500000", "500000" (không "500k"), "10 giờ sáng thứ 4". Không viết "sáu trăm", "một triệu rưỡi". Dữ liệu viết số bằng chữ làm mô hình gắn thừa Ngày giờ vào số tiền 6–7 chữ số (" 5000"); đổi sang chữ số thì gần hết lỗi (704 câu lỗi còn 1) — **không phải lỗi nền tảng**. Không đổi chữ không phải số ("ba mới mất", "năm nay", "một lát nữa", "hai vợ chồng"). Đổi tự động: `scripts/num2digits.py`.
- **Con số phải nằm trong một thực thể** (số tiền, ngày giờ, thời lượng). Riêng "1 phút" trong "cho em 1 phút" không phải số tiền.
- Quy tắc này chỉ cho **câu khách** (dữ liệu huấn luyện). **Lời bot** đọc bằng TTS vẫn viết số bằng chữ (C8 của `verify_callflow.py`), trừ khi khách yêu cầu giữ nguyên văn tài liệu.
- **Tỉ lệ**: ~1/3 câu nghe rõ, ~2/3 có nhiễu. Phiên âm và nghe nhầm áp dụng cả trong đoạn thực thể (để khớp chữ STT); từ đệm, lặp, cắt câu chỉ ngoài đoạn.
- Viết thường, không dấu câu, không ký tự đặc biệt, không viết tắt kiểu nhắn tin ("ko", "dc", "k").
- Câu đã đẩy trước đó có từ tiếng Anh viết chuẩn → thêm biến thể phiên âm (`augment_existing_en`).

## 4. Câu tự nhiên, đúng vai
- **Lõi câu**: ≥30 lõi mỗi ý định, ≥15 mẫu mỗi thực thể, viết theo **câu trả lời thật của khách ở từng bước gọi** (khách đáp câu hỏi xác nhận, câu mời, câu hỏi ngày...). Dùng ô trống `{s}` (khách tự xưng), `{b}` (khách gọi bot), `{x}` (chủ ngữ hỏi), `{v}` (giá trị thực thể), `{tên_slot}` (danh sách riêng của dự án) để nhân biến thể.
- **Câu theo bước bot hỏi**: lập danh sách câu bot hỏi trong kịch bản (xác nhận danh tính, xin một phút, đề nghị, hỏi lý do, hỏi ngày...), viết lời khách đáp đúng từng câu. Chính chủ xưng bác/cháu/chú/cô/con dễ bị nhận là người thân → thêm câu chính chủ với các cách xưng này. Báo bận không kèm giờ ("đang ngoài đường") dễ bị nhận là từ chối → thêm câu riêng.
- **Phương ngữ**: thêm ~10% câu Bắc / Trung / Nam bằng thay từ vựng trên chính câu đào tạo (mô, răng, rứa, chi, nỏ, khôn, hông, nghen); miền Trung hay sai nhất. Tên riêng: ≥100 tên khác nhau ở câu xưng tên và đính chính tên.
- **Vai xưng hô**: bot xưng "em" → khách gọi bot "em" (anh, chị, tui, tôi) hoặc "con" (chú, cô); mỗi câu một vai thống nhất.
- **Đầu/đuôi câu tách theo loại**: câu hỏi ("cho anh hỏi", "ủa", "… vậy em", "… hả em") khác câu nói thường ("dạ", "ừ", "… nha em", "… nghen em"); đầu câu riêng theo ý định (không "thôi" trước câu xác nhận, không "cho hỏi" trước câu nói thường).
- **Chống câu gượng**: không gọi bot hai lần ("em ơi … em"), không chồng tiểu từ ("nha nghen", "hả hả"), không đặt từ đệm khi lõi đã mở đầu bằng "ừ/dạ/ờ", không thêm đuôi khi lõi kết bằng tiểu từ, không ghép "{s} em" thành cụm sai nghĩa ("cho chị em").

## 4b. Gắn thực thể theo chữ, ở mọi ý định
Thực thể gắn theo **chữ có trong câu**, không theo ý định: "dạ em là má của anh hiếu đó" (người thân) vẫn gắn Tên "hiếu"; "mai mấy giờ thì gọi" (câu hỏi) vẫn gắn Ngày giờ. Câu có tên/số tiền/ngày giờ mà không gắn dạy mô hình bỏ sót. Đoạn trọn từ, không chồng nhau, tối đa 3 thực thể mỗi câu; chỉ gắn Tên khi có ngữ cảnh chắc ("của anh X", "tên là X", "gặp chị X"). Thực thể hệ thống `omi_entity_name/datetime/money` giữ nguyên mã để nền tảng tự bóc giá trị; thực thể tự đặt dùng mã tiếng Anh snake_case, tên tiếng Việt.

## 5. Tách rõ ý định dễ lẫn
| Dễ lẫn | Cách tách |
|---|---|
| Đồng ý ↔ lời hẹn ↔ xác nhận đúng | Đồng ý: chấp nhận, không có mốc thời gian ("được em", "ok để anh qua"). Lời hẹn: luôn có mốc thời gian (đánh dấu thực thể thời gian). Xác nhận đúng: trả lời câu hỏi "có phải … không" ("đúng rồi", "anh đây") |
| Từ chối ↔ từ chối dịch vụ ↔ xác nhận sai | Từ chối: "không" ngắn, trả lời câu có/không. Từ chối dịch vụ: kèm lý do không dùng dịch vụ. Xác nhận sai: sai người/nhầm số |
| Gọi lại sau ↔ lời hẹn | Gọi lại sau: đang bận, hẹn nói chuyện sau. Lời hẹn: hẹn làm việc nghiệp vụ (ghé, thanh toán...) có thời gian |
| Câu hỏi về thời hạn ↔ lời hẹn | Câu hỏi luôn có từ hỏi ("ngày nào", "bao giờ", "được không"); không đưa câu kiểu "để tuần sau được không" vào câu hỏi |
| Lặp lại ↔ câu hỏi | Lặp lại: không nghe rõ, nói lại; không hỏi nội dung mới |

Mỗi cặp hay nhầm cần **câu đối chứng** đặt cạnh nhau trong dữ liệu: "ô kê em" (đồng ý, không thực thể) ↔ "lan đây em" (Tên); "chị trả hôm qua rồi" (đã trả + ngày) ↔ "mai chị trả" (hẹn + ngày); "em gọi từ đâu vậy" (câu hỏi) ↔ "em gọi nhầm số rồi" (sai người).

## 6. Kiểm tra trước khi gửi duyệt
Không trùng (kể cả với file đã đẩy) · không dấu câu · đoạn thực thể nằm nguyên trong câu · đủ số lượng · không còn từ tiếng Anh chưa phiên âm · đọc 30 câu ngẫu nhiên mỗi ý định/thực thể, sửa lõi gượng rồi sinh lại. `gen_training.py` in báo cáo các mục này.

## 7. Sau khi đẩy
`upload_excel/status`: `successTotalRecord == total`, `errorTotalRecord == 0`; số thực thể tăng đúng số thực thể mới; lịch sử huấn luyện chạy tới `SUCCESS` (theo dõi bằng `training/history/search`). Ghi lại file đã đẩy để lần sau lọc trùng.

## 8. Chấm nhận dạng bằng bộ thử tách riêng (không huấn luyện)
- Bộ thử ≥1.000 câu (tốt hơn 10.000), lõi câu viết khác bộ huấn luyện, loại câu trùng nguyên văn; có cột câu bot vừa hỏi.
- Chấm bằng `POST callbot/intent/suggest` (chỉ đọc) hoặc `suggest_v2` kèm `context_text` (api-reference §2b). Đạt = đúng ý định **và** tập mã thực thể khớp **và** đoạn trùng (một phần). Script: `scripts/test_nlu.py`.
- Sau khi huấn luyện `SUCCESS`, `suggest` trả rỗng ~1 phút → chờ tới khi có kết quả rồi mới chấm.
- Chấm trước và sau mỗi lần sửa dữ liệu, báo tỉ lệ đạt theo từng nhóm; nhóm sai nhiều → mục 1 "Cấp thêm câu theo lỗi".
