#!/usr/bin/env python3
"""nursing-cbt 검수 스크립트 (간호조무사 1·2회차 + 요양보호사 1·2회차, 240문항)
- data.js 문항 데이터 무결성(회차별 문항 수, 과목 배분, 보기 수, 정답 인덱스, 해설, 팁, ID 중복)
- 실제 화면에서 3개 회차 모두 완주 → 채점 → 영역별 막대 → 전체 해설 → 회차 점수 뱃지
- 1회차 기존 기록(localStorage 키 kna/ybs) 호환
- 콘솔 에러·페이지 에러 0건, 390×844 가로 스크롤 없음
실행: python3 validate.py   (playwright 필요)
"""
import http.server
import json
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8011
EXPECT = {"kna-r1": 80, "kna-r2": 40, "ybs-r1": 80, "ybs-r2": 40}
TOTAL_EXPECT = 240
SUBJECT_PLAN = {
    "kna-r1": {"기초간호학개요": 16, "보건간호학개요": 14, "공중보건학개론": 16, "의료관계법규": 12, "실기": 22},
    "kna-r2": {"기초간호학개요": 8, "보건간호학개요": 7, "공중보건학개론": 8, "의료관계법규": 6, "실기": 11},
    "ybs-r1": {"요양보호개론·장기요양보험": 20, "노인건강·치매": 20, "요양보호 각론·실무": 20, "응급·감염·노인권익": 20},
    "ybs-r2": {"요양보호개론·장기요양보험": 10, "노인건강·치매": 10, "요양보호 각론·실무": 10, "응급·감염·노인권익": 10},
}
DIAGRAM_MIN = {"kna-r1": 8, "kna-r2": 0, "ybs-r1": 8, "ybs-r2": 0}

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
    return httpd


