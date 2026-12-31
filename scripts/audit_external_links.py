#!/usr/bin/env python3
"""파크골프링크 (ParkGolfLink) — 외부 링크 · 혼합 콘텐츠 전수 점검
(PG-H4-ADDON-20261231, 2026-12-31).

- dist/ 의 모든 HTML(404.html 포함)에서 외부 http(s) URL 을 추출한다.
- 리소스(link/script/img/iframe/source/video/audio, CSS url()) 중 http:// 인 항목이 있으면
  혼합 콘텐츠 후보로 기록한다(a href 는 혼합 콘텐츠가 아니지만 http:// 링크로 따로 기록).
- 외부(타 도메인) URL 을 하나씩(호스트별 간격 유지 · 동시 요청 없음) 요청해
  상태 코드·최종 URL·오류 유형을 기록한다. 결과는 URL 마다 즉시 파일에 저장하므로
  중간에 멈춰도 --resume 으로 이어서 확인할 수 있다.

실행:
  python3 scripts/audit_external_links.py            # 남은 URL 확인 + 요약 출력
  python3 scripts/audit_external_links.py --summary  # 요약만 다시 계산
"""
from __future__ import annotations

import argparse
import html as H
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
QA_DIR = ROOT / "qa"
OUT_PATH = QA_DIR / "external_link_audit_20261231.json"
SITE_HOST = "parkgolflink.kr"

# 일반 데스크톱 브라우저와 같은 요청 헤더. (봇 전용 이름을 쓰지 않는다)
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Upgrade-Insecure-Requests": "1",
}
TIMEOUT = 15
HOST_GAP_SEC = 1.0

ATTR_RE = re.compile(r"\b(href|src|action|poster|data-src|srcset)\s*=\s*\"([^\"]*)\"")
RES_ATTR_TAGS = ("link", "script", "img", "iframe", "source", "video", "audio", "embed", "object")


def extract() -> dict:
    """dist HTML 에서 외부 URL · http:// 리소스 · 혼합 콘텐츠 후보를 모은다."""
    urls: dict[str, dict] = {}
    http_links: list[dict] = []
    mixed_candidates: list[dict] = []
    css_urls: list[dict] = []

    html_files = sorted(DIST.rglob("*.html"))
    for p in html_files:
        rel = str(p.relative_to(DIST))
        text = p.read_text(encoding="utf-8")
        for m in ATTR_RE.finditer(text):
            attr = m.group(1)
            raw = H.unescape(m.group(2)).strip()
            if not raw.startswith(("http://", "https://")):
                continue
            vals = [v.strip().split()[0] for v in raw.split(",")] if attr == "srcset" else [raw]
            for val in vals:
                if not val.startswith(("http://", "https://")):
                    continue
                host = urllib.parse.urlparse(val).hostname or ""
                if host.endswith(SITE_HOST):
                    continue  # 사이트 내부(자기 도메인) 링크는 외부 점검 대상이 아니다
                rec = urls.setdefault(val, {"url": val, "pages": [], "attrs": []})
                if rel not in rec["pages"]:
                    rec["pages"].append(rel)
                if attr not in rec["attrs"]:
                    rec["attrs"].append(attr)
                if val.startswith("http://"):
                    http_links.append({"page": rel, "attr": attr, "url": val})
        # 리소스 태그에 http:// 가 있으면 혼합 콘텐츠 후보
        for tag in RES_ATTR_TAGS:
            for m in re.finditer(rf"<{tag}\b[^>]*>", text, flags=re.I):
                s = m.group(0)
                for u in re.findall(r"https?://[^\s\"'<>]+", s):
                    if u.startswith("http://") and "w3.org" not in u and "sitemaps.org" not in u:
                        mixed_candidates.append({"page": rel, "tag": tag, "url": u})
        for m in re.finditer(r"url\(\s*['\"]?(https?://[^)'\"]+)", text):
            u = m.group(1)
            if u.startswith("http://") and "w3.org" not in u:
                mixed_candidates.append({"page": rel, "tag": "inline-css", "url": u})

    for asset in sorted((DIST / "assets").glob("*")):
        if asset.suffix.lower() in {".css", ".js"}:
            t = asset.read_text(encoding="utf-8")
            for u in re.findall(r"(?:@import\s+|url\(\s*['\"]?)(https?://[^\s'\"\);]+)", t):
                css_urls.append({"asset": asset.name, "url": u})
                if u.startswith("http://"):
                    mixed_candidates.append({"page": f"assets/{asset.name}", "tag": "css", "url": u})

    return {
        "html_files_scanned": len(html_files),
        "external_urls": [urls[k] for k in sorted(urls)],
        "http_links": http_links,
        "mixed_content_candidates": mixed_candidates,
        "asset_external_urls": css_urls,
    }


