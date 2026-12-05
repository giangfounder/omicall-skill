"""Đổi số viết bằng chữ thành chữ số trong câu STT tiếng Việt (data-rules §3: STT tổng đài trả chữ số, dữ liệu viết chữ làm lệch nhận dạng số tiền).
"sáu trăm thì cô chịu" -> "600 thì cô chịu"; "một triệu rưỡi" -> "1500000"; "500k" -> "500000"; "mười giờ sáng thứ tư" -> "10 giờ sáng thứ 4".
Không đổi chữ không phải số: "ba mới mất", "năm nay", "ngày mốt", "một lát nữa", "hai vợ chồng".
Dùng trong code: convert(text, spans) -> (text mới, spans mới, đổi?) ; spans = [(mã, đoạn)].
Dòng lệnh: python num2digits.py <file.xlsx> [--out <file ra>]  (file theo mẫu Excel Kho tri thức: câu cột A, đoạn thực thể F/J/N, dữ liệu từ dòng 3)
           python num2digits.py               (tự kiểm)
"""
import re
import sys

D = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9}
MID = {"mốt": 1, "tư": 4, "lăm": 5, "nhăm": 5}  # chỉ có nghĩa số khi đứng sau mươi / trăm / triệu / nghìn
SCALE = {"trăm", "nghìn", "ngàn", "triệu", "chục", "mươi", "mười"}
UNIT = {"giờ", "phút", "tiếng", "ngày", "hôm", "tuần", "tháng", "năm", "rưỡi", "triệu", "nghìn", "ngàn", "trăm", "chục", "bữa", "đêm"}
PREV = {"ngày", "mùng", "mồng", "thứ", "tháng"}
isnum = lambda t: t.isdigit()
dval = lambda t: D.get(t, MID.get(t))


def small(ts, after_scale=False):
    """0..999 từ danh sách từ. after_scale: số lẻ một chữ đứng sau trăm là hàng chục ("trăm tư" = 140)."""
    if not ts:
        return 0
    if len(ts) == 1 and isnum(ts[0]):
        return int(ts[0])
    v = 0
    if "trăm" in ts:
        i = ts.index("trăm"); head, ts = ts[:i], ts[i + 1:]
        h = 1 if not head else int(head[0]) if len(head) == 1 and isnum(head[0]) else D.get(head[0]) if len(head) == 1 else None
        if h is None:
            return None
        v = h * 100
        if not ts:
            return v
        if ts == ["rưỡi"]:
            return v + 50
        if len(ts) == 1 and dval(ts[0]) is not None:
            return v + dval(ts[0]) * 10  # "ba trăm tư" = 340
        if len(ts) == 1 and isnum(ts[0]) and int(ts[0]) < 100:
            return v + int(ts[0])
    if ts and ts[0] in ("linh", "lẻ"):
        return v + dval(ts[1]) if len(ts) == 2 and dval(ts[1]) is not None else None
    if ts and ts[0] == "mười":
        return v + 10 if len(ts) == 1 else v + 10 + dval(ts[1]) if len(ts) == 2 and dval(ts[1]) is not None else None
    if len(ts) >= 2 and ts[1] in ("mươi", "chục") and ts[0] in D:
        return v + D[ts[0]] * 10 if len(ts) == 2 else v + D[ts[0]] * 10 + dval(ts[2]) if len(ts) == 3 and dval(ts[2]) is not None else None
    if len(ts) == 1 and ts[0] in D and not v:
        return D[ts[0]]
    return None


def value(ts):
    """Giá trị của một cụm số có đơn vị lớn; None nếu không hiểu được."""
    ts = list(ts)
    mil = 0
    if "triệu" in ts:
        i = ts.index("triệu"); head, ts = ts[:i], ts[i + 1:]
        mil = 1 if not head else small(head)
        if mil is None:
            return None
        if not ts:
            return mil * 10**6
        if ts == ["rưỡi"]:
            return mil * 10**6 + 500000
        if not ({"nghìn", "ngàn"} & set(ts)):
            if len(ts) == 1 and dval(ts[0]) is not None:
                return mil * 10**6 + dval(ts[0]) * 100000  # "một triệu hai"
            if len(ts) == 1 and isnum(ts[0]):
                n = int(ts[0])  # "1 triệu 2" = 1200000, "3 triệu 500" = 3500000
                return mil * 10**6 + (n * 100000 if n < 10 else n * 1000) if n < 1000 else None
            s = small(ts)
            return mil * 10**6 + s * 1000 if s is not None else None  # "một triệu năm trăm" = 1500000
    for k in ("nghìn", "ngàn"):
        if k in ts:
            i = ts.index(k); head, tail = ts[:i], ts[i + 1:]
            th = 1 if not head else small(head)
            if th is None:
                return None
            if tail == ["rưỡi"]:
                return mil * 10**6 + th * 1000 + 500
            if len(tail) == 1 and dval(tail[0]) is not None:
                return mil * 10**6 + th * 1000 + dval(tail[0]) * 100
            r = small(tail)
            return mil * 10**6 + th * 1000 + r if r is not None else None
    s = small(ts)
    return mil * 10**6 + s if s is not None else None


