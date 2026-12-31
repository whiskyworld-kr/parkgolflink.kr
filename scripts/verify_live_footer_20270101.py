#!/usr/bin/env python3
"""파크골프링크 — 푸터 문의 링크 표기 통일(문의 → 문의하기) 라이브 검증.

- sitemap.xml 93 URL 전수(?cb=): HTTP 200 93/93 · 푸터 `<a href="/contact.html">문의하기</a>` 1회 이상 · 옛 `>문의</a>` 0
- 스팟: / · /guide/ · /contact.html · /course/gyeonggi/gyeonggi-dangjeong-parkgolf/
  (푸터 링크 4개 = 소개·문의하기·개인정보처리방침·이용약관·운영기준, 문의 이메일 링크 유지, 당정 화·목·토 노출)
- sitemap.xml 93 URL · robots.txt · google86024c57f47f9ef7.html · CNAME 무변경(dist 해시 일치)
결과: qa/live_verify_footer_20270101.json
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QA_DIR = ROOT / "qa"
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
CB = str(int(time.time()))
OLD = '>문의</a>'
NEW = '<a href="/contact.html">문의하기</a>'


def fetch(url: str, tries: int = 3) -> tuple[int, bytes]:
    last = (0, b"")
    for _ in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", "Pragma": "no-cache"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = (e.code, b"")
            if e.code == 404:
                return last
        except Exception as e:  # noqa
            last = (0, str(e).encode())
        time.sleep(1.5)
    return last


def cb(path: str) -> str:
    return f"{ORIGIN}{path}?cb={CB}"


report: dict = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "cb": CB, "fails": []}
fails = report["fails"]

# 1) sitemap
code, raw = fetch(cb("/sitemap.xml"))
sm = raw.decode("utf-8", "replace")
urls = re.findall(r"<loc>(.*?)</loc>", sm)
report["sitemap"] = {"http": code, "urls": len(urls)}
if code != 200 or len(urls) != 93:
    fails.append(f"sitemap http={code} urls={len(urls)}")

# 2) 93 URL 전수
perp = {"ok200": 0, "new": 0, "old": 0, "bad": []}
for u in urls:
    path = u.replace(ORIGIN, "")
    sep = "&" if "?" in path else "?"
    c, b = fetch(f"{ORIGIN}{path}{sep}cb={CB}")
    t = b.decode("utf-8", "replace")
    if c != 200:
        perp["bad"].append([path, c])
        continue
    perp["ok200"] += 1
    n = t.count(NEW)
    if n >= 1:
        perp["new"] += 1
    if OLD in t or re.search(r'<a href="/contact\.html">문의</a>', t):
        perp["old"] += 1
        perp["bad"].append([path, "old_footer"])
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["new"] != len(urls):
    fails.append(f"new footer {perp['new']}/{len(urls)}")
if perp["old"] != 0:
    fails.append(f"old footer {perp['old']}")

# 3) 스팟
spot_paths = ["/", "/guide/", "/contact.html", "/course/gyeonggi/gyeonggi-dangjeong-parkgolf/"]
spots = {}
for p in spot_paths:
    c, b = fetch(cb(p))
    t = b.decode("utf-8", "replace")
    m = re.search(r'<nav class="footer-links"[^>]*>(.*?)</nav>', t, re.S)
    links = re.findall(r"<a href=\"([^\"]+)\">([^<]+)</a>", m.group(1)) if m else []
    spots[p] = {
        "http": c,
        "footer_links": [x[1] for x in links],
        "new": t.count(NEW),
        "old": t.count(OLD),
        "mailto": t.count('class="footer-mail" href="mailto:gentlemcw@gmail.com"'),
    }
    if c != 200 or spots[p]["new"] < 1 or spots[p]["old"] != 0 or len(links) != 4 or spots[p]["mailto"] != 1:
        fails.append(f"spot {p} {spots[p]}")
dang = spots["/course/gyeonggi/gyeonggi-dangjeong-parkgolf/"]
c, b = fetch(cb("/course/gyeonggi/gyeonggi-dangjeong-parkgolf/"))
dt = b.decode("utf-8", "replace")
dang["hwatokto"] = dt.count("화·목·토")
dang["hwatokto_visible_text"] = "화·목·토" in re.sub(r"<[^>]+>", " ", dt)
if dang["hwatokto_visible_text"] is not True:
    fails.append("dangjeong 화·목·토 not visible")
report["spots"] = spots

# 4) 고정 파일 무변경 (dist 해시 대조)
fixed = {}
for name in ["robots.txt", "sitemap.xml", "google86024c57f47f9ef7.html", "CNAME", ".nojekyll"]:
    local = (ROOT / "dist" / name).read_bytes()
    c, b = fetch(cb("/" + name))
    fixed[name] = {
        "http": c,
        "local_sha256": hashlib.sha256(local).hexdigest(),
        "live_sha256": hashlib.sha256(b).hexdigest(),
        "same": hashlib.sha256(local).hexdigest() == hashlib.sha256(b).hexdigest(),
    }
    if c != 200 or not fixed[name]["same"]:
        fails.append(f"fixed {name} http={c} same={fixed[name]['same']}")
report["fixed"] = fixed

report["pass"] = len(fails) == 0
QA_DIR.mkdir(parents=True, exist_ok=True)
out = QA_DIR / "live_verify_footer_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
print(json.dumps(spots, ensure_ascii=False))
print(json.dumps({k: v["same"] for k, v in fixed.items()}, ensure_ascii=False))
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