def classify(status: int | None, error: str | None, final_url: str | None) -> str:
    if error:
        if "timed out" in error.lower() or "timeout" in error.lower():
            return "timeout"
        return "connection_error"
    if status is None:
        return "error"
    if 200 <= status < 300:
        return "ok"
    if status in (301, 302, 303, 307, 308):
        return "redirect_unfollowed"
    if status in (404, 410):
        return "broken"
    if status in (401, 403, 406, 429, 451, 405, 501, 400, 412):
        return "bot_blocked_or_refused"
    if status >= 500:
        return "server_error"
    return "other"


def request_once(url: str, method: str, timeout: int, read_bytes: int = 2048) -> dict:
    """method 로 요청. 리다이렉트는 따라가며 최종 응답을 돌려준다.
    GET 은 본문 앞부분만 읽고 연결을 닫는다(Range 헤더는 일부 기관 서버에서 500 을 내므로 쓰지 않는다)."""
    req = urllib.request.Request(url, headers=HEADERS, method=method)
    ctx = ssl.create_default_context()
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            if method == "GET":
                try:
                    r.read(read_bytes)
                except Exception:  # noqa: BLE001
                    pass
            return {
                "status": r.status, "final_url": r.geturl(), "method": method,
                "content_type": r.headers.get("Content-Type", ""),
                "elapsed_ms": int((time.time() - t0) * 1000), "error": None,
            }
    except urllib.error.HTTPError as exc:
        # HTTPError 에도 최종 URL 이 있다
        return {
            "status": exc.code, "final_url": exc.geturl() if hasattr(exc, "geturl") else url, "method": method,
            "content_type": exc.headers.get("Content-Type", "") if exc.headers else "",
            "elapsed_ms": int((time.time() - t0) * 1000), "error": None,
        }
    except (socket.timeout, TimeoutError) as exc:
        return {"status": None, "final_url": None, "method": method, "content_type": "",
                "elapsed_ms": int((time.time() - t0) * 1000), "error": f"timeout: {exc}"}
    except urllib.error.URLError as exc:
        reason = exc.reason
        msg = f"URLError: {reason}"
        return {"status": None, "final_url": None, "method": method, "content_type": "",
                "elapsed_ms": int((time.time() - t0) * 1000), "error": msg}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "final_url": None, "method": method, "content_type": "",
                "elapsed_ms": int((time.time() - t0) * 1000), "error": f"{type(exc).__name__}: {exc}"}


def curl_fallback(url: str) -> dict:
    """urllib 가 TLS/핸드셰이크 단계에서 실패한 사이트를 curl 로 한 번 더 확인한다.
    인증서 체인이 불완전한 기관 사이트(curl 도 검증 실패)는 -k 로 실제 응답 상태·제목만 확인한다."""
    ua = BROWSER_UA
    out = {"curl_used": True, "curl_insecure": False, "curl_status": None, "curl_error": None, "curl_title": None}
    base = ["curl", "-sS", "-m", "25", "--connect-timeout", "10", "-L", "--max-redirs", "5", "-A", ua,
            "-o", "/tmp/_pg_ext_link_out.html", "-w", "%{http_code}"]
    p = subprocess.run(base + ["--compressed", url], capture_output=True, text=True)
    err = p.stderr.strip()
    if p.returncode == 0 and p.stdout.strip() not in ("000", ""):
        out["curl_status"] = int(p.stdout.strip())
    elif "certificate" in err.lower() or "SSL" in err:
        out["curl_insecure"] = True
        p = subprocess.run(base[:1] + ["-k"] + base[1:] + [url], capture_output=True, text=True)
        err = p.stderr.strip()
        if p.returncode == 0 and p.stdout.strip() not in ("000", ""):
            out["curl_status"] = int(p.stdout.strip())
        else:
            out["curl_error"] = err[:300]
    else:
        out["curl_error"] = err[:300]
    if out["curl_status"] is not None:
        try:
            body = Path("/tmp/_pg_ext_link_out.html").read_text(encoding="utf-8", errors="replace")
            m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
            if m:
                out["curl_title"] = re.sub(r"\s+", " ", H.unescape(m.group(1))).strip()[:160]
        except OSError:
            pass
    return out


