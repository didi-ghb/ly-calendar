#!/usr/bin/env python3
"""立法院會議 ICS 產生器（資料來源：LYAPI /v2/meets，CC-BY-4.0）。

用法：
  python -I update_calendar.py --out docs                 # 連線抓資料（GitHub Actions 用）
  python -I update_calendar.py --input meets.json --out docs   # 離線測試，meets.json 為 {"meets":[...]} 或陣列

設計重點：
- 一個「會議資料」（一個開會日）= 一個 VEVENT；UID 用會議編號，缺編號時用雜湊。
- 資料沒變就不重寫檔案（比對時忽略 DTSTAMP），避免無意義的 commit。
- 日曆分為 all / 院會 / 黨團協商 / 公聽會 / 各委員會 / 公廣關注。
- 只放公開會議資料；不處理任何帳號、金鑰或個資。
"""
import argparse, datetime as dt, hashlib, json, re, sys, time, urllib.request, urllib.parse

API = "https://ly.govapi.tw/v2/meets"
TZ = "Asia/Taipei"
DELAY = 3.5          # LYAPI 要求請求間隔（實測約 3.4 秒以上）
MAX_PAGES = 6        # 每頁 100 筆，依日期由新到舊；只需最近幾頁
UA = "ly-calendar/0.1 (public meeting calendar; CC-BY-4.0 attribution)"

# 公廣集團（Taiwan Broadcasting System，公視基金會旗下各台）相關機關：文化部（主管機關）、國家通訊傳播委員會（廣電主管）、
# 客家委員會（客家電視台）。不含數位發展部（無公廣關聯）、原住民族委員會（原民台 2014 年已離開集團）。
ORG_RE = re.compile(r"文化部|國家通訊傳播|客家委員會|公共電視")
KW_RE = re.compile(r"公視|公共電視|公共媒體|公廣|客家電視|客家公共傳播|華視|TaiwanPlus|Taiwan Plus")
CULTURE_COMMITTEE = "教育及文化委員會"

# 委員會英文名（立法院英文網站 Standing Committees；程序委員會取自委員任職紀錄）轉成檔名。
# 以名稱對應而非代號（代號換屆後可能改變）；沒對到的新委員會退回 committee-<代號>.ics。
COMMITTEE_SLUG = {
    "內政委員會": "internal-administration",
    "社會福利及衛生環境委員會": "social-welfare-environmental-hygiene",
    "司法及法制委員會": "judiciary-organic-laws",
    "交通委員會": "transportation",
    "教育及文化委員會": "education-culture",
    "財政委員會": "finance",
    "經濟委員會": "economics",
    "外交及國防委員會": "foreign-affairs-defense",
    "程序委員會": "procedure",
}


def fetch_all(past_days):
    cutoff = (dt.date.today() - dt.timedelta(days=past_days)).isoformat()
    out, seen = [], set()
    for page in range(1, MAX_PAGES + 1):
        q = urllib.parse.urlencode({"limit": 100, "page": page})  # 不限屆期，依日期由新到舊
        req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.load(r)
        meets = j.get("meets", [])
        for m in meets:
            key = m.get("會議代碼") or json.dumps(m.get("日期"))
            if key not in seen:
                seen.add(key)
                out.append(m)
        if not meets or page >= j.get("total_page", 1):
            break
        # 排序為日期由新到舊；整頁都早於 cutoff 就停
        if all(max(m.get("日期") or ["0"]) < cutoff for m in meets):
            break
        time.sleep(DELAY)
    return out


