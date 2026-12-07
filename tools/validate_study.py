#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정적 학습/문서 페이지 검수 (playwright)
- 각 페이지 데스크톱·모바일 뷰포트에서 가로 스크롤(레이아웃 깨짐) 없는지
- h1·본문 텍스트 분량, 내부 링크 HTTP 200, 목차 앵커 존재
- 콘솔 에러 0건
- 홈(index.html)이 자바스크립트로 정상 렌더되고 하단 학습자료 링크가 동작하는지
실행: python3 tools/validate_study.py   (playwright 필요)
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8023
BASE = f"http://127.0.0.1:{PORT}/"

errors = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        errors.append(msg)


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=ROOT, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def pages():
    out = ["index.html", "about.html", "privacy.html", "study/index.html"]
    for f in sorted(os.listdir(os.path.join(ROOT, "study"))):
        if f.endswith(".html") and f != "index.html":
            out.append("study/" + f)
    return out


def main():
    serve()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context()
        page = ctx.new_page()
        console_errors = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))

        print("[1] 페이지별 레이아웃·링크")
        seen = set()
        for path in pages():
            url = BASE + path
            page.goto(url, wait_until="load")
            title = page.title()
            h1 = page.locator("h1").first.inner_text() if page.locator("h1").count() else ""
            h1 = h1.replace("\n", " ")
            # 본문 텍스트(스크립트 제외)
            text = page.evaluate("document.body.innerText")
            links = page.eval_on_selector_all(
                "a[href]", "els => [...new Set(els.map(e => e.getAttribute('href')))]"
            )
            bad = []
            for h in links:
                if h.startswith(("http", "mailto:", "#")) or not h:
                    continue
                r = ctx.request.get(BASE + os.path.normpath(os.path.join(os.path.dirname(path), h.split("#")[0])))
                if r.status != 200:
                    bad.append((h, r.status))
                seen.add(h.split("#")[0])
            check(len(h1) > 5, f"{path}: h1 '{h1[:42]}'")
            check(len(text) > 400, f"{path}: 본문 텍스트 {len(text):,}자")
            check(not bad, f"{path}: 내부 링크 {len(links)}개 중 깨짐 {len(bad)}건 {bad[:3]}")

            # 앵커(#s-1 등) 실제 존재 확인
            anchors = page.eval_on_selector_all("a[href^='#']", "els => els.map(e => e.getAttribute('href'))")
            ids = set(page.eval_on_selector_all("[id]", "els => els.map(e => e.id)"))
            miss = [a for a in anchors if a[1:] not in ids]
            check(not miss, f"{path}: 목차 앵커 {len(anchors)}개 중 없는 id {len(miss)}건 {miss[:3]}")

            # 모바일 가로 스크롤
            page.set_viewport_size({"width": 390, "height": 844})
            page.reload(wait_until="load")
            over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(over <= 1, f"{path}: 모바일(390px) 가로 넘침 {over}px")
            page.set_viewport_size({"width": 1280, "height": 900})
            page.reload(wait_until="load")
            over2 = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(over2 <= 1, f"{path}: 데스크톱(1280px) 가로 넘침 {over2}px")

        print("[2] 홈(인터랙티브 CBT) 렌더와 학습자료 연결")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(BASE + "index.html", wait_until="load")
        page.wait_for_timeout(300)
        home_text = page.evaluate("document.querySelector('#app').innerText")
        check("실전 CBT" in home_text or "모의고사" in home_text, "홈: 앱 화면 렌더")
        check("seo-intro" not in page.evaluate("document.querySelector('#app').innerHTML"),
              "홈: 정적 안내 블록이 앱 화면으로 교체됨")
        foot = page.locator(".study-link a").first
        check(page.locator(".study-link a").count() >= 1, "홈: 하단 학습자료 링크 존재")
        target = foot.get_attribute("href")
        foot.click()
        page.wait_for_load_state("load")
        check(page.url.endswith(target), f"홈: 하단 링크 클릭 → {target} 이동 ({page.url})")
        check(len(page.evaluate("document.body.innerText")) > 1000, "홈: 이동한 학습자료 페이지 본문 로드")

        print("[3] 콘솔·페이지 오류")
        check(not console_errors, f"콘솔 에러 {len(console_errors)}건 {console_errors[:3]}")
        browser.close()

    print()
    print("검수 통과: 문제 없음" if not errors else f"검수 실패 {len(errors)}건")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