def runs(toks):
    """-> [(i, j, chuỗi thay thế)] các cụm số cần đổi, không chồng nhau."""
    toks = ["triệu" if t == "củ" else t for t in toks]  # "một củ" = 1000000 (tiếng lóng)
    out, i, n = [], 0, len(toks)
    while i < n:
        t = toks[i]
        m = re.fullmatch(r"(\d+)k", t)
        if m:
            out.append((i, i + 1, m.group(1) + "000")); i += 1; continue
        m = re.fullmatch(r"(\d+)tr(\d*)", t)  # 18tr, 1tr5
        if m:
            out.append((i, i + 1, str(int(m.group(1)) * 10**6 + (int(m.group(2)) * 10 ** (6 - len(m.group(2))) if m.group(2) else 0)))); i += 1; continue
        if not (t in D or t == "mười" or isnum(t) or (t in ("triệu", "trăm") and i + 1 < n and toks[i + 1] == "rưỡi")):
            i += 1; continue
        j = i + 1
        while j < n and (toks[j] in D or toks[j] in SCALE or isnum(toks[j]) or toks[j] in ("linh", "lẻ")
                         or (toks[j] in MID and toks[j - 1] in SCALE | {"triệu"}) or (toks[j] == "rưỡi" and toks[j - 1] in SCALE)):
            j += 1
        run = toks[i:j]
        while len(run) > 1 and run[-1] in ("linh", "lẻ"):
            j -= 1; run = toks[i:j]
        # "1 triệu ba hôm trước": chữ số cuối cụm đứng trước đơn vị thời gian là số của thời gian, không phải phần lẻ của tiền
        if len(run) > 1 and run[-1] in D and j < n and toks[j] in ("hôm", "ngày", "tuần", "tháng", "giờ", "phút", "tiếng", "bữa") and {"triệu", "trăm", "nghìn", "ngàn"} & set(run[:-1]):
            j -= 1; run = toks[i:j]
        if all(isnum(x) for x in run):  # đã là chữ số
            i = j; continue
        prev, nxt = toks[i - 1] if i else "", toks[j] if j < n else ""
        if SCALE & set(run) - {"mười", "mươi"}:
            v = value(run)
        elif {"mười", "mươi"} & set(run):
            v = small(run)
        else:  # một từ số trần: chỉ đổi khi cạnh nó là đơn vị hoặc đứng sau ngày/mùng/thứ/tháng ("ba mới mất", "năm nay" giữ nguyên)
            v = D[run[0]] if len(run) == 1 and run[0] in D and (nxt in UNIT or prev in PREV) and not (run[0] == "năm" and nxt in ("nay", "ngoái", "sau", "tới", "trước", "rồi")) else None
        while v is None and j - i > 1 and SCALE & set(toks[i:j - 1]):  # "hai triệu rưỡi hai hôm trước": bớt dần từ cuối cụm
            j -= 1; v = value(toks[i:j])
        if v is not None:
            out.append((i, j, str(v)))
        i = j
    for i, t in enumerate(toks):  # "thứ tư" -> "thứ 4"
        if t == "tư" and i and toks[i - 1] == "thứ" and not any(a <= i < b for a, b, _ in out):
            out.append((i, i + 1, "4"))
    return sorted(out)


def convert(text, spans=()):
    """-> (text, spans, ok). Đoạn thực thể cắt ngang một cụm số thì nới ra trọn cụm. ok=False: không định vị được đoạn."""
    toks = text.split()
    pos, rng, used = [], [], 0
    for code, s in spans:
        st = s.split()
        k = next((k for k in range(len(toks) - len(st) + 1) if toks[k:k + len(st)] == st), None)
        if k is None:
            return text, list(spans), False
        rng.append([code, k, k + len(st)])
    rs = runs(toks)
    for r in rng:
        for a, b, _ in rs:
            if a < r[2] and r[1] < b:
                r[1], r[2] = min(r[1], a), max(r[2], b)
    new, m, idx = [], {}, 0
    for a, b, rep in rs + [(len(toks), len(toks), None)]:
        while idx < a:
            m[idx] = len(new); new.append(toks[idx]); idx += 1
        if rep is not None:
            for k in range(a, b):
                m[k] = len(new)
            new.append(rep); idx = b
    m[len(toks)] = len(new)
    out = [(c, " ".join(new[m[a]:m[b - 1] + 1])) for c, a, b in rng]
    return " ".join(new), out, True