def main():
    httpd = serve()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        console_errors, page_errors = [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
        page.wait_for_selector(".track-card")
        page.wait_for_timeout(300)

        # ---------- 데이터 무결성 ----------
        data = page.evaluate(
            """() => {
              const D = window.QUIZ_DATA;
              return {
                version: D.version,
                tracks: D.tracks.map(t => ({
                  id: t.id, name: t.name, subjects: t.subjects,
                  rounds: t.rounds.map(r => ({
                    id: r.id, label: r.label, storeKey: r.storeKey || r.id,
                    questions: r.questions.map(q => ({
                      id: q.id, subject: q.subject, type: q.type,
                      nChoices: q.choices.length,
                      answer: q.answer,
                      explanation: q.explanation || "",
                      tip: q.tip || "",
                      stem: q.stem || "",
                      hasDiagram: !!q.diagram,
                      diagramHasSvg: !!q.diagram && q.diagram.indexOf("<svg") > -1
                    }))
                  }))
                }))
              };
            }"""
        )
        print("\n[1] 데이터 무결성")
        check(len(data["tracks"]) == 2, f"트랙 2개 (실제 {len(data['tracks'])})")
        all_ids, grand = [], 0
        for t in data["tracks"]:
            for r in t["rounds"]:
                qs = r["questions"]
                grand += len(qs)
                check(len(qs) == EXPECT[r["id"]], f"{r['id']}: {len(qs)}문항 (기대 {EXPECT[r['id']]})")
                bad = []
                for q in qs:
                    all_ids.append(q["id"])
                    if q["nChoices"] != 5:
                        bad.append(q["id"] + ":보기수")
                    if q["subject"] not in t["subjects"]:
                        bad.append(q["id"] + ":과목")
                    if not q["explanation"].strip():
                        bad.append(q["id"] + ":해설")
                    if not q["tip"].strip():
                        bad.append(q["id"] + ":팁")
                    if q["type"] == "mcq":
                        if not isinstance(q["answer"], int) or not (0 <= q["answer"] < 5):
                            bad.append(q["id"] + ":정답")
                    elif q["type"] == "sata":
                        if not isinstance(q["answer"], list) or not q["answer"]:
                            bad.append(q["id"] + ":정답배열")
                    else:
                        bad.append(q["id"] + ":타입")
                check(not bad, f"{r['id']}: 문항 필드 이상 {bad[:6] if bad else '없음'}")
                used = {q["subject"] for q in qs}
                check(used == set(t["subjects"]), f"{r['id']}: 모든 과목에 문항 배분")
                counts = {s: sum(1 for q in qs if q["subject"] == s) for s in t["subjects"]}
                print(f"       {r['id']} 과목 분포: {counts}")
                check(counts == SUBJECT_PLAN[r["id"]], f"{r['id']}: 계획한 과목 배분과 일치")
                dia = [q["id"] for q in qs if q["hasDiagram"]]
                bad_svg = [q["id"] for q in qs if q["hasDiagram"] and not q["diagramHasSvg"]]
                check(len(dia) >= DIAGRAM_MIN[r["id"]], f"{r['id']}: 그림(도식) 문제 {len(dia)}문항 (최소 {DIAGRAM_MIN[r['id']]})")
                check(not bad_svg, f"{r['id']}: 그림 문항에 SVG 마크업 포함")
        check(grand == TOTAL_EXPECT, f"총 {grand}문항 (기대 {TOTAL_EXPECT})")
        check(len(all_ids) == len(set(all_ids)), "문항 ID 중복 없음")
        # 2회차 문항이 1회차와 겹치지 않는지(발문 동일 여부)
        for r1_id, r2_id in (("kna-r1", "kna-r2"), ("ybs-r1", "ybs-r2")):
            r1_stems = {q["stem"] for t in data["tracks"] for r in t["rounds"] if r["id"] == r1_id for q in r["questions"]}
            r2_stems = [q["stem"] for t in data["tracks"] for r in t["rounds"] if r["id"] == r2_id for q in r["questions"]]
            dup = [s for s in r2_stems if s in r1_stems]
            check(not dup, f"{r2_id} 발문이 {r1_id}와 중복 없음 {dup[:3]}")
        print(f"       버전 {data['version']}")

        # ---------- 홈 화면 ----------
        print("\n[2] 홈 화면")
        body = page.inner_text("body")
        check(page.locator(".track-card").count() == 2, "트랙 카드 2개")
        check("실전 CBT로" in body and "내 약점" in body, "히어로 문구 '실전 CBT로 내 약점이 보인다'")
        check("2회차 40제" in body and "요양보호사 1회차 80제" in body, "히어로 서브에 회차·80제 표기")
        check("회차 선택" in body, "트랙 카드에 '회차 선택' 표기")
        check("NCLEX" not in body, "국내 시험 전용: NCLEX 문구 없음")
        check("만든 사람" not in body and page.locator(".badge-card").count() == 0, "'만든 사람' 배지 없음")
        overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(overflow <= 1, f"홈 가로 스크롤 없음 (넘침 {overflow}px)")

        # ---------- 회차 선택 시트 ----------
        print("\n[3] 회차 선택 시트")
        page.evaluate("localStorage.clear()")
        page.reload(wait_until="load")
        page.wait_for_selector(".track-card")
        page.click('[data-action="open-start"][data-track="kna"]')
        page.wait_for_selector(".sheet")
        page.wait_for_timeout(250)
        check(page.locator(".round-row").count() == 2, "간호조무사 회차 행 2개")
        stats = page.locator(".sheet-stats b").all_inner_texts()
        check(stats[:2] == ["2", "120"], f"간호조무사 시트에 2회차·120문항 표시 {stats}")
        check(page.locator(".round-badge.todo").count() == 2, "첫 방문: 두 회차 모두 '미응시' 뱃지")
        sheet = page.inner_text(".sheet")
        check("1회차 · 기본 종합" in sheet and "2회차 · 실전 사례" in sheet, "1·2회차 행 표시")
        check("40문항" in sheet, "2회차 40문항 표기")
        page.click(".sheet-close")
        page.wait_for_timeout(150)
        page.click('[data-action="open-start"][data-track="ybs"]')
        page.wait_for_selector(".sheet")
        check(page.locator(".round-row").count() == 2, "요양보호사 회차 행 2개")
        check(page.locator(".sheet-stats b").all_inner_texts()[:2] == ["2", "120"], "요양보호사 시트 2회차·120문항")
        check(page.locator(".round-badge.todo").count() == 2, "요양보호사 첫 방문: 두 회차 모두 '미응시' 뱃지")
        ybs_sheet = page.inner_text(".sheet")
        check("1회차 · 기본 종합" in ybs_sheet and "2회차 · 현장 실전" in ybs_sheet, "요양보호사 1·2회차 행 표시")
        check("40문항" in ybs_sheet, "요양보호사 2회차 40문항 표기")
        page.click(".sheet-close")
        page.wait_for_timeout(100)

        # ---------- 회차 완주 ----------
        for tid in ("kna", "ybs"):
            t = next(x for x in data["tracks"] if x["id"] == tid)
            for r in t["rounds"]:
                n = EXPECT[r["id"]]
                rid = r["id"]
                print(f"\n[4] {rid} 완주")
                page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
                page.wait_for_selector(".track-card")
                page.click(f'[data-action="open-start"][data-track="{tid}"]')
                page.wait_for_selector(".sheet")
                page.wait_for_timeout(200)
                page.click(f'[data-action="begin"][data-round="{rid}"]')
                page.wait_for_selector(".exam")
                check(r["label"] in page.inner_text(".progress-label"), f"{rid}: 진행 표시에 회차 라벨")
                rendered_diagrams = 0
                for q in r["questions"]:
                    if q["hasDiagram"]:
                        svg = page.locator(".q-diagram svg")
                        if svg.count() != 1:
                            check(False, f"{rid} {q['id']}: 그림 1개 렌더 기대 (실제 {svg.count()})")
                        else:
                            box = svg.first.bounding_box()
                            ok = bool(box) and box["width"] > 0 and box["height"] > 0
                            check(ok, f"{rid} {q['id']}: 그림 렌더 {'%.0fx%.0f' % (box['width'], box['height']) if box else 'none'}")
                            if ok:
                                rendered_diagrams += 1
                        ov = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                        check(ov <= 1, f"{rid} {q['id']}: 그림 화면 가로 스크롤 없음 ({ov}px)")
                    ans = q["answer"]
                    idxs = ans if isinstance(ans, list) else [ans]
                    for k in idxs:
                        page.click(f'button.choice[data-i="{k}"]')
                    if isinstance(ans, list):
                        page.click('[data-action="submit-sata"]')
                    page.wait_for_selector(".explain", timeout=5000)
                    label = page.inner_text(".explain-head")
                    if not label.startswith("정답"):
                        check(False, f"{rid} {q['id']}: 정답 처리 실패 ({label})")
                    if q["tip"] and "암기 팁" not in page.inner_text(".explain"):
                        check(False, f"{rid} {q['id']}: 해설에 팁 누락")
                    page.click('[data-action="next"]')
                    page.wait_for_timeout(25)
                page.wait_for_selector(".result", timeout=10000)
                score = page.inner_text(".score-ring b")
                check(score == "100", f"{rid}: 만점 경로 {score}점")
                line = page.inner_text(".score-line")
                check(f"{n}문항 중 {n}문항 정답" in line, f"{rid}: 채점 문구 '{line}'")
                check(r["label"] in page.inner_text(".result-head"), f"{rid}: 결과에 회차 라벨")
                bars = page.locator(".bar-row").count()
                check(bars == len(t["subjects"]), f"{rid}: 영역별 막대 {bars}개")
                check(page.locator(".weak-note.ok").count() == 1, f"{rid}: '약점 없음' 표시")
                page.click('[data-action="review"][data-mode="all"]')
                page.wait_for_timeout(120)
                rv = page.locator("details.rv").count()
                check(rv == n, f"{rid}: 전체 해설 {rv}개")
                empties = page.evaluate(
                    "() => [...document.querySelectorAll('details.rv .rv-exp')].filter(e => !e.textContent.trim()).length"
                )
                check(empties == 0, f"{rid}: 빈 해설 0건")
                diagram_in_review = page.locator("details.rv .q-diagram svg").count()
                check(diagram_in_review == rendered_diagrams, f"{rid}: 해설에도 그림 {diagram_in_review}개")
                check(page.locator(".cta-card").count() == 1, f"{rid}: 결과 CTA 카드 1개")
                cta_key = "kmong-care" if tid == "ybs" else "kmong-kna"
                page.click(f'[data-cta="{cta_key}"]')
                page.wait_for_timeout(200)
                toast = page.inner_text("#toast")
                check("준비 중" in toast, f"{rid}: 빈 링크 CTA → 토스트 '{toast}'")
                store = page.evaluate("() => JSON.parse(localStorage.getItem('nursingCBT.v1') || '{}')")
                keys = store.get("results", {})
                check(bool(keys.get(r["storeKey"])), f"{rid}: 결과 localStorage 저장 키 '{r['storeKey']}'")
                # 회차 뱃지
                page.click('[data-action="home"]')
                page.wait_for_selector(".home")
                page.click(f'[data-action="open-start"][data-track="{tid}"]')
                page.wait_for_selector(".sheet")
                page.wait_for_timeout(200)
                row_text = page.locator(f'[data-action="begin"][data-round="{rid}"]').inner_text()
                check("100점 완료" in row_text, f"{rid}: 회차 뱃지 '{row_text.splitlines()[-1]}'")
                page.click(".sheet-close")
                page.wait_for_timeout(80)

        # ---------- 기존 1회차 기록 호환 ----------
        print("\n[5] 기존 1회차 기록 호환")
        store = page.evaluate("() => JSON.parse(localStorage.getItem('nursingCBT.v1') || '{}')")
        check("kna" in store.get("results", {}) and "ybs" in store.get("results", {}),
              "1회차 기록은 기존 키(kna/ybs)로 저장")
        page.evaluate(
            """() => localStorage.setItem('nursingCBT.v1', JSON.stringify({
                 results: { kna: { score: 72, best: 82, tries: 3 }, ybs: { score: 64, best: 64, tries: 1 } }
               }))"""
        )
        page.reload(wait_until="load")
        page.wait_for_selector(".track-card")
        home_text = page.inner_text(".track-list")
        check("2회차 중 1회 완료 · 최고 82점" in home_text, "홈: 기존 기록을 읽어 '2회차 중 1회 완료 · 최고 82점'")
        page.click('[data-action="open-start"][data-track="kna"]')
        page.wait_for_selector(".sheet")
        sheet = page.inner_text(".sheet")
        check("82점 완료" in sheet, "시트: 1회차 기존 최고점 82점 뱃지")
        check("미응시" in sheet, "시트: 2회차는 미응시")
        page.click(".sheet-close")
        page.wait_for_timeout(80)

        # ---------- 해설 끄기 경로 ----------
        print("\n[6] 즉시 해설 끄기")
        page.click('[data-action="open-start"][data-track="kna"]')
        page.wait_for_selector(".sheet")
        page.click(".switch-row")
        page.click('[data-action="begin"][data-round="kna-r2"]')
        page.wait_for_selector(".exam")
        page.click('button.choice[data-i="0"]')
        page.wait_for_timeout(500)
        check("2 / 40" in page.inner_text(".progress-label"), "해설 끄면 자동으로 다음 문항(2 / 40)")
        page.click('[data-action="ask-exit"]')
        page.wait_for_selector(".dialog")
        page.click('[data-action="cancel-exit"]')
        page.click('[data-action="ask-exit"]')
        page.click('[data-action="confirm-exit"]')
        page.wait_for_selector(".home")
        page.click('[data-action="open-start"][data-track="kna"]')
        page.wait_for_selector(".sheet")
        page.click(".switch-row")
        page.click(".sheet-close")

        # ---------- 오답 채점 경로 ----------
        print("\n[7] 오답 채점 경로 (2회차 1번 오답)")
        page.click('[data-action="open-start"][data-track="kna"]')
        page.wait_for_selector(".sheet")
        page.click('[data-action="begin"][data-round="kna-r2"]')
        page.wait_for_selector(".exam")
        page.click('button.choice[data-i="0"]')  # kna2-01 정답은 3번(인덱스 2)
        page.wait_for_selector(".explain.no")
        check("아쉬워요" in page.inner_text(".explain-head"), "오답이면 오답 해설 표시")
        page.click('[data-action="ask-exit"]')
        page.wait_for_selector(".dialog")
        check("채점되지 않아요" in page.inner_text(".dialog p"), "나가기 다이얼로그 문구")
        page.click('[data-action="confirm-exit"]')
        page.wait_for_selector(".home")

        # ---------- 콘솔 ----------
        print("\n[8] 오류 점검")
        check(not console_errors, f"콘솔 에러 {len(console_errors)}건 {console_errors[:3]}")
        check(not page_errors, f"페이지 에러 {len(page_errors)}건 {page_errors[:3]}")
        browser.close()
    httpd.shutdown()

    print("\n" + ("검수 통과: 문제 없음" if not errors else f"검수 실패 {len(errors)}건"))
    for e in errors:
        print(" -", e)
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
