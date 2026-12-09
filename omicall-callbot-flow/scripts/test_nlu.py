"""Chấm nhận dạng ý định + thực thể của Kho tri thức bằng bộ thử (CHỈ ĐỌC: không lưu câu, không huấn luyện).

  python test_nlu.py <bộ thử.xlsx> --domain <domain> [--ctx] [--map nhan_cu=ma_tenant,...] [--out <kết quả.jsonl>]

Bộ thử cùng bố cục mẫu Excel Kho tri thức (dữ liệu từ dòng 3): A câu khách, C mã ý định, E/F mã + đoạn thực thể 1,
I/J thực thể 2, M/N thực thể 3; tuỳ chọn P = câu bot vừa hỏi (dùng với --ctx), Q = nhóm để tách tỉ lệ (bước, phương ngữ).
Đạt = đúng ý định VÀ tập mã thực thể khớp VÀ đoạn từng thực thể trùng (một phần) đoạn mong đợi (data-rules §8).
--ctx: gọi intent/suggest_v2 kèm context_text — cuộc gọi thật đi theo đường này (api-reference §2b); mặc định intent/suggest
(thường cho điểm cao hơn thực tế). suggest_v2 lưu sẵn kết quả theo (câu, ngữ cảnh): chấm lại sau huấn luyện phải đổi chữ ngữ cảnh.
Bố cục cột trên là mẫu CŨ (không có cột A "Bot đặt câu hỏi" của mẫu nhập 12/2026).
Bộ thử phải tách riêng bộ huấn luyện (lõi câu khác, không trùng nguyên văn), nếu không tỉ lệ đạt bị thổi phồng.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import sys
import time

from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omi_api  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--domain", required=True)
ap.add_argument("--ctx", action="store_true")
ap.add_argument("--map", default="", help="đổi mã thực thể của bộ thử sang mã tenant: a=b,c=d")
ap.add_argument("--out")
ap.add_argument("--jobs", type=int, default=8)
a = ap.parse_args()
sys.stdout.reconfigure(encoding="utf-8")
MAP = dict(kv.split("=", 1) for kv in a.map.split(",") if "=" in kv)
cell = lambda r, i: (str(r[i]).strip() if i < len(r) and r[i] is not None else "")

cases = []
for r in list(load_workbook(a.file, read_only=True).worksheets[0].iter_rows(values_only=True))[2:]:
    if not cell(r, 0) or not cell(r, 2):
        continue
    ents = {MAP.get(cell(r, k), cell(r, k)): cell(r, k + 1) for k in (4, 8, 12) if cell(r, k)}
    cases.append(dict(text=cell(r, 0), intent=cell(r, 2), ents=ents, q=cell(r, 15), group=cell(r, 16)))
if not cases:
    sys.exit("bộ thử rỗng: kiểm bố cục cột (A câu, C mã ý định, dữ liệu từ dòng 3)")


def call(c):
    err = None
    for k in range(5):  # mạng chập chờn, hoặc nhiều luồng thì thỉnh thoảng payload null / thiếu intents (✔ 12/2026): thử lại
        try:
            if a.ctx:
                p = omi_api.post_json("chatbot", "/callbot/intent/suggest_v2",
                                      {"text": c["text"], "context_text": c["q"], "model": "auto"}, expect_domain=a.domain)["payload"]
            else:
                p = omi_api.post_json("chatbot", "/callbot/intent/suggest", {"text": c["text"]}, expect_domain=a.domain)["payload"]
            if isinstance(p, dict) and (a.ctx or "intents" in p):
                return p
            err = ValueError(f"payload rỗng/thiếu intents: {str(p)[:80]}")
        except Exception as e:
            err = e
        time.sleep(1 + k)
    raise err


def parse(p):
    """-> (mã ý định, {mã thực thể: đoạn}) cho cả hai dạng trả về."""
    got = {}
    if a.ctx:
        gi = (p.get("intent") or {}).get("name")
        for e in p.get("entities") or []:
            got.setdefault(e.get("entity") or e.get("entity_code") or e.get("code"), str(e.get("value") or e.get("content") or e.get("text") or ""))
        return gi, got
    gi = max(p["intents"], key=lambda i: i["compatible"])["intent"]["code"] if p.get("intents") else None
    for e in sorted(p.get("entities") or [], key=lambda e: -e["compatible"]):
        got.setdefault(e["entity"]["entity_code"], e["entity"]["content"])
    return gi, got


def judge(c, gi, got):
    span_ok = all(k in got and (v in got[k] or got[k] in v) for k, v in c["ents"].items())
    i_ok, e_ok = gi == c["intent"], set(got) == set(c["ents"]) and span_ok
    return dict(c, got_intent=gi, got_ents=got, i_ok=i_ok, e_ok=e_ok, ok=i_ok and e_ok)


assert judge(dict(intent="x", ents={"m": "500000"}), "x", {"m": "500000"})["ok"]
assert not judge(dict(intent="x", ents={}), "x", {"m": "5000"})["ok"]  # thực thể thừa = sai

with cf.ThreadPoolExecutor(a.jobs) as ex:
    def one(c):
        try:
            return judge(c, *parse(call(c)))
        except Exception as e:  # một câu hỏng sau 5 lần thử thì ghi sai, không bỏ cả lượt chấm
            return dict(judge(c, "<lỗi API>", {}), api_error=str(e)[:120])
    res = list(ex.map(one, cases))
out = a.out or os.path.splitext(a.file)[0] + "_result.jsonl"
with open(out, "w", encoding="utf-8") as f:
    f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in res)
n = len(res)
pct = lambda k: f"{sum(r[k] for r in res)}/{n} ({sum(r[k] for r in res) / n:.1%})"
print(f"{n} câu | đạt {pct('ok')} | đúng ý định {pct('i_ok')} | đúng thực thể {pct('e_ok')}")
if sum("api_error" in r for r in res):
    print(f"CẢNH BÁO: {sum('api_error' in r for r in res)} câu lỗi API (tính là sai, xem api_error trong {out}) → chạy lại trước khi báo số")
for key, label in ((lambda r: f"{r['intent']}+{'/'.join(sorted(r['ents'])) or '-'}", "nhóm"), (lambda r: r["group"], "cột Q")):
    g = collections.defaultdict(lambda: [0, 0])
    for r in res:
        if key(r):
            g[key(r)][0] += r["ok"]; g[key(r)][1] += 1
    for k, (ok, tot) in sorted(g.items(), key=lambda x: x[1][0] / x[1][1])[:30]:
        print(f"  {label} {k}: {ok}/{tot} = {ok / tot:.1%}")
print("nhầm ý định (mong đợi -> ra):", collections.Counter((r["intent"], r["got_intent"]) for r in res if not r["i_ok"]).most_common(10))
print("->", out)
