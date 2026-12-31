#!/usr/bin/env python3
"""파크골프링크 — PG-AI-COPYFIX-20270101 정책 4페이지 카피 미세 다듬기 라이브 검증.

1) sitemap.xml 93 URL 전수(?cb= 캐시 버스터): HTTP 200 93/93 · index,follow 93/93 · 금지어 0
   · 보이는 글자 '미확인' 0 · '검증 완료' 0 · 기술 토큰 0
   · 정책 4페이지(about/contact/privacy/terms) 라이브 sha256 = 로컬 dist sha256
   · 비정책 89페이지 라이브 sha256 = 직전 배포(gh-pages 38460a2) 내용과 동일(무변경)
2) 정책 4페이지 본문(보이는 글자):
   - 옛 문구 0(about: 함께 더 정확하게 만들기·목표로 합니다·문의 페이지·반영하겠습니다
     contact: 필요한 내용을 반영하겠습니다·순서대로 확인합니다·관외 이용 여부
     privacy: 현재 단계에서는·뒤로가기 동선·임시 저장소·공개 운영·회신 목적·개인을 식별하는
     terms: 공개 운영·위치 지역·화면에도 표시하지 않습니다·운영자는·수정 여부를 결정합니다·고지합니다)
   - 새 문구 존재, 법적 필수 문구·면책·독립 운영·시행일 유지
   - contact: gentlemcw@gmail.com 표시 + mailto: 링크 + 이메일 보내기 버튼 보존
3) 고정 파일(robots.txt·sitemap.xml·인증파일·CNAME·.nojekyll) 해시 dist·직전 배포와 동일
4) 라이브 Playwright 360×780(2x): about·contact overflow 0px · console 0 · h1·contact 이메일/버튼
   첫 화면 노출(버튼 높이 50px) 확인, 캡처 2장
   /workspace/downloads/parkgolf_policy_20270101/policy-about-m360.png · policy-contact-m360.png
결과: qa/live_verify_policy_20270101.json

실행: python3 scripts/verify_live_policy_20270101.py [--main-sha <sha>] [--gh-pages-sha <sha>] [--prev-gh-pages <sha>]
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

_LIBS = "/workspace/.libs/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(_LIBS):
    os.environ["LD_LIBRARY_PATH"] = _LIBS + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
SHOTS = Path("/workspace/downloads/parkgolf_policy_20270101")
ORIGIN = "https://parkgolflink.kr"
UA = "ParkGolfLink-QA/1.0 (read-only site verification; gentlemcw@gmail.com)"
FORBIDDEN = "\uc2fc"
TOKENS = ["UNKNOWN", "UNVERIFIED", "NEED_REVIEW", "VERIFIED_CANDIDATE", "null", "index,follow", "sitemap.xml", "robots.txt"]
PHONE_CHECK = "전화 확인 필요"
CB = str(int(time.time()))

POLICY = ["/about.html", "/contact.html", "/privacy.html", "/terms.html"]

OLD_PHRASES = {
    "/about.html": ["함께 더 정확하게 만들기", "목표로 합니다", ">문의 페이지<", "공식 안내를 확인한 뒤 반영하겠습니다"],
    "/contact.html": ["필요한 내용을 반영하겠습니다", "순서대로 확인합니다", "관외 이용 여부", "운영기관 안내 주소가"],
    "/privacy.html": ["현재 단계에서는", "뒤로가기 동선", "임시 저장소", "공개 운영", "회신 목적", "개인을 식별하는", "문의 안내</a>", "작성했으며"],
    "/terms.html": ["공개 운영", "위치 지역", "화면에도 표시하지 않습니다", "운영자는", "수정 여부를 결정합니다", "고지합니다", ">문의 페이지<", "사이트는 정보의 정확성", "사이트에서 연결되는"],
}

NEW_PHRASES = {
    "/about.html": ["잘못된 정보가 있으면 알려 주세요", "운영기관 안내를 확인한 뒤 바로 고치겠습니다", "계속 다듬어 가겠습니다", ">문의하기</a>"],
    "/contact.html": ["확인하고 고치겠습니다", "받은 순서대로 확인하고 답장드립니다", "타지역 주민 이용 여부", "운영기관 안내 페이지 주소", "답장을 드리는 데에만 사용합니다"],
    "/privacy.html": ["현재 파크골프링크에는", "뒤로 가기를 눌렀을 때 보던 자리로 돌아갈 수 있도록", "모으는 항목과 이유, 보관 기간", "시행일 2026-12-31", "제3자에게 제공하지 않습니다", ">문의하기</a>"],
    "/terms.html": ["위치와 지역", "사실과 다르면 바로 고치겠습니다", "파크골프링크는 정보의 정확성을 유지하기 위해", "시행일 2026-12-31", "책임을 지지 않습니다", ">문의하기</a>"],
}

LEGAL_KEEP = {
    "/about.html": ["파크골프링크가 하지 않는 일", "실제 예약과 이용은 각 구장의 운영기관 안내에 따라 주세요"],
    "/contact.html": ["gentlemcw@gmail.com", "이메일 보내기", "[파크골프링크 문의]", "예약과 이용 문의는 해당 구장의 운영기관에 직접 문의해 주세요"],
    "/privacy.html": ["제3자에게 제공하지 않습니다", "광고·통계 도구: 사용하지 않음", "쿠키: 사용하지 않음", "시행일 2026-12-31"],
    "/terms.html": ["책임을 지지 않습니다", "운영기관 안내가 우선합니다", "시행일: 2026-12-31", "구장 예약이나 요금 결제를 대신하지 않습니다"],
}
LEGAL_KEEP_RAW = {"/contact.html": ["mailto:gentlemcw@gmail.com", "mailto:gentlemcw@gmail.com?subject=%5B파크골프링크%20문의%5D"]}
COMMON_KEEP = ["© 2026 파크골프링크", "독립 정보 사이트입니다", "gentlemcw@gmail.com", ">문의하기</a>", 'class="footer-mail" href="mailto:gentlemcw@gmail.com"']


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
        except Exception as e:  # noqa: BLE001
            last = (0, str(e).encode())
        time.sleep(1.5)
    return last


def cb(path: str) -> str:
    sep = "&" if "?" in path else "?"
    return f"{ORIGIN}{path}{sep}cb={CB}"


def visible_text(doc: str) -> str:
    t = re.sub(r"(?is)<head.*?</head>", "", doc)
    t = re.sub(r"(?is)<script.*?</script>", "", t)
    t = re.sub(r"(?is)<style.*?</style>", "", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t).replace("\u00a0", " ")
    return re.sub(r"\s+", " ", t).strip()


def main_html(doc: str) -> str:
    m = re.search(r"(?s)<main.*?</main>", doc)
    return m.group(0) if m else doc


def prev_gh_pages_bytes(prev_sha: str, rel: str) -> bytes | None:
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "show", f"{prev_sha}:{rel}"], capture_output=True, check=False)
        return out.stdout if out.returncode == 0 else None
    except Exception:  # noqa: BLE001
        return None


parser = argparse.ArgumentParser()
parser.add_argument("--main-sha", default="")
parser.add_argument("--gh-pages-sha", default="")
parser.add_argument("--prev-gh-pages", default="38460a2")
args = parser.parse_args()

report: dict = {
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "cb": CB,
    "main_sha": args.main_sha,
    "gh_pages_sha": args.gh_pages_sha,
    "prev_gh_pages": args.prev_gh_pages,
    "fails": [],
}
fails = report["fails"]

# 1) sitemap
code, raw = fetch(cb("/sitemap.xml"))
sm = raw.decode("utf-8", "replace")
urls = re.findall(r"<loc>(.*?)</loc>", sm)
report["sitemap"] = {"http": code, "urls": len(urls)}
if code != 200 or len(urls) != 93:
    fails.append(f"sitemap http={code} urls={len(urls)}")

# 2) 93 URL 전수
policy_set = set(POLICY)
perp = {
    "ok200": 0, "index_follow": 0, "noindex": 0, "banned": 0, "mihwakin": 0,
    "check_need_total": 0, "phone_check": 0, "tech_tokens": 0, "geomdung": 0,
    "policy_same_as_dist": 0, "policy_bad": [], "non_policy_same_as_dist": 0, "non_policy_bad": [],
    "non_policy_same_as_prev": 0, "non_policy_changed_since_prev": [], "bad": [],
}
live_docs: dict[str, str] = {}
for u in urls:
    path = u.replace(ORIGIN, "")
    c, b = fetch(cb(path))
    t = b.decode("utf-8", "replace")
    if c != 200:
        perp["bad"].append([path, c])
        continue
    perp["ok200"] += 1
    live_docs[path] = t
    if '<meta name="robots" content="index,follow">' in t:
        perp["index_follow"] += 1
    if "noindex" in t.lower():
        perp["noindex"] += 1
    if FORBIDDEN in t:
        perp["banned"] += 1
    vt = visible_text(t)
    perp["mihwakin"] += vt.count("미확인")
    perp["geomdung"] += vt.count("검증 완료")
    perp["check_need_total"] += vt.count("확인 필요")
    perp["phone_check"] += vt.count(PHONE_CHECK)
    perp["tech_tokens"] += sum(vt.count(x) for x in TOKENS)
    rel = path.lstrip("/") + "index.html" if path.endswith("/") else path.lstrip("/")
    local = (DIST / rel).read_bytes()
    same_dist = hashlib.sha256(b).hexdigest() == hashlib.sha256(local).hexdigest()
    if path in policy_set:
        if same_dist:
            perp["policy_same_as_dist"] += 1
        else:
            perp["policy_bad"].append(path)
    else:
        if same_dist:
            perp["non_policy_same_as_dist"] += 1
        else:
            perp["non_policy_bad"].append(path)
        prev = prev_gh_pages_bytes(args.prev_gh_pages, rel)
        if prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest():
            perp["non_policy_same_as_prev"] += 1
        else:
            perp["non_policy_changed_since_prev"].append(path)
report["all_urls"] = perp
if perp["ok200"] != len(urls):
    fails.append(f"ok200 {perp['ok200']}/{len(urls)}")
if perp["index_follow"] != len(urls) or perp["noindex"]:
    fails.append(f"robots meta index_follow={perp['index_follow']} noindex={perp['noindex']}")
if perp["banned"] or perp["mihwakin"] or perp["tech_tokens"] or perp["geomdung"]:
    fails.append(f"banned={perp['banned']} mihwakin={perp['mihwakin']} geomdung={perp['geomdung']} tech={perp['tech_tokens']}")
if perp["check_need_total"] != perp["phone_check"]:
    fails.append(f"확인 필요 {perp['check_need_total']} != 전화 확인 필요 {perp['phone_check']}")
if perp["policy_same_as_dist"] != 4:
    fails.append(f"policy live != dist {perp['policy_same_as_dist']}/4 bad={perp['policy_bad']}")
if perp["non_policy_same_as_dist"] != 89:
    fails.append(f"non-policy live != dist {perp['non_policy_same_as_dist']}/89 bad={perp['non_policy_bad'][:5]}")
if perp["non_policy_same_as_prev"] != 89:
    fails.append(f"non-policy changed since prev: {perp['non_policy_changed_since_prev'][:5]}")

# 3) 정책 4페이지 본문 검사
policy_rec: dict = {}
for path in POLICY:
    doc = live_docs.get(path, "")
    if not doc:
        fails.append(f"{path} missing")
        continue
    mh = main_html(doc)
    mv = visible_text(mh)
    full_vis = visible_text(doc)
    raw_join = doc
    old_raw = {o: raw_join.count(o) for o in OLD_PHRASES[path] if raw_join.count(o)}
    old_vis = {o: mv.count(o) for o in OLD_PHRASES[path] if not o.startswith(">") and mv.count(o)}
    new_vis = {n: mv.count(n) for n in NEW_PHRASES[path] if not n.startswith(">")}
    new_raw = {n: raw_join.count(n) for n in NEW_PHRASES[path] if n.startswith(">")}
    new_missing = [n for n, c in new_vis.items() if c == 0] + [n for n, c in new_raw.items() if c == 0]
    legal_vis = {k: mv.count(k) for k in LEGAL_KEEP[path]}
    legal_raw = {k: raw_join.count(k) for k in LEGAL_KEEP_RAW.get(path, [])}
    legal_missing = [k for k, c in legal_vis.items() if c == 0] + [k for k, c in legal_raw.items() if c == 0]
    common_vis = {k: full_vis.count(k) for k in COMMON_KEEP if not k.startswith((">", "class="))}
    common_raw = {k: raw_join.count(k) for k in COMMON_KEEP if k.startswith((">", "class="))}
    common_missing = [k for k, c in common_vis.items() if c == 0] + [k for k, c in common_raw.items() if c == 0]
    mailto_count = raw_join.count("mailto:gentlemcw@gmail.com")
    rec = {
        "h1": html.unescape(re.search(r"<h1>(.*?)</h1>", doc).group(1)) if re.search(r"<h1>(.*?)</h1>", doc) else "",
        "old_hits_raw": old_raw,
        "old_hits_visible": old_vis,
        "new_visible": new_vis,
        "new_raw": new_raw,
        "new_missing": new_missing,
        "legal_visible": legal_vis,
        "legal_raw": legal_raw,
        "legal_missing": legal_missing,
        "common_visible": common_vis,
        "common_raw": common_raw,
        "common_missing": common_missing,
        "mailto_count": mailto_count,
        "email_btn": ">이메일 보내기</a>" in raw_join,
        "email_text": "gentlemcw@gmail.com" in full_vis,
    }
    rec["ok"] = not old_raw and not old_vis and not new_missing and not legal_missing and not common_missing and mailto_count >= 1
    if path == "/contact.html":
        rec["ok"] = rec["ok"] and rec["email_btn"] and rec["email_text"] and mailto_count >= 3 and legal_raw.get("mailto:gentlemcw@gmail.com?subject=%5B파크골프링크%20문의%5D", 0) >= 1
    if path in ("/privacy.html", "/terms.html"):
        rec["ok"] = rec["ok"] and "공개 운영" not in doc
    policy_rec[path] = rec
    if not rec["ok"]:
        fails.append(f"policy {path} check failed: {rec}")
report["policy"] = policy_rec

# 4) 고정 파일 무변경
fixed = {}
for name in ["robots.txt", "sitemap.xml", "google86024c57f47f9ef7.html", "CNAME", ".nojekyll"]:
    local = (DIST / name).read_bytes()
    c, b = fetch(cb("/" + name))
    same = hashlib.sha256(local).hexdigest() == hashlib.sha256(b).hexdigest()
    prev = prev_gh_pages_bytes(args.prev_gh_pages, name)
    same_prev = prev is not None and hashlib.sha256(prev).hexdigest() == hashlib.sha256(b).hexdigest()
    fixed[name] = {"http": c, "same": same, "same_prev": same_prev, "sha256": hashlib.sha256(local).hexdigest()}
    if c != 200 or not same or not same_prev:
        fails.append(f"fixed {name} http={c} same={same} same_prev={same_prev}")
report["fixed"] = fixed

# 5) 라이브 Playwright 360×780(2x)
SHOTS.mkdir(parents=True, exist_ok=True)
pw: dict = {"console_errors": [], "page_errors": [], "http_ge_400": [], "shots": {}, "pages": {}}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2)
        for path, shot_name in (
            ("/about.html", "policy-about-m360.png"),
            ("/contact.html", "policy-contact-m360.png"),
        ):
            page = ctx.new_page()
            page.on("console", lambda m: pw["console_errors"].append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: pw["page_errors"].append(str(e)))
            page.on("response", lambda r: pw["http_ge_400"].append(f"{r.status} {r.url}") if r.status >= 400 else None)
            resp = page.goto(cb(path), wait_until="load", timeout=30000)
            page.wait_for_timeout(300)
            m = page.evaluate(
                """() => {
                  const vw = window.innerWidth;
                  const vh = window.innerHeight;
                  const docEl = document.documentElement;
                  const h1 = document.querySelector('h1');
                  const hr = h1 ? h1.getBoundingClientRect() : null;
                  const bodyText = document.body ? document.body.innerText : '';
                  const btn = Array.from(document.querySelectorAll('a.btn')).find(a => a.innerText.trim() === '이메일 보내기');
                  const br = btn ? btn.getBoundingClientRect() : null;
                  const mailLinks = Array.from(document.querySelectorAll('a[href^="mailto:gentlemcw@gmail.com"]')).map(a => ({
                    text: a.innerText.trim(), href: a.getAttribute('href'),
                    top: Math.round(a.getBoundingClientRect().top), bottom: Math.round(a.getBoundingClientRect().bottom),
                    height: Math.round(a.getBoundingClientRect().height), aboveFold: a.getBoundingClientRect().bottom <= vh,
                  }));
                  const chips = Array.from(document.querySelectorAll('.page-head .meta-chip')).map(x => x.innerText.replace(/\\s+/g, ' ').trim());
                  return {
                    overflowPx: Math.max(0, Math.max(docEl.scrollWidth, document.body.scrollWidth) - vw),
                    h1Visible: !!(hr && hr.width > 0 && hr.height > 0),
                    h1: h1 ? h1.innerText.replace(/\\u00a0/g, ' ') : null,
                    chips,
                    emailText: bodyText.includes('gentlemcw@gmail.com'),
                    btn: btn ? { text: btn.innerText.trim(), top: Math.round(br.top), bottom: Math.round(br.bottom), height: Math.round(br.height), aboveFold: br.bottom <= vh } : null,
                    mailLinks,
                    bodyFont: parseFloat(getComputedStyle(document.body).fontSize),
                    visibleText: bodyText,
                  };
                }"""
            )
            shot = SHOTS / shot_name
            page.screenshot(path=str(shot))
            pw["shots"][shot_name] = str(shot)
            vt = m.pop("visibleText")
            pw["pages"][path] = {"status": resp.status if resp else None, "metrics": m}
            if resp is None or resp.status != 200:
                fails.append(f"pw {path} http {resp.status if resp else None}")
            if m["overflowPx"] != 0 or not m["h1Visible"]:
                fails.append(f"pw {path} layout overflow={m['overflowPx']} h1Visible={m['h1Visible']}")
            if m["emailText"] is not True:
                fails.append(f"pw {path} email text missing")
            if path == "/contact.html":
                b = m["btn"]
                if not b or b["height"] != 50 or not b["aboveFold"]:
                    fails.append(f"pw contact button: {b}")
                if not any(x["aboveFold"] and x["href"] == "mailto:gentlemcw@gmail.com" for x in m["mailLinks"]):
                    fails.append(f"pw contact email link not above fold: {m['mailLinks']}")
            if FORBIDDEN in vt or "미확인" in vt or "검증 완료" in vt:
                fails.append(f"pw {path} forbidden/mihwakin text found")
            page.close()
        ctx.close()
        browser.close()
except Exception as e:  # noqa: BLE001
    pw["error"] = str(e)
    fails.append(f"playwright error: {e}")
if pw["console_errors"] or pw["page_errors"] or pw["http_ge_400"]:
    fails.append(f"pw errors: console={pw['console_errors'][:2]} page={pw['page_errors'][:2]} http={pw['http_ge_400'][:2]}")
report["playwright"] = pw

report["pass"] = len(fails) == 0
QA_DIR.mkdir(parents=True, exist_ok=True)
out = QA_DIR / "live_verify_policy_20270101.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: report[k] for k in ["sitemap", "all_urls", "pass", "fails"]}, ensure_ascii=False))
print(json.dumps({p: {k: v for k, v in r.items() if k in ("ok", "old_hits_raw", "new_missing", "legal_missing", "common_missing", "mailto_count", "email_btn")} for p, r in policy_rec.items()}, ensure_ascii=False))
print(json.dumps({k: (v["same"], v["same_prev"]) for k, v in fixed.items()}, ensure_ascii=False))
print(json.dumps({k: v["metrics"] for k, v in pw["pages"].items()}, ensure_ascii=False)[:1600])
print("report:", out)
raise SystemExit(0 if report["pass"] else 1)