def convert_xlsx(src, dst):
    """Đổi số trong câu (cột A) và đoạn thực thể (F, J, N) của file mẫu Kho tri thức; in số câu đã đổi."""
    from openpyxl import load_workbook
    wb = load_workbook(src); ws = wb.worksheets[0]; n = 0
    for r in range(3, ws.max_row + 1):
        text = ws.cell(r, 1).value
        if not text:
            continue
        cols = [c for c in (6, 10, 14) if ws.cell(r, c).value]
        old = [(c, str(ws.cell(r, c).value)) for c in cols]
        new, spans, _ = convert(str(text), old)
        if new != text or spans != old:
            ws.cell(r, 1).value = new; n += 1
            for c, v in spans:
                ws.cell(r, c).value = v
    wb.save(dst)
    print(f"đổi {n} câu -> {dst}")


if __name__ == "__main__" and len(sys.argv) > 1:
    src = sys.argv[1]
    dst = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else src[:-5] + "_DIGITS.xlsx"
    convert_xlsx(src, dst)
elif __name__ == "__main__":
    T = {"sáu trăm thì cô chịu": "600 thì cô chịu", "một triệu rưỡi": "1500000", "ba triệu mốt": "3100000", "hai triệu tư": "2400000",
         "bảy trăm năm chục": "750", "năm trăm rưỡi": "550", "một triệu hai": "1200000", "một triệu năm trăm": "1500000", "3 triệu 500": "3500000",
         "500 nghìn": "500000", "25 triệu": "25000000", "hai mươi sáu triệu": "26000000", "bảy trăm năm mươi nghìn": "750000", "500k": "500000",
         "1 triệu 2": "1200000", "năm trăm ngàn": "500000", "triệu rưỡi": "1500000", "hai trăm nghìn": "200000", "một triệu hai trăm nghìn": "1200000",
         "mười giờ sáng thứ tư": "10 giờ sáng thứ 4", "lúc sáu giờ sáng": "lúc 6 giờ sáng", "ngày mười": "ngày 10", "thứ sáu này": "thứ 6 này",
         "mười lăm phút nữa": "15 phút nữa", "hai hôm nữa": "2 hôm nữa", "mùng năm": "mùng 5", "hai mươi mốt ngày": "21 ngày", "sau sáu rưỡi": "sau 6 rưỡi",
         "năm ngày nữa": "5 ngày nữa", "một tiếng nữa": "1 tiếng nữa", "tháng ba": "tháng 3", "ngày hai mươi": "ngày 20", "mười hai giờ trưa": "12 giờ trưa",
         # không được đổi
         "ba mới mất": "ba mới mất", "năm nay làm ăn thua lỗ": "năm nay làm ăn thua lỗ", "ngày mốt chị lo": "ngày mốt chị lo", "một lát nữa gọi": "một lát nữa gọi",
         "hai vợ chồng tôi": "hai vợ chồng tôi", "ba nó đi vắng": "ba nó đi vắng", "một nửa": "một nửa", "chủ nhật": "chủ nhật", "một hai hôm nữa": "một hai hôm nữa",
         "một củ": "1000000", "hai củ rưỡi": "2500000", "18tr": "18000000", "1tr5": "1500000", "củ khoai": "củ khoai", "10 giờ": "10 giờ", "ngày 15": "ngày 15", "300000": "300000"}
    bad = [(a, b, convert(a)[0]) for a, b in T.items() if convert(a)[0] != b]
    assert not bad, bad
    assert convert("đã trả hai triệu rưỡi hai hôm trước rồi")[0] == "đã trả 2500000 2 hôm trước rồi"
    assert convert("tôi trả rồi 1 triệu ba hôm trước nhé")[0] == "tôi trả rồi 1000000 3 hôm trước nhé"
    assert convert("đóng một triệu hai trước nha")[0] == "đóng 1200000 trước nha"
    assert convert("anh trả một triệu rưỡi trước", [("M", "một triệu")]) == ("anh trả 1500000 trước", [("M", "1500000")], True)
    assert convert("tối thứ bảy em đóng bảy trăm", [("T", "tối thứ bảy"), ("M", "bảy trăm")]) == ("tối thứ 7 em đóng 700", [("T", "tối thứ 7"), ("M", "700")], True)
    print("ok", len(T) + 2)
