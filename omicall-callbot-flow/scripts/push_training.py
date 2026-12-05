"""Nạp một file Excel dữ liệu huấn luyện lên Kho tri thức (NẠP THÊM, không xoá) rồi chờ tới khi model mới dùng được.

  python push_training.py <file.xlsx> --domain <domain> [--probe "<câu thử>"]

Chỉ chạy sau khi user duyệt file (playbook Bước 4). Mỗi lần nạp = huấn luyện lại toàn bộ Kho tri thức của tenant
(~13.000 câu ~20 phút, ~24.000 câu ~60 phút). Các bước (api-reference §2, ✔ 12/2026):
upload_excel -> chờ upload_excel/status completed -> chờ training/history/search hết TRAINING và total_trainings == tổng câu
-> chờ intent/suggest trả kết quả (model mới nạp xong ~1 phút sau SUCCESS).
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omi_api  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--domain", required=True)
ap.add_argument("--probe", default="đúng rồi em", help="câu gõ thử để biết model đã sẵn sàng")
a = ap.parse_args()
D = a.domain
sys.stdout.reconfigure(encoding="utf-8")


def count():
    return omi_api.post_json("chatbot", "/callbot/training/search_v3?page=1&size=1", {}, expect_domain=D)["payload"]["total_items"]


before = count()
with open(a.file, "rb") as fh:
    r = omi_api._handle(omi_api._session().post(
        omi_api.url("chatbot", "/callbot/training/upload_excel"),
        files={"excel": (os.path.basename(a.file), fh, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=omi_api._headers(D), timeout=600))
sid = r["payload"]["import_training_session_id"]
while True:
    st = omi_api.get("chatbot", f"/callbot/training/upload_excel/status/{sid}", expect_domain=D)["payload"]
    if st.get("completed"):
        break
    time.sleep(5)
total = count()
print(f"nạp {st['successTotalRecord']}/{st['total']} lỗi {st['errorTotalRecord']} | số câu: {before} -> {total}", flush=True)
if st["errorTotalRecord"]:
    print("CÓ DÒNG LỖI: kiểm lại file trước khi dựng tiếp", flush=True)

time.sleep(30)  # lượt huấn luyện mới chưa xuất hiện ngay trong lịch sử
for _ in range(400):  # tối đa ~100 phút
    h = omi_api.get("chatbot", "/callbot/training/history/search?page=1&size=1", expect_domain=D)["payload"]["items"][0]
    if h["status"] != "TRAINING" and h["total_trainings"] == total:
        break
    time.sleep(15)
else:
    sys.exit("hết giờ chờ huấn luyện: xem lịch sử huấn luyện trên giao diện")
print("huấn luyện:", h["status"], h["total_trainings"], flush=True)
if h["status"] != "SUCCESS":
    sys.exit(1)
for _ in range(40):
    if omi_api.post_json("chatbot", "/callbot/intent/suggest", {"text": a.probe}, expect_domain=D)["payload"].get("intents"):
        print("model sẵn sàng", flush=True)
        break
    time.sleep(15)
else:
    print("model chưa trả kết quả sau 10 phút: thử lại intent/suggest sau", flush=True)