def check_url(url: str) -> dict:
    head = request_once(url, "HEAD", TIMEOUT)
    rec = {**head, "tried": ["HEAD"]}
    head_timeout = bool(head["error"]) and ("timed out" in head["error"].lower() or "timeout" in head["error"].lower())
    need_get = (not head_timeout) and (head["error"] is not None or not (200 <= (head["status"] or 0) < 300))
    if need_get:
        time.sleep(0.4)
        get = request_once(url, "GET", TIMEOUT)
        rec = {**get, "tried": ["HEAD", "GET"], "head_status": head["status"], "head_error": head["error"]}
    # TLS 단계 실패는 curl 로 실제 응답을 한 번 더 확인한다
    if rec.get("error") and ("SSL" in rec["error"] or "CERTIFICATE" in rec["error"].upper()):
        time.sleep(0.3)
        fb = curl_fallback(url)
        rec["curl_fallback"] = fb
        if fb.get("curl_status") is not None:
            rec["status"] = fb["curl_status"]
            rec["final_url"] = url
            rec["error"] = None
            rec["tls_note"] = (
                "tls_chain_incomplete_ok_via_curl_insecure" if fb.get("curl_insecure") else "tls_urllib_failed_ok_via_curl"
            )
            rec["tried"].append("curl")
    status = rec.get("status")
    rec["class"] = classify(status, rec.get("error"), rec.get("final_url"))
    if rec.get("final_url") and rec["final_url"] != url:
        rec["redirected"] = True
    else:
        rec["redirected"] = False
    return rec


def summarize(report: dict) -> dict:
    results = report["results"]
    by_class: dict[str, list[str]] = {}
    for u, r in results.items():
        by_class.setdefault(r.get("class", "unknown"), []).append(u)
    hosts = sorted({urllib.parse.urlparse(u).hostname or "" for u in results})
    return {
        "total_external_urls": len(report["external_urls"]),
        "checked": len(results),
        "remaining": len(report["external_urls"]) - len(results),
        "by_class_counts": {k: len(v) for k, v in sorted(by_class.items())},
        "by_class_urls": {k: v for k, v in sorted(by_class.items()) if k != "ok"},
        "unique_hosts": len(hosts),
        "http_links": report["http_links"],
        "mixed_content_candidates": report["mixed_content_candidates"],
        "asset_external_urls": report["asset_external_urls"],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--max-seconds", type=int, default=0)
    ap.add_argument("--only", default="", help="이 URL 하나만 다시 확인")
    ap.add_argument("--recheck-non-ok", action="store_true", help="이전에 ok 가 아니던 URL 을 다시 확인")
    args = ap.parse_args()

    QA_DIR.mkdir(parents=True, exist_ok=True)
    extracted = extract()
    if OUT_PATH.exists():
        report = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        # HTML 목록이 바뀌었으면 추출 결과를 갱신하고, 없어진 URL 결과는 버린다
        report["external_urls"] = extracted["external_urls"]
        report["http_links"] = extracted["http_links"]
        report["mixed_content_candidates"] = extracted["mixed_content_candidates"]
        report["asset_external_urls"] = extracted["asset_external_urls"]
        report["html_files_scanned"] = extracted["html_files_scanned"]
        valid = {u["url"] for u in extracted["external_urls"]}
        report["results"] = {k: v for k, v in report.get("results", {}).items() if k in valid}
    else:
        report = {
            "audited_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "user_agent": BROWSER_UA,
            "timeout_sec": TIMEOUT,
            "html_files_scanned": extracted["html_files_scanned"],
            "external_urls": extracted["external_urls"],
            "http_links": extracted["http_links"],
            "mixed_content_candidates": extracted["mixed_content_candidates"],
            "asset_external_urls": extracted["asset_external_urls"],
            "results": {},
        }

    if args.only:
        urls = [args.only] if args.only in {u["url"] for u in extracted["external_urls"]} else []
        if not urls:
            print("not an external URL in dist:", args.only)
            return 2
    elif args.recheck_non_ok:
        urls = [u["url"] for u in extracted["external_urls"]
                if u["url"] in report["results"] and report["results"][u["url"]].get("class") != "ok"]
    else:
        urls = [u["url"] for u in extracted["external_urls"] if u["url"] not in report["results"]]

    if not args.summary:
        t_start = time.time()
        last_host_time: dict[str, float] = {}
        for u in urls:
            if args.max_seconds and time.time() - t_start > args.max_seconds:
                print(f"time budget reached; remaining {len([x for x in urls if x not in report['results']])}")
                break
            host = urllib.parse.urlparse(u).hostname or ""
            wait = HOST_GAP_SEC - (time.time() - last_host_time.get(host, 0))
            if wait > 0:
                time.sleep(wait)
            rec = check_url(u)
            last_host_time[host] = time.time()
            report["results"][u] = rec
            print(f"{rec['class']:<22} {str(rec.get('status')):<5} {u[:110]}", flush=True)
            report["summary"] = summarize(report)
            OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report["summary"] = summarize(report)
    report["audited_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    s = report["summary"]
    print(json.dumps({k: s[k] for k in ("total_external_urls", "checked", "remaining", "by_class_counts", "unique_hosts")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