def esc(s):
    return (str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n"))


def fold(line):
    """RFC 5545：每行不超過 75 octets，以 CRLF+空白續行（不切斷 UTF-8 字元）。"""
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    parts, cur, curlen = [], "", 0
    limit = 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if curlen + n > limit:
            parts.append(cur)
            cur, curlen, limit = "", 0, 74
        cur += ch
        curlen += n
    parts.append(cur)
    return "\r\n ".join(parts)


def roc_to_iso(s):
    m = re.search(r"(\d{2,3})年(\d{1,2})月(\d{1,2})日", s or "")
    return f"{int(m[1]) + 1911:04d}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None


def short_name(m, cm):
    name = cm.get("會議名稱") or m.get("會議標題") or ""
    name = re.sub(r"^立法院", "", name)
    name = re.sub(r"第\d+屆第\d+會期", "", name)
    return name.strip() or "立法院會議"


def info_by_date(m):
    """議事網資料以（日期, 開始時間）對應；同日有上午、下午兩場時不會張冠李戴。"""
    d = {}
    for x in m.get("議事網資料") or []:
        for ds in x.get("日期") or []:
            iso = roc_to_iso(ds)
            if not iso:
                continue
            t = re.search(r"(\d{1,2}):(\d{2})", ds)
            key = (iso, f"{int(t[1]):02d}:{t[2]}" if t else "")
            d.setdefault(key, x)
    return d


def is_gongguang(m, cm):
    orgs = m.get("機關") or []
    text = cm.get("會議事由") or ""
    culture = CULTURE_COMMITTEE in (cm.get("會議單位") or "") or CULTURE_COMMITTEE in (m.get("會議標題") or "")
    star = any(ORG_RE.search(o) for o in orgs) or bool(KW_RE.search(text))
    return culture or star, star


def build_events(meets):
    events = []
    for m in meets:
        infos = info_by_date(m)
        for cm in m.get("會議資料") or []:
            day = cm.get("日期") or ((m.get("日期") or [None])[0])
            if not day:
                continue
            start, end = cm.get("開始時間"), cm.get("結束時間")
            no = (cm.get("會議編號") or "").strip()
            if no:
                # 院會多日共用同一個會議編號，所以 UID 要加日期（同日不同場者編號不同）
                uid = f"{no}-{day}@ly-calendar"
            else:
                raw = "|".join([str(m.get("會議代碼")), day, str(start), str(cm.get("會議地點"))])
                uid = hashlib.sha1(raw.encode()).hexdigest()[:20] + "@ly-calendar"
            keep, star = is_gongguang(m, cm)
            kind = m.get("會議種類") or ""
            title = short_name(m, cm)
            reason = (cm.get("會議事由") or "").strip()
            if kind == "院會":
                title = f"院會 {title}"
            if kind == "黨團協商":
                first = reason.splitlines()[0] if reason else ""
                title = f"{title}：{first[:40]}"
            summary = ("★" if star else "") + title
            hm = (start or "")[11:16]
            info = infos.get((day, hm)) or infos.get((day, "")) or {}
            lines = []
            if cm.get("委員會召集委員"):
                lines.append(f"召集人：{cm['委員會召集委員']}")
            if cm.get("會議時間區間"):
                lines.append(f"時間：{cm['會議時間區間']}")
            if reason:
                lines += ["", "會議事由：", reason]
            lines.append("")
            if cm.get("ppg_url"):
                lines.append(f"詳細頁：{cm['ppg_url']}")
            for l in info.get("連結") or []:
                if l.get("連結"):
                    lines.append(f"{l.get('標題') or '連結'}：{l['連結']}")
            for a in info.get("附件") or []:
                if a.get("連結"):
                    lines.append(f"{a.get('標題') or '附件'}：{a['連結']}")
            lines += ["", "資料來源：LYAPI（OpenFun），CC-BY-4.0；以立法院官方公告為準。"]
            events.append({
                "uid": uid, "summary": summary, "desc": "\n".join(lines),
                "loc": cm.get("會議地點") or "", "start": start, "end": end, "day": day,
                "kind": kind, "codes": m.get("委員會代號") or [],
                "code_names": m.get("委員會代號:str") or [],
                "gg": keep,
            })
    events.sort(key=lambda e: (e["day"], e["start"] or "", e["uid"]))
    return events


def dtfmt(iso):
    return re.sub(r"[-:]", "", iso)[:15]


VTZ = ("BEGIN:VTIMEZONE\r\nTZID:Asia/Taipei\r\nBEGIN:STANDARD\r\nDTSTART:19700101T000000\r\n"
       "TZOFFSETFROM:+0800\r\nTZOFFSETTO:+0800\r\nTZNAME:CST\r\nEND:STANDARD\r\nEND:VTIMEZONE\r\n")


def render(name, desc, events, stamp):
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ly-calendar//zh-TW//", "CALSCALE:GREGORIAN",
           "METHOD:PUBLISH", f"X-WR-CALNAME:{esc(name)}", f"X-WR-CALDESC:{esc(desc)}", f"X-WR-TIMEZONE:{TZ}"]
    body = "\r\n".join(fold(l) for l in out) + "\r\n" + VTZ
    for e in events:
        v = ["BEGIN:VEVENT", f"UID:{e['uid']}", f"DTSTAMP:{stamp}"]
        if e["start"]:
            v.append(f"DTSTART;TZID={TZ}:{dtfmt(e['start'])}")
            end = e["end"] or e["start"]
            v.append(f"DTEND;TZID={TZ}:{dtfmt(end)}")
        else:
            d = e["day"].replace("-", "")
            nxt = (dt.date.fromisoformat(e["day"]) + dt.timedelta(days=1)).strftime("%Y%m%d")
            v += [f"DTSTART;VALUE=DATE:{d}", f"DTEND;VALUE=DATE:{nxt}"]
        v.append(f"SUMMARY:{esc(e['summary'])}")
        if e["loc"]:
            v.append(f"LOCATION:{esc(e['loc'])}")
        v.append(f"DESCRIPTION:{esc(e['desc'])}")
        v.append("END:VEVENT")
        body += "\r\n".join(fold(l) for l in v) + "\r\n"
    return body + "END:VCALENDAR\r\n"


def strip_stamp(s):
    return re.sub(r"DTSTAMP:\S+\r\n", "", s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs")
    ap.add_argument("--input")
    ap.add_argument("--past-days", type=int, default=60)
    a = ap.parse_args()

    if a.input:
        data = json.load(open(a.input, encoding="utf-8"))
        meets = data["meets"] if isinstance(data, dict) else data
    else:
        meets = fetch_all(a.past_days)
    cutoff = (dt.date.today() - dt.timedelta(days=a.past_days)).isoformat()
    events = [e for e in build_events(meets) if e["day"] >= cutoff]
    if not events:
        sys.exit("沒有取得任何事件，不覆寫既有檔案")

    cals = {"all.ics": ("立法院會議（全部）", "立法院全部公開會議", events),
            "tbs.ics": ("立法院會議｜公廣關注", "公廣集團（公視基金會旗下各台）：教文委員會全部，加上文化部、國家通訊傳播委員會、客家委員會或公視相關關鍵字的會議（★）",
                              [e for e in events if e["gg"]]),
            "plenary.ics": ("立法院會議｜院會", "院會", [e for e in events if e["kind"] == "院會"]),
            "caucus.ics": ("立法院會議｜黨團協商", "朝野黨團協商", [e for e in events if e["kind"] == "黨團協商"]),
            "hearing.ics": ("立法院會議｜公聽會", "公聽會", [e for e in events if e["kind"] == "公聽會"])}
    names = {}
    for e in events:
        if e["kind"] in ("委員會", "聯席會議"):
            for c, n in zip(e["codes"], e["code_names"] or [None] * len(e["codes"])):
                names.setdefault(c, n or f"委員會{c}")
    for c, n in sorted(names.items()):
        slug = COMMITTEE_SLUG.get(n) or f"committee-{c}"
        cals[f"{slug}.ics"] = (f"立法院會議｜{n}", n,
                               [e for e in events if e["kind"] in ("委員會", "聯席會議") and c in e["codes"]])

    import os
    os.makedirs(a.out, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    changed = []
    for fn, (nm, ds, evs) in cals.items():
        text = render(nm, ds, evs, stamp)
        path = os.path.join(a.out, fn)
        old = open(path, encoding="utf-8", newline="").read() if os.path.exists(path) else None
        if old is None or strip_stamp(old) != strip_stamp(text):
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            changed.append(fn)
    import html
    rows = "".join(f'<tr><td><a href="{html.escape(fn)}">{html.escape(fn)}</a></td><td>{html.escape(nm)}</td><td>{len(evs)} 場</td></tr>'
                   for fn, (nm, ds, evs) in cals.items())
    page = ('<!DOCTYPE html><html lang="zh-TW"><head><meta charset="utf-8"><title>立法院會議日曆</title></head><body>'
            '<h1>立法院會議日曆</h1><p>在 Google 日曆以「透過網址新增」貼上下列檔案的完整網址即可訂閱。'
            '資料來源：LYAPI（CC-BY-4.0）；一律以立法院官方公告為準。</p>'
            f'<table border="1" cellpadding="6">{rows}</table></body></html>')
    open(os.path.join(a.out, "index.html"), "w", encoding="utf-8").write(page)
    # 刪除不再產生的舊 ICS（改名、委員會消失等），避免舊檔留在 repo 卻不再更新
    for fn in os.listdir(a.out):
        if fn.endswith(".ics") and fn not in cals:
            os.remove(os.path.join(a.out, fn))
            changed.append(f"（刪除 {fn}）")
    idx = "\n".join(f"{fn}\t{nm}\t{len(evs)} 場" for fn, (nm, ds, evs) in cals.items()) + "\n"
    open(os.path.join(a.out, "index.txt"), "w", encoding="utf-8").write(idx)
    print(f"事件 {len(events)} 筆；更新檔案：{changed or '無變動'}")


if __name__ == "__main__":
    main()
