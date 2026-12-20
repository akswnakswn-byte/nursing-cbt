#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
간호공부 정적 학습 페이지 생성기
- data.js(window.QUIZ_DATA)를 읽어 문제·정답·해설이 HTML 텍스트로 들어간
  study/*.html 페이지를 만듭니다.
- 문항을 고친 뒤 이 파일을 실행하면 정적 페이지가 다시 생성됩니다.
  실행:  python3 tools/build_study.py            (저장소 루트에서)
- 생성 결과는 커밋 대상입니다. (검색엔진이 읽는 정적 HTML)
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


# ---------------------------------------------------------------- data.js 파서
def load_data(path=None):
    src = open(path or os.path.join(REPO, "data.js"), encoding="utf-8").read()
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    i = src.index("window.QUIZ_DATA")
    src = src[i:]
    src = src[src.index("=") + 1:].strip()
    if src.endswith(";"):
        src = src[:-1]
    out, pos = [], 0
    while True:                      # 템플릿 리터럴(도식 SVG) → JSON 문자열
        a = src.find("`", pos)
        if a < 0:
            out.append(src[pos:])
            break
        b = src.find("`", a + 1)
        out.append(src[pos:a])
        out.append(json.dumps(src[a + 1:b], ensure_ascii=False))
        pos = b + 1
    src = "".join(out)
    src = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*:)", r'\1"\2"\3', src)
    src = re.sub(r",(\s*[}\]])", r"\1", src)
    return json.loads(src)


def esc(t):
    return html.escape(t, quote=True)


CIRCLED = ["①", "②", "③", "④", "⑤", "⑥"]


def answer_label(q):
    a = q["answer"]
    idxs = a if isinstance(a, list) else [a]
    return ", ".join(CIRCLED[i] for i in idxs)


# ---------------------------------------------------------------- HTML 조각
def render_question(q, no):
    ch = []
    a = q["answer"]
    answers = set(a if isinstance(a, list) else [a])
    for i, c in enumerate(q["choices"]):
        cls = ' class="is-answer"' if i in answers else ""
        ch.append(f'        <li{cls}>{esc(c)}</li>')
    diagram = ""
    if q.get("diagram"):
        cap = q.get("diagramCaption") or "그림"
        diagram = (
            '      <figure class="q-diagram">\n'
            f'        {q["diagram"]}\n'
            f"        <figcaption>{esc(cap)}</figcaption>\n"
            "      </figure>\n"
        )
    typ = "복수 정답(SATA)" if isinstance(q["answer"], list) else "5지선다"
    header = f'<span class="tag type">{typ}</span>'
    if q.get("topic"):
        header += f'<span class="tag">{esc(q["topic"])}</span>'
    return (
        f'      <article class="q" id="{esc(q["id"])}">\n'
        '        <div class="q-head">\n'
        f'          <span class="q-no">{no}</span>\n'
        f"          {header}\n"
        "        </div>\n"
        f'        <p class="q-stem">{esc(q["stem"])}</p>\n'
        f"{diagram}"
        '        <ol class="choices">\n' + "\n".join(ch) + "\n        </ol>\n"
        '        <div class="explain">\n'
        f'          <span class="answer-line">정답 {answer_label(q)}</span>\n'
        f'          {esc(q["explanation"])}\n'
        + (f'\n          <span class="tip"><b>암기 팁</b> {esc(q["tip"])}</span>\n' if q.get("tip") else "")
        + "        </div>\n"
        "      </article>\n"
    )


def render_toc(subjects):
    items = "".join(f'<li><a href="#s-{i+1}">{esc(s)}</a></li>' for i, s in enumerate(subjects))
    return f'      <ul class="toc">\n        {items}\n      </ul>\n'


def render_body(questions):
    """과목 순서대로 문항을 묶어 본문 HTML을 만든다."""
    order, groups = [], {}
    for q in questions:
        s = q["subject"]
        if s not in groups:
            groups[s] = []
            order.append(s)
        groups[s].append(q)
    out, no = [], 0
    for i, s in enumerate(order):
        qs = groups[s]
        topics = []
        for q in qs:
            t = q.get("topic")
            if t and t not in topics:
                topics.append(t)
        out.append(f'    <section id="s-{i+1}">\n')
        out.append(f"      <h2>{esc(s)} — {len(qs)}문항</h2>\n")
        out.append(
            f'      <p class="lead" style="font-size:15px;color:#3d5468">이 영역은 <b>{esc(s)}</b> '
            f"{len(qs)}문항입니다. 다루는 주제는 {esc(' · '.join(topics))}입니다. "
            "문항마다 정답과 해설, 암기 팁을 함께 정리했습니다.</p>\n"
        )
        for q in qs:
            no += 1
            out.append(render_question(q, no))
        out.append("    </section>\n")
    return "".join(out), order, groups


def render_subject_table(order, groups):
    rows = []
    for s in order:
        topics = []
        for q in groups[s]:
            t = q.get("topic")
            if t and t not in topics:
                topics.append(t)
        rows.append(
            f"<tr><th>{esc(s)}</th><td>{len(groups[s])}문항</td><td>{esc(' · '.join(topics))}</td></tr>"
        )
    return (
        '      <div class="table-wrap">\n        <table>\n'
        "          <caption style=\"caption-side:top;text-align:left;font-size:13.5px;color:#6c8296;padding-bottom:6px\">"
        "과목별 문항 수와 다루는 주제</caption>\n"
        "          <thead><tr><th>과목·영역</th><th>문항</th><th>주제</th></tr></thead>\n"
        "          <tbody>\n            " + "\n            ".join(rows) + "\n          </tbody>\n"
        "        </table>\n      </div>\n"
    )


def render_tips(questions):
    items = [q for q in questions if q.get("tip")]
    if not items:
        return ""
    lis = "".join(f"<li><b>{esc(q['topic'] or q['subject'])}</b> — {esc(q['tip'])}</li>" for q in items)
    return (
        "    <section>\n"
        "      <h2>문항별 암기 팁 모아보기</h2>\n"
        '      <div class="card">\n'
        f"        <ul>\n          {lis}\n        </ul>\n"
        "      </div>\n"
        "    </section>\n"
    )


# ---------------------------------------------------------------- 페이지 틀
def head(title, desc, canonical, css, extra_ld="", og_type="article"):
    ld = extra_ld
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3265091942019806" crossorigin="anonymous"></script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta name="author" content="간호공부">
<meta name="theme-color" content="#0e2740">
<link rel="canonical" href="{esc(canonical)}">
<link rel="stylesheet" href="{css}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="간호공부">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
{ld}</head>
<body>
<a class="skip" href="#main">본문으로 바로가기</a>
"""


def header_nav(cfg, prefix, current):
    def a(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{href}"{cur}>{label}</a>'

    return f"""<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{prefix}index.html">
      <span class="mark" aria-hidden="true">{cfg['mark']}</span>
      <span>{cfg['site_name']}<small>{cfg['subtitle']}</small></span>
    </a>
    <nav class="site-nav" aria-label="주요 메뉴">
      {a(prefix + 'study/index.html', '문제·해설', 'study')}
      {a(prefix + 'about.html', '사이트 소개', 'about')}
      {a(prefix + 'privacy.html', '개인정보처리방침', 'privacy')}
      {a('https://akswnakswn-byte.github.io/', '학습 허브', 'hub')}
    </nav>
  </div>
</header>
"""


def breadcrumb_ld(cfg, items):
    """items: [(name, url), ...] 마지막은 현재 페이지"""
    lst = []
    for i, (name, url) in enumerate(items):
        lst.append({
            "@type": "ListItem",
            "position": i + 1,
            "name": name,
            **({"item": url} if url else {}),
        })
    return json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList",
                       "itemListElement": lst}, ensure_ascii=False, indent=2)


def footer(cfg, prefix):
    return f"""<footer class="site-footer">
  <div class="wrap">
    <ul class="foot-links">
      <li><a href="{prefix}index.html">실전 CBT 홈</a></li>
      <li><a href="{prefix}study/index.html">문제·해설 전체</a></li>
      <li><a href="{prefix}about.html">사이트 소개</a></li>
      <li><a href="{prefix}privacy.html">개인정보처리방침</a></li>
      <li><a href="{cfg['sibling_url']}">{cfg['sibling_name']}</a></li>
      <li><a href="https://akswnakswn-byte.github.io/">간호공부 학습 허브</a></li>
      <li><a href="https://cafe.naver.com/ganjonara">네이버 카페 간호나라</a></li>
    </ul>
    <p><b>학습용 안내</b> 국시원·NCLEX 기출 원문을 복제하지 않고 임상 경험을 바탕으로 새로 쓴 문제입니다.
      실제 시험의 문항 수·배점과 다를 수 있습니다.</p>
    <p class="copy">© 2026 간호공부 · 무료 배포용</p>
  </div>
</footer>
</body>
</html>
"""

# ---------------------------------------------------------------- 사이트 설정
SITES = {
    "nursing": {
        "repodir": "nursing-cbt",
        "site_name": "간호·요양 CBT",
        "subtitle": "간호조무사 · 요양보호사 모의고사",
        "mark": "CBT",
        "root": "https://akswnakswn-byte.github.io/nursing-cbt/",
        "sibling_url": "https://akswnakswn-byte.github.io/rn-cbt/",
        "sibling_name": "간호사 국시 · NCLEX 문제",
    },
    "rn": {
        "repodir": "rn-cbt",
        "site_name": "RN CBT",
        "subtitle": "간호사 국가고시 · NCLEX-RN",
        "mark": "RN",
        "root": "https://akswnakswn-byte.github.io/rn-cbt/",
        "sibling_url": "https://akswnakswn-byte.github.io/nursing-cbt/",
        "sibling_name": "간호조무사 · 요양보호사 문제",
    },
}

# 페이지별 고유 본문(검색엔진이 읽는 실제 텍스트). track/round 는 data.js 연결 키.
PAGES = {
    "nursing": [
        {
            "file": "study/kna.html",
            "track": "kna",
            "round": "kna-r1",
            "hash": "kna",
            "nav": "study",
            "title": "2027 간호조무사 CBT 1회차 80문항 문제·정답·해설 전체 정리 | 간호공부",
            "desc": "2027년 간호조무사 시험 대비 1회차 5과목 80문항을 문제·보기·정답·해설 그대로 한 페이지에 정리했습니다. 기초간호학개요·보건간호학개요·공중보건학개론·의료관계법규·실기, 그림 도식 문제 8문항 포함.",
            "h1": "2027 간호조무사 CBT 1회차 80문항<br>문제·정답·해설 한 페이지 정리",
            "lead": "기초간호학개요 16 · 보건간호학개요 14 · 공중보건학개론 16 · 의료관계법규 12 · 실기 22 = 80문항. 문제와 보기, 정답, 해설, 암기 팁을 과목 순서대로 그대로 옮겼습니다.",
            "prose": [
                "시험장에서는 한 문항에 오래 머물 수 없습니다. 5지선다 보기를 읽고 답을 고르는 데 30~40초, 검토까지 넣으면 80문항이 순식간에 지나갑니다. 그래서 실제 공부는 <b>시험이 끝난 뒤</b>에 갈립니다. 틀린 문항을 다시 펼쳐 해설을 읽고, 왜 그 보기가 오답이었는지 한 줄로 정리해 두는 시간이 점수를 바꿉니다. 이 페이지는 그 두 번째 단계를 위해 만들었습니다.",
                "인터랙티브 모의고사(<a href=\"../index.html#kna\">실전처럼 풀기</a>)로 먼저 80문항을 풀어 보세요. 채점이 끝나면 영역별 정답률이 나오는데, 여기서 낮게 나온 과목부터 이 페이지의 해당 영역으로 내려가 문항 번호를 찾으면 됩니다. 문항 ID(<code>kna-01</code> 형식)를 함께 적어 두었으니 종이에 적은 오답 번호와 바로 대조할 수 있습니다.",
                "문항은 국시원 기출 원문을 복제하지 않고, 대학병원 마취회복실에서 근무한 임상 경험을 바탕으로 새로 쓴 것입니다. 간호사(RN) 전용 내용은 넣지 않고 간호조무사 출제 범위 안에서만 구성했습니다. 그림(도식) 문제 8문항은 화면 폭에 맞춰 줄어들도록 SVG로 그려 넣어, 휴대폰에서도 보기가 잘리지 않습니다.",
            ],
            "howto": [
                "인터랙티브 CBT에서 80문항을 끝까지 푼다(중간에 나가도 문항별 해설은 볼 수 있습니다).",
                "결과 화면의 영역별 정답률에서 가장 낮은 과목을 확인한다.",
                "이 페이지에서 그 과목으로 내려가 틀린 문항 번호의 해설과 암기 팁을 소리 내어 읽는다.",
                "암기 팁만 따로 모아 시험 전날 다시 훑는다(아래 ‘문항별 암기 팁’).",
            ],
        },
        {
            "file": "study/kna-2.html",
            "track": "kna",
            "round": "kna-r2",
            "hash": "kna-r2",
            "nav": "study",
            "title": "2027 간호조무사 CBT 2회차 40문항 문제·정답·해설 | 간호공부",
            "desc": "2027년 간호조무사 시험 대비 2회차 40문항 문제·정답·해설. 기초간호 8·보건간호 7·공중보건 8·의료법규 6·실기 11로, 1회차와 겹치지 않는 상황형 문항과 최신 법령(결핵예방법·개인정보보호법·정신건강복지법)을 담았습니다.",
            "h1": "2027 간호조무사 CBT 2회차 40문항<br>문제·정답·해설 한 페이지 정리",
            "lead": "기초간호 8 · 보건간호 7 · 공중보건 8 · 의료법규 6 · 실기 11 = 40문항. 1회차와 겹치지 않는 새 문항으로, 상황 판단과 법령 확인에 초점을 맞췄습니다.",
            "prose": [
                "2회차는 <b>실전 사례</b> 세트입니다. 1회차가 5과목 80문항으로 범위를 고르게 훑는 기본 세트라면, 2회차는 임상과 현장에서 실제로 마주치는 장면을 짧게 묻습니다. 통증을 호소하는 대상자에게 무엇을 먼저 할지, 실금 대상자의 피부를 어떻게 지킬지, 경련하는 대상자의 기도를 어떻게 확보할지처럼 <b>순서가 있는 상황</b>이 중심입니다.",
                "법령 문항은 현행 의료법·간호조무사법·결핵예방법·개인정보보호법·정신건강복지법·응급의료법의 조문을 확인해 새로 썼습니다. 환자 소개비, 자격증 대여, 결핵환자 신고와 격리, 자의입원처럼 시험에서 자주 갈리는 지점을 골랐습니다. 법령은 개정될 수 있으니 학습할 때 최신 조문도 함께 확인하세요.",
                "공중보건은 민감도·신생아 사망률 같은 역학·통계 용어, 감염병 3요소, 새집증후군과 보툴리우스 식중독, 1차 예방, 인구 피라미드까지 숫자와 개념을 함께 묻습니다. 40문항이지만 다루는 주제는 넓게 잡아, 1회차를 푼 사람이 약점을 한 번 더 점검할 수 있게 했습니다.",
            ],
            "howto": [
                "인터랙티브 CBT에서 2회차 40문항을 약 40분에 맞춰 푼다.",
                "채점 후 영역별 정답률에서 60% 미만인 영역을 먼저 본다.",
                "이 페이지에서 틀린 문항의 해설과 암기 팁을 읽고, 1회차의 같은 영역 문항과 비교한다.",
                "법령 문항은 조문의 주체(누가)와 행위(무엇을)를 나눠 정리한다.",
            ],
        },
        {
            "file": "study/care.html",
            "track": "ybs",
            "round": "ybs-r1",
            "hash": "ybs",
            "nav": "study",
            "title": "2027 요양보호사 CBT 80문항 문제·정답·해설 전체 정리 | 간호공부",
            "desc": "2027년 요양보호사 시험 대비 4영역 80문항을 문제·정답·해설로 정리했습니다. 요양보호개론·장기요양보험 20, 노인건강·치매 20, 요양보호 각론·실무 20, 응급·감염·노인권익 20문항과 도식 문제 8문항.",
            "h1": "2027 요양보호사 CBT 80문항<br>문제·정답·해설 한 페이지 정리",
            "lead": "요양보호개론·장기요양보험 20 · 노인건강·치매 20 · 요양보호 각론·실무 20 · 응급·감염·노인권익 20 = 80문항. 현장 상황형 문항의 해설을 특히 자세히 적었습니다.",
            "prose": [
                "요양보호사 시험은 현장에서 마주치는 상황을 그대로 묻습니다. “식사 중 사레가 들렸을 때”, “욕창이 의심되는 부위”, “치매 대상자가 같은 말을 반복할 때”처럼 정답이 하나로 정해지는 장면이 많습니다. 그래서 문제은행을 많이 푸는 것보다 <b>상황을 머릿속에 그려 두는 것</b>이 오래 갑니다. 이 페이지의 해설은 각 문항이 어떤 상황을 가정했는지 먼저 설명하고, 그다음 왜 그 보기가 맞는지 적었습니다.",
                "영역별 배분을 고르게 했기 때문에 한 번 끝까지 읽으면 4영역을 모두 훑게 됩니다. 걷기·이동·체위변경처럼 <b>손이 기억해야 하는 항목</b>은 도식 문제로 넣었습니다. 그림은 A~D 기호와 화살표로만 표시해, 정답이 그림에 글자로 드러나지 않습니다.",
                "점수 기록은 방문자의 브라우저(localStorage)에만 남고 서버로 보내지 않습니다. 회원가입도, 개인정보 입력도 없습니다. 시험 준비 중에 이름·연락처를 요구하는 사이트가 있다면 그건 이 사이트가 아닙니다.",
            ],
            "howto": [
                "인터랙티브 CBT에서 요양보호사 1회차 80문항을 푼다.",
                "결과 화면에서 4영역 정답률을 확인하고 낮은 영역부터 본다.",
                "이 페이지에서 해당 영역의 해설을 읽고, 도식 문제는 그림을 직접 그려 본다.",
                "암기 팁 목록으로 마무리 정리한다.",
            ],
        },
        {
            "file": "study/care-2.html",
            "track": "ybs",
            "round": "ybs-r2",
            "hash": "ybs-r2",
            "nav": "study",
            "title": "2027 요양보호사 CBT 2회차 40문항 문제·정답·해설 | 간호공부",
            "desc": "2027년 요양보호사 시험 대비 2회차 40문항 문제·정답·해설. 요양보호개론·장기요양보험 10, 노인건강·치매 10, 요양보호 각론·실무 10, 응급·감염·노인권익 10으로, 1회차와 겹치지 않는 현장 상황형 문항과 최신 장기요양 제도를 담았습니다.",
            "h1": "2027 요양보호사 CBT 2회차 40문항<br>문제·정답·해설 한 페이지 정리",
            "lead": "요양보호개론·장기요양보험 10 · 노인건강·치매 10 · 요양보호 각론·실무 10 · 응급·감염·노인권익 10 = 40문항. 1회차와 겹치지 않는 현장 상황형 새 문항으로 구성했습니다.",
            "prose": [
                "2회차는 <b>현장 실전</b> 세트입니다. 1회차가 4영역 80문항으로 범위를 고르게 훑는 기본 세트라면, 2회차는 방문 돌봄과 요양시설에서 실제로 마주치는 장면을 짧게 묻습니다. 거동이 불편한 어르신의 장기요양인정 신청부터 기관 선택, 비급여 비용, 보수교육처럼 제도 문항은 현행 「노인장기요양보험법」과 시행령·시행규칙을 확인해 새로 썼습니다.",
                "노인건강·치매 영역에서는 혈관성 치매, 일몰증후군, 치매안심센터 조기검진, 노인 요로감염의 비전형 증상, 낙상 예방 환경, 골관절염·건조한 피부·수면 변화·약물 대사를 다룹니다. 요양보호 각론·실무는 편마비 식사, 침상 시트와 목욕, 화장실 이동, 의식 저하 대상자의 구강간호, 여가 활동과 현실 지남력, 휠체어·보행·옷 입히기처럼 <b>순서와 안전</b>이 정답을 가르는 문항으로 구성했습니다.",
                "응급·감염·노인권익 영역은 119 신고, 가슴압박 속도, AED, 코피, 염좌, 저체온증, 구토 응급처치와 표준주의, 환기·소독, 노인학대 의심 신호를 담았습니다. 40문항 전체에 정답·해설·암기 팁을 달았고, 정답 위치는 다섯 보기에 고르게 배분했습니다. 1회차 80문항과 합치면 요양보호사 세트는 총 120문항입니다.",
            ],
            "howto": [
                "인터랙티브 CBT에서 요양보호사 2회차 40문항을 약 35분에 맞춰 푼다.",
                "채점 후 영역별 정답률에서 60% 미만인 영역을 먼저 본다.",
                "이 페이지에서 틀린 문항의 해설과 암기 팁을 읽고, 1회차의 같은 영역 문항과 비교한다.",
                "제도 문항은 대상(누가)·조건(어떤 경우)·절차(무엇을)를 나눠 정리한다.",
            ],
        },
    ],
    "rn": [
        {
            "file": "study/rn-1.html",
            "track": "rn",
            "round": "rn-r1",
            "hash": "rn",
            "nav": "study",
            "title": "2027 간호사 국가고시 모의고사 1회차 30문항 문제·해설 | RN CBT",
            "desc": "2027 간호사 국가고시 대비 1회차 30문항(8과목) 문제·정답·해설입니다. 성인·모성·아동·지역사회·정신·간호관리·기본간호·보건의약관계법규를 고르게 담은 기본 세트.",
            "h1": "2027 간호사 국가고시 1회차 30문항<br>문제·정답·해설",
            "lead": "8과목을 고르게 담은 기본 세트입니다. 30문항 전체의 문제·보기·정답·해설과 암기 팁을 그대로 실었습니다.",
            "prose": [
                "1회차는 <b>기본 종합</b>입니다. 성인·모성·아동·지역사회·정신·간호관리·기본간호·보건의약관계법규 여덟 과목에서 30문항을 고르게 뽑았기 때문에, 처음 국시를 준비할 때 현재 위치를 재기 좋습니다. 점수가 낮게 나왔다고 해서 과목 하나를 버리고 다른 과목에 몰빵하는 전략은 이 시험에서는 잘 통하지 않습니다. 과목별 문항 수가 정해져 있어 <b>약한 과목 하나가 전체를 끌어내리기</b> 때문입니다.",
                "이 회차는 2026년 12월 첫 배포판의 30문항을 그대로 이어받았습니다. 그래서 이전에 풀어 본 기록(localStorage)이 있다면 같은 문항 번호로 비교할 수 있습니다. 해설에는 정답의 근거와 함께 “이 보기는 왜 틀렸는지”를 한 줄씩 넣었습니다. 오답 보기를 지우는 연습이 실제 시험에서 시간을 법니다.",
                "국시원 출제 범위를 벗어나는 내용은 넣지 않았고, 기출 원문은 복제하지 않았습니다. 임상에서 실제로 판단하는 순서—기도·호흡·순환, 그다음 통증과 안위—를 기준으로 우선순위 문항을 구성했습니다.",
            ],
            "howto": [
                "인터랙티브 CBT에서 1회차 30문항을 실제 시간(약 35분)에 맞춰 푼다.",
                "채점 후 이 페이지에서 틀린 번호의 해설을 읽고, 오답 보기가 왜 틀렸는지 한 줄로 적는다.",
                "같은 과목의 다른 회차 문항까지 이어서 본다.",
            ],
        },
        {
            "file": "study/rn-2.html",
            "track": "rn",
            "round": "rn-r2",
            "hash": "rn",
            "nav": "study",
            "title": "2027 간호사 국가고시 모의고사 2회차 30문항 문제·해설 | RN CBT",
            "desc": "2027 간호사 국가고시 2회차 30문항 문제·정답·해설. 심전도·동맥혈가스·체위 도식을 포함해 급성기 질환, 산욕·아동 감염, 정신 응급을 집중 점검합니다.",
            "h1": "2027 간호사 국가고시 2회차 30문항<br>문제·정답·해설",
            "lead": "2회차 · 질환 집중 세트입니다. 심전도·동맥혈가스·체위 도식 문항이 들어 있고, 급성기 질환과 산욕·아동 감염, 정신 응급을 집중 점검합니다.",
            "prose": [
                "2회차는 <b>질환 집중</b>입니다. 1회차가 과목을 고르게 훑는 기본 세트라면, 2회차는 급성기 질환의 우선순위와 감염·응급 상황을 몰아서 묻습니다. 심전도, 동맥혈가스(ABGA), 체위 도식이 들어 있어 그림을 읽고 판단하는 연습이 됩니다. 도식은 A~E 기호만 표시했기 때문에, 그림을 보고 정답을 찍는 것이 아니라 해석해서 골라야 합니다.",
                "급성기 문항에서 자주 갈리는 지점은 “지금 당장 할 일”과 “조금 뒤에 해도 되는 일”입니다. 해설마다 그 경계를 한 줄로 표시했습니다. 예를 들어 흉통과 호흡곤란이 같이 있는 대상자에서 12유도 심전도를 먼저 할지, 산소를 먼저 줄지는 상황에 따라 달라지지만, 판단의 기준(ABCDE)은 늘 같습니다.",
                "산욕기 출혈·감염, 아동의 탈수와 감염, 정신 응급의 자·타해 위험처럼 시험에 반복해서 나오는 주제를 모았습니다. 각 문항 아래 암기 팁은 시험 전날 소리 내어 읽을 수 있게 짧게 줄였습니다.",
            ],
            "howto": [
                "도식 문항은 그림을 먼저 보고 무엇을 묻는지 확인한 뒤 보기를 읽는다.",
                "급성기 문항은 ‘가장 먼저’라는 말에 표시하며 읽는다.",
                "틀린 문항은 1회차의 같은 과목 문항과 함께 복습한다.",
            ],
        },
        {
            "file": "study/rn-3.html",
            "track": "rn",
            "round": "rn-r3",
            "hash": "rn",
            "nav": "study",
            "title": "2027 간호사 국가고시 모의고사 3회차 30문항 문제·해설 | RN CBT",
            "desc": "2027 간호사 국가고시 3회차 30문항 문제·정답·해설. 디곡신 독성, 태아안녕검사, 인슐린 주사, 산소 기구처럼 수치와 기구가 나오는 문항을 모았습니다.",
            "h1": "2027 간호사 국가고시 3회차 30문항<br>문제·정답·해설",
            "lead": "3회차 · 약물·검사 세트입니다. 수치(혈중농도·전해질·활력징후)와 기구(주사기·산소 기구·태아 모니터)가 나오는 문항을 모았습니다.",
            "prose": [
                "3회차는 <b>약물·검사</b>입니다. 디곡신 독성, 리튬·페니토인 혈중농도, 인슐린 주사 부위와 각도, 태아안녕검사(NST·BPP), 산소 투여 기구처럼 숫자와 기구가 등장하는 문항은 외운 지식이 없으면 보기 두 개 사이에서 막힙니다. 이 페이지에서는 수치의 <b>정상 범위와 위험 신호</b>를 해설 안에 함께 적었습니다.",
                "약물 문항의 핵심은 부작용을 ‘먼저 알아채는’ 것입니다. 디곡신은 맥박 60회/분 미만·오심·시야 이상(황시), 리튬은 진전·다음·갈증, 아미노글리코사이드는 이명과 신독성처럼 초기 신호가 정해져 있습니다. 해설은 그 신호를 먼저 확인하는 순서로 썼습니다.",
                "검사 문항은 “결과가 나쁘면 무엇을 먼저 하는가”로 이어집니다. 수치를 외우는 것보다 <b>수치가 의미하는 임상 변화</b>를 붙여 기억하는 편이 오래 갑니다. 암기 팁에 그 연결을 한 줄씩 넣었습니다.",
            ],
            "howto": [
                "수치가 나오는 문항은 정상 범위를 먼저 떠올리고 보기를 읽는다.",
                "약물 문항은 ‘부작용 → 확인 순서 → 보고 기준’ 순으로 정리한다.",
                "틀린 수치는 암기 팁만 따로 모아 반복한다.",
            ],
        },
        {
            "file": "study/rn-4.html",
            "track": "rn",
            "round": "rn-r4",
            "hash": "rn",
            "nav": "study",
            "title": "2027 간호사 국가고시 모의고사 4회차 30문항 문제·해설 | RN CBT",
            "desc": "2027 간호사 국가고시 4회차 30문항 문제·정답·해설. COPD 악화, 골격견인, 화상 수액 계산, 산후정신증, 아동학대 신고까지 실전형으로 구성했습니다.",
            "h1": "2027 간호사 국가고시 4회차 30문항<br>문제·정답·해설",
            "lead": "4회차 · 응급·법규 세트입니다. COPD 악화, 골격견인, 화상 수액 계산, 산후정신증, 아동학대 신고처럼 판단과 신고 기준이 함께 나오는 문항입니다.",
            "prose": [
                "4회차는 <b>응급·법규</b>입니다. 응급 상황의 처치 순서와 함께, 법과 규정에 따라 <b>누구에게 언제 보고·신고하는지</b>를 묻습니다. 아동학대 신고, 정신보건법에 따른 입원 절차, 의료사고 예방을 위한 확인 절차처럼 “옳은 간호”와 “법적으로 옳은 행동”이 겹치는 지점이 출제됩니다.",
                "화상 수액 계산처럼 공식이 필요한 문항은 해설에 계산 과정을 그대로 적었습니다. 공식을 외우기보다 <b>단위와 시간</b>을 먼저 확인하는 습관이 실수를 줄입니다. 골격견인·COPD 악화 문항은 체위와 산소 농도처럼 세부 수치가 정답을 가르는 유형입니다.",
                "이 회차까지 풀었다면 네 세트를 모두 경험한 것입니다. 점수보다 중요한 것은 <b>같은 유형에서 반복해서 틀리는지</b>입니다. 결과 화면의 영역별 정답률을 회차별로 비교해 보세요.",
            ],
            "howto": [
                "응급 문항은 ‘가장 먼저’와 ‘즉시 보고’를 표시하며 읽는다.",
                "계산 문항은 공식·단위·시간을 종이에 적고 푼다.",
                "네 회차를 모두 푼 뒤 과목별 정답률을 비교한다.",
            ],
        },
        {
            "file": "study/nclex-1.html",
            "track": "nclex",
            "round": "nclex-r1",
            "hash": "nclex",
            "nav": "study",
            "title": "NCLEX-RN NGN 모의고사 1회차 25문항 문제·해설 | RN CBT",
            "desc": "NCLEX-RN Next Gen 대비 1회차 25문항(영문) 문제·정답·해설. 우선순위·위임·약리·전해질·응급·모성소아를 고르게 담았고 SATA 문항을 포함합니다.",
            "h1": "NCLEX-RN NGN 1회차 25문항<br>문제·정답·해설 (English)",
            "lead": "우선순위·위임·약리·전해질·응급·모성소아를 고르게 담은 기본 세트입니다. 문항은 영어 원문, 해설은 한국어로 정리했습니다.",
            "prose": [
                "NCLEX-RN은 정답을 고르는 시험이 아니라 <b>판단의 순서</b>를 묻는 시험입니다. 같은 상황에서도 “가장 먼저”, “가장 중요하게 확인할”, “보고해야 할” 같은 표현이 답을 바꿉니다. 1회차는 우선순위(ABCDE), 위임(delegation), 약리, 전해질, 응급, 모성·소아를 고르게 담아 그 판단 기준을 한 번에 점검합니다.",
                "문항 지문은 실제 NCLEX와 같이 영어로 두고, 해설은 한국어로 썼습니다. 영어 지문을 한국어로 번역해 외우면 실제 시험에서 표현이 바뀌는 순간 흔들리기 때문입니다. 해설에서 핵심 영어 표현(stridor, oliguria, patency, delegation 등)을 굵게 표시해 두었으니, 지문과 함께 읽으면 어휘가 같이 늘어납니다.",
                "SATA(복수 정답) 문항은 모든 보기가 맞아야 정답으로 채점됩니다. 이 페이지에서는 정답 보기를 모두 표시했으니, 왜 나머지 보기가 틀렸는지까지 확인하세요. 해설의 마지막 줄은 시험장에서 바로 쓸 수 있는 한 줄 암기 팁입니다.",
            ],
            "howto": [
                "영어 지문을 끝까지 읽고, 질문의 핵심 동사(assess, report, administer, delegate)를 먼저 표시한다.",
                "SATA는 보기마다 O/X를 적으며 판단한다(하나라도 애매하면 지문 조건을 다시 본다).",
                "해설의 영어 표현을 따로 모아 어휘 노트로 만든다.",
            ],
        },
        {
            "file": "study/nclex-2.html",
            "track": "nclex",
            "round": "nclex-r2",
            "hash": "nclex",
            "nav": "study",
            "title": "NCLEX-RN NGN 모의고사 2회차 25문항 문제·해설 | RN CBT",
            "desc": "NCLEX-RN Next Gen 2회차 25문항(영문) 문제·정답·해설. Sepsis, PE, stroke, digoxin·warfarin, 고칼륨혈증 심전도, C. diff 격리, 전자간증과 태아 모니터링.",
            "h1": "NCLEX-RN NGN 2회차 25문항<br>문제·정답·해설 (English)",
            "lead": "2회차 · Acute Care 세트입니다. Sepsis, 폐색전증, 뇌졸중, 디곡신·와파린, 고칼륨혈증 심전도, C. diff 격리, 전자간증과 태아 모니터링을 다룹니다.",
            "prose": [
                "2회차는 <b>Acute Care</b>입니다. 응급실과 중환자실에서 실제로 순서를 가르는 상황—패혈증, 폐색전증, 뇌졸중, 고칼륨혈증—을 모았습니다. 이 유형에서 점수를 가르는 것은 지식의 양이 아니라 <b>시간 순서</b>입니다. 패혈증에서 혈액배양을 항생제 전에 뽑는 이유, 뇌졸중에서 CT를 먼저 하는 이유처럼 ‘왜 이 순서인가’를 해설에 적었습니다.",
                "C. diff 격리, 전자간증의 황산마그네슘 독성 감시, 태아 모니터링의 late deceleration처럼 감염·모성 영역도 함께 넣었습니다. 약물 문항은 디곡신 독성과 와파린 INR처럼 <b>수치로 위험을 판단하는</b> 유형입니다.",
                "문항 지문은 영어, 해설은 한국어입니다. 해설에서는 영어 의학용어를 그대로 두고 괄호에 뜻을 붙였습니다. 시험장에서 영어 지문을 읽는 속도를 올리려면, 한국어 해설을 읽은 뒤 영어 지문을 다시 한 번 소리 내어 읽는 방법이 효과적입니다.",
            ],
            "howto": [
                "시간 순서가 나오는 문항은 ‘무엇을 먼저’ 표시하며 읽는다.",
                "수치(INR, K+, Mg)가 나오면 정상 범위를 먼저 확인한다.",
                "격리 문항은 전파 경로(공기·비말·접촉)를 먼저 판단한다.",
            ],
        },
        {
            "file": "study/nclex-3.html",
            "track": "nclex",
            "round": "nclex-r3",
            "hash": "nclex",
            "nav": "study",
            "title": "NCLEX-RN NGN 모의고사 3회차 25문항 문제·해설 | RN CBT",
            "desc": "NCLEX-RN Next Gen 3회차 25문항(영문) 문제·정답·해설. 오피오이드 진정, 위장관 출혈, 리튬·페니토인 혈중농도, 저칼슘혈증, 화상, 크룹과 신생아 황달.",
            "h1": "NCLEX-RN NGN 3회차 25문항<br>문제·정답·해설 (English)",
            "lead": "3회차 · Medication & Safety 세트입니다. 오피오이드 진정, 위장관 출혈, 리튬·페니토인 농도, 저칼슘혈증, 화상, 크룹과 신생아 황달을 다룹니다.",
            "prose": [
                "3회차는 <b>Medication &amp; Safety</b>입니다. 약물을 ‘주는’ 문제가 아니라 <b>주기 전에 확인하고, 준 뒤에 관찰하는</b> 문제를 모았습니다. 오피오이드 투여 후 진정 척도 확인, 리튬과 페니토인의 혈중농도, 저칼슘혈증의 Trousseau·Chvostek 징후처럼 관찰 항목이 정답을 가르는 유형입니다.",
                "안전 영역에서는 화상의 체표면적과 수액, 위장관 출혈의 우선 확인(혈압·맥박·의식), 크룹의 기도 관리, 신생아 황달의 광선요법 기준을 다룹니다. 소아 문항은 성인과 달리 <b>체중 기반 용량</b>과 보호자 교육이 함께 나오는 경우가 많습니다.",
                "SATA 문항은 위임(delegation)과 관련된 내용이 포함되어 있습니다. “간호사만 할 수 있는 일”과 “위임할 수 있는 일”을 구분하는 기준(사정·교육·평가 vs 안정된 대상자의 일상 업무)을 해설에서 정리했습니다.",
            ],
            "howto": [
                "투약 문항은 ‘주기 전 확인 → 투여 → 투여 후 관찰’ 세 단계로 나눠 읽는다.",
                "소아 문항은 체중과 용량 단위를 확인한다.",
                "위임 문항은 사정·교육·평가 여부로 먼저 나눈다.",
            ],
        },
        {
            "file": "study/nclex-4.html",
            "track": "nclex",
            "round": "nclex-r4",
            "hash": "nclex",
            "nav": "study",
            "title": "NCLEX-RN NGN 모의고사 4회차 25문항 문제·해설 | RN CBT",
            "desc": "NCLEX-RN Next Gen 4회차 25문항(영문) 문제·정답·해설. 두부손상, 구획증후군, 수혈 반응, 흉관, 반코마이신, ABG 보상, 제대탈출.",
            "h1": "NCLEX-RN NGN 4회차 25문항<br>문제·정답·해설 (English)",
            "lead": "4회차 · Critical Care 세트입니다. 두부손상, 구획증후군, 수혈 반응, 흉관, 반코마이신, ABG 보상, 제대탈출을 다룹니다.",
            "prose": [
                "4회차는 <b>Critical Care</b>입니다. 중환자실에서 나타나는 전형적인 위험 신호—두부손상의 의식 변화, 구획증후군의 5P, 수혈 반응의 초기 증상, 흉관의 기포·출혈—를 모았습니다. 이 유형은 <b>정상과 다른 것을 먼저 알아채는</b> 것이 핵심입니다.",
                "ABG 보상 문항은 수치를 외우는 대신 단계적으로 판단하도록 해설을 구성했습니다. pH → PaCO2 → HCO3 순서로 보며 호흡성·대사성, 보상 여부를 가리는 절차입니다. 반코마이신처럼 혈중농도와 신기능을 함께 보는 약물도 포함했습니다.",
                "산과 응급(제대탈출)은 위치와 자세가 정답을 결정합니다. 네 회차를 모두 풀었다면, 틀린 문항을 유형별(우선순위·약물·안전·산과)로 묶어 다시 보는 것이 가장 효율적입니다.",
            ],
            "howto": [
                "위험 신호 문항은 ‘정상과 다른 것’을 먼저 찾는다.",
                "ABG는 pH → PaCO2 → HCO3 순서로 종이에 적으며 판단한다.",
                "산과 응급은 대상자의 자세와 위치를 그림으로 그려 확인한다.",
            ],
        },
    ],
}

# ---------------------------------------------------------------- 페이지 생성
def find_track(data, tid):
    for t in data["tracks"]:
        if t["id"] == tid:
            return t
    raise SystemExit("track not found: " + tid)


def questions_of(track, round_id=None):
    if round_id:
        for r in track["rounds"]:
            if r["id"] == round_id:
                return r["questions"], r
        raise SystemExit("round not found: " + round_id)
    return track["questions"], None


def related_cards(cfg, specs, current_file, prefix):
    out = []
    for s in specs:
        if s["file"] == current_file:
            continue
        href = s["file"].split("/")[-1]
        out.append(
            f'        <a class="link-card" href="{prefix}{href}">\n'
            f'          <span class="k">{esc(s["kicker"])}</span>\n'
            f'          <span class="t">{esc(s["card_title"])}</span>\n'
            f'          <span class="d">{esc(s["card_desc"])}</span>\n'
            "        </a>"
        )
    return (
        "    <section>\n      <h2>같이 보면 좋은 학습자료</h2>\n"
        '      <div class="card-grid two">\n' + "\n".join(out) + "\n      </div>\n    </section>\n"
    )


def build_page(cfg, spec, data, specs):
    track = find_track(data, spec["track"])
    qs, rnd = questions_of(track, spec.get("round"))
    body_html, order, groups = render_body(qs)
    url = cfg["root"] + spec["file"]
    bc = breadcrumb_ld(cfg, [
        ("간호공부", "https://akswnakswn-byte.github.io/"),
        (cfg["site_name"] + " 문제·해설", cfg["root"] + "study/"),
        (spec["card_title"], None),
    ])
    ld = '<script type="application/ld+json">\n' + bc + "\n</script>\n"
    ld += ('<script type="application/ld+json">\n' + json.dumps({
        "@context": "https://schema.org",
        "@type": "LearningResource",
        "name": spec["card_title"],
        "description": spec["desc"],
        "url": url,
        "inLanguage": "ko",
        "learningResourceType": "모의고사 문제·해설",
        "educationalLevel": spec["kicker"],
        "teaches": order,
        "isAccessibleForFree": True,
        "author": {"@type": "Person", "name": "장민주", "jobTitle": "간호사"},
        "publisher": {"@type": "Organization", "name": "간호공부"},
    }, ensure_ascii=False, indent=2) + "\n</script>\n")

    prose = "".join(f"        <p>{p}</p>\n" for p in spec["prose"])
    howto = "".join(f"          <li>{h}</li>\n" for h in spec["howto"])
    set_note = ""
    if rnd is not None:
        set_note = (
            f'      <div class="note"><b>{esc(rnd["label"])} 구성</b> {esc(rnd.get("desc", ""))}</div>\n'
        )
    elif track.get("intro"):
        set_note = f'      <div class="note"><b>세트 구성</b> {esc(track["intro"])}</div>\n'

    total = len(qs)
    start = (
        head(spec["title"], spec["desc"], url, "../doc.css", ld)
        + header_nav(cfg, "../", spec["nav"])
        + f"""<div class="hero">
  <div class="wrap">
    <p class="eyebrow">{esc(spec["kicker"])} · 전체 {total}문항 · 정답·해설 포함</p>
    <h1>{spec["h1"]}</h1>
    <p class="lead">{esc(spec["lead"])}</p>
    <div class="cta-row">
      <a class="btn primary" href="../index.html#{spec["hash"]}">실전처럼 풀기 — 인터랙티브 CBT</a>
      <a class="btn ghost" href="index.html">학습자료 전체 보기</a>
    </div>
  </div>
</div>
<main id="main">
  <div class="wrap">
    <section>
      <div class="card">
{prose}      </div>
    </section>

    <section>
      <h2>이 페이지를 쓰는 순서</h2>
      <div class="card">
        <ol>
{howto}        </ol>
      </div>
    </section>

    <section>
      <h2>세트 구성과 문항 배분</h2>
{set_note}{render_subject_table(order, groups)}    </section>

    <section>
      <h2>과목별 문제·정답·해설</h2>
      <p>정답은 각 문항 아래에 바로 표시했습니다. 보기 중 정답인 항목은 초록색으로 강조되어 있어, 해설을 읽기 전에 어느 보기가 답이었는지 바로 확인할 수 있습니다. 복수 정답(SATA) 문항은 <b>모든 정답 보기</b>를 표시했습니다.</p>
{render_toc(order)}
    </section>

{body_html}
{render_tips(qs)}
{related_cards(cfg, specs, spec["file"], "")}    <section>
      <div class="note">
        <b>학습용 안내</b> 이 페이지의 문항과 해설은 학습을 돕기 위해 만든 자체 창작물입니다. 국시원·NCLEX 기출 원문을 복제하지 않았고, 실제 시험의 문항 수·배점과 다를 수 있습니다.
        오류를 발견하면 <a href="https://cafe.naver.com/ganjonara">네이버 카페 간호나라</a> 게시판에 알려 주세요.
      </div>
    </section>
  </div>
</main>
"""
        + footer(cfg, "../")
    )
    return start


def build_study_index(cfg, specs):
    cards = []
    for s in specs:
        cards.append(
            f'        <a class="link-card" href="{s["file"].split("/")[-1]}">\n'
            f'          <span class="k">{esc(s["kicker"])}</span>\n'
            f'          <span class="t">{esc(s["card_title"])}</span>\n'
            f'          <span class="d">{esc(s["card_desc"])}</span>\n'
            "        </a>"
        )
    title = "문제·해설 전체 목록 — 정답과 해설을 한 페이지에 | " + cfg["site_name"]
    desc = ("모의고사 전체 문항의 문제·보기·정답·해설을 정적 페이지로 정리했습니다. "
            + " / ".join(s["card_title"] for s in specs) + ".")
    url = cfg["root"] + "study/"
    start = (
        head(title, desc, url, "../doc.css", "", "website")
        + header_nav(cfg, "../", "study")
        + f"""<div class="hero">
  <div class="wrap">
    <p class="eyebrow">{esc(cfg["site_name"])} · 정적 학습자료</p>
    <h1>문제·해설 전체 목록</h1>
    <p class="lead">인터랙티브 CBT에서 푼 뒤, 틀린 문항을 찾아 읽을 수 있도록 모든 문항의 문제·보기·정답·해설을 페이지로 나눠 두었습니다. 인쇄·검색·스크랩이 자유롭고, 회원가입 없이 바로 열립니다.</p>
    <div class="cta-row">
      <a class="btn primary" href="../index.html">실전 CBT로 풀기</a>
    </div>
  </div>
</div>
<main id="main">
  <div class="wrap">
    <section>
      <h2>학습자료 목록</h2>
      <div class="card-grid two">
{chr(10).join(cards)}
      </div>
    </section>

    <section>
      <h2>인터랙티브 CBT와 무엇이 다른가요</h2>
      <div class="card">
        <p>인터랙티브 CBT(<a href="../index.html">홈</a>)는 실제 시험처럼 타이머가 흐르고, 답을 고르면 바로 채점되며, 끝나면 영역별 정답률이 나옵니다. 반면 이 학습자료 페이지는 <b>모든 문항과 해설이 글자로 펼쳐져 있는 사전</b>입니다.</p>
        <ul>
          <li><b>풀 때는 CBT</b> — 시간 압박과 화면 적응을 함께 연습합니다.</li>
          <li><b>복습할 때는 이 페이지</b> — 틀린 문항의 해설을 검색(Ctrl+F)으로 찾습니다.</li>
          <li><b>시험 전날은 암기 팁</b> — 각 페이지 아래 ‘문항별 암기 팁 모아보기’만 읽습니다.</li>
        </ul>
        <p>두 페이지의 문항은 같은 데이터에서 나오므로 번호와 내용이 정확히 일치합니다.</p>
      </div>
    </section>
  </div>
</main>
"""
        + footer(cfg, "../")
    )
    return start


# ---------------------------------------------------------------- about / privacy
ABOUT = {
    "nursing": {
        "title": "사이트 소개 — 만든 사람과 편집 기준 | 간호·요양 CBT",
        "desc": "간호·요양 CBT 미니 모의고사를 만든 사람과 문항 제작·검수 기준을 소개합니다. 간호학 석사, 대학병원 마취회복실 임상 10년, 다락원 교재 3권 집필, 미국 뉴욕주 간호사(NCLEX-RN) 면허.",
        "h1": "사이트 소개",
        "lead": "간호조무사·요양보호사 시험을 준비하는 사람이 회원가입 없이, 돈을 내지 않고, 실제 출제 범위 그대로 문제를 풀 수 있게 만든 사이트입니다.",
        "sections": [
            ("무엇을 하는 사이트인가요",
             ["<p><b>간호·요양 CBT 미니 모의고사</b>는 2027년 시험을 준비하는 간호조무사·요양보호사 수험생을 위한 무료 모의고사입니다. 간호조무사 5과목 1회차 80문항·2회차 40문항(합 120문항), 요양보호사 4영역 1회차 80문항·2회차 40문항(합 120문항)을 실제 시험처럼 풀 수 있고, 채점이 끝나면 영역별 정답률과 전체 해설이 나옵니다.</p>",
              "<p>문제를 푸는 화면(인터랙티브 CBT)과 별도로, 모든 문항의 문제·보기·정답·해설을 글자로 정리한 <a href=\"study/index.html\">학습자료 페이지</a>를 함께 운영합니다. 시험 전날 암기 팁만 훑고 싶을 때, 틀린 문항의 해설을 검색으로 찾고 싶을 때를 위해서입니다.</p>",
              "<p>회원가입, 로그인, 개인정보 입력이 없습니다. 점수 기록은 방문자의 브라우저(localStorage)에만 저장되고 서버로 전송되지 않습니다.</p>"]),
            ("만든 사람",
             ["<p>간호사 <b>장민주</b>가 만들고 운영합니다.</p>",
              "<ul>"
              "<li>인하대학교 간호학 석사(2026년 2월 졸업)</li>"
              "<li>분당차병원 마취회복실 임상 10년 — 수술 전후 환자 안전, 투약, 응급 대응을 현장에서 다룸</li>"
              "<li>간호학원 운영·강의(2025년 11월까지) — 간호조무사·요양보호사 수험생을 직접 가르침</li>"
              "<li>다락원 간호 교재 3권 집필</li>"
              "<li>미국 뉴욕주 간호사 면허(NCLEX-RN 합격)</li>"
              "</ul>",
              "<p>학원에서 학생들이 반복해서 틀리는 지점을 보면서, “해설이 짧아서 다시 물어보게 되는 문제”가 많다는 것을 알았습니다. 이 사이트의 해설은 그 질문에 미리 답하는 방식으로 썼습니다. 왜 그 보기가 오답인지, 시험장에서 어떤 한 줄로 기억하면 되는지를 함께 적습니다.</p>"]),
            ("문항 제작·검수 기준",
             ["<ul>"
              "<li><b>기출 복제 없음</b> — 국시원 기출 원문을 그대로 옮기지 않고, 출제 범위와 임상 경험을 바탕으로 새로 씁니다.</li>"
              "<li><b>범위 준수</b> — 간호조무사 세트에는 간호사(RN) 전용 내용을 넣지 않습니다. 과목 배분은 공개된 출제 범위를 따릅니다.</li>"
              "<li><b>정답 인덱스 검수</b> — 문항을 수정할 때마다 보기 순서와 정답 위치를 하나하나 다시 대조하고, 정답·해설·암기 팁이 빠진 문항이 0건인지, 문항 ID가 중복되지 않는지도 함께 봅니다.</li>"
              "<li><b>화면 검수</b> — 각 회차 문항을 실제 화면에서 끝까지 풀어 완주, 채점, 해설 표시, 그림 도식 렌더까지 확인한 뒤 배포합니다.</li>"
              "<li><b>수정 이력</b> — 문항을 고치면 data.js의 버전과 수정일을 함께 올립니다.</li>"
              "</ul>"]),
            ("운영 비용과 광고",
             ["<p>이 사이트는 무료로 운영되며, 서버·도메인 비용은 운영자가 부담합니다. 운영 비용을 충당하기 위해 <b>Google AdSense 광고</b>를 게재할 수 있습니다. 광고는 콘텐츠와 분리해 표시하고, 광고를 눌러야 문제나 해설을 볼 수 있게 만드는 형태는 쓰지 않습니다.</p>",
              "<p>광고·쿠키에 대한 자세한 내용은 <a href=\"privacy.html\">개인정보처리방침</a>에 적어 두었습니다.</p>"]),
            ("문의·오류 신고",
             ["<p>문항 오류, 오탈자, 해설이 부족한 부분을 발견하면 알려 주세요. 확인 후 문항 데이터를 고치고 정적 페이지를 다시 생성합니다.</p>",
              "<ul>"
              "<li>네이버 카페 <a href=\"https://cafe.naver.com/ganjonara\">간호나라</a> 게시판</li>"
              "<li>네이버 프리미엄콘텐츠 <a href=\"https://contents.premium.naver.com/ganjopass/ganjonara\">간호공부 채널</a></li>"
              "</ul>",
              "<p>개별 답변은 순차적으로 드리며, 문항 자체의 오류는 사이트에 먼저 반영합니다.</p>"]),
        ],
    },
    "rn": {
        "title": "사이트 소개 — 만든 사람과 편집 기준 | RN CBT",
        "desc": "RN CBT(간호사 국가고시·NCLEX-RN 모의고사)를 만든 사람과 문항 제작·검수 기준. 간호학 석사, 마취회복실 임상 10년, 다락원 교재 3권, 미국 뉴욕주 간호사 면허.",
        "h1": "사이트 소개",
        "lead": "간호사 국가고시와 NCLEX-RN을 준비하는 사람을 위해, 회원가입 없이 무료로 풀 수 있는 모의고사를 만듭니다.",
        "sections": [
            ("무엇을 하는 사이트인가요",
             ["<p><b>RN CBT</b>는 2027년 간호사 국가고시 4회차 120문항과 NCLEX-RN NGN 4회차 100문항을 무료로 풀 수 있는 모의고사 사이트입니다. 회차를 고르면 타이머가 시작되고, 문항마다 답을 고르는 즉시 채점과 해설이 나오며, 끝나면 과목별 정답률이 막대로 표시됩니다.</p>",
              "<p>모든 문항의 문제·보기·정답·해설은 <a href=\"study/index.html\">학습자료 페이지</a>에 글로도 정리되어 있습니다. 영어 지문(NCLEX)은 그대로 두고 해설을 한국어로 썼습니다.</p>",
              "<p>회원가입과 개인정보 입력이 없고, 점수 기록은 브라우저(localStorage)에만 남습니다.</p>"]),
            ("만든 사람",
             ["<p>간호사 <b>장민주</b>가 만들고 운영합니다.</p>",
              "<ul>"
              "<li>인하대학교 간호학 석사(2026년 2월 졸업)</li>"
              "<li>분당차병원 마취회복실 임상 10년 — 수술 전후 환자 안전, 투약, 응급 대응</li>"
              "<li>간호학원 운영·강의(2025년 11월까지), 다락원 간호 교재 3권 집필</li>"
              "<li>미국 뉴욕주 간호사 면허(NCLEX-RN 합격)</li>"
              "</ul>",
              "<p>국시와 NCLEX를 모두 준비하는 입장에서 느낀 차이는 분명합니다. 국시는 범위가 정해져 있고, NCLEX는 <b>판단의 우선순위</b>를 묻습니다. 그래서 국시 문항은 범위를 벗어나지 않게, NCLEX 문항은 “가장 먼저 할 일”이 분명하게 드러나게 구성했습니다.</p>"]),
            ("문항 제작·검수 기준",
             ["<ul>"
              "<li><b>기출 복제 없음</b> — 국시원·NCLEX 기출 원문을 복제하지 않고 새로 씁니다.</li>"
              "<li><b>과목 배분</b> — 국시 8과목(성인·모성·아동·지역사회·정신·간호관리·기본간호·보건의약관계법규)을 회차별로 나눠 담았습니다.</li>"
              "<li><b>SATA 채점</b> — 복수 정답 문항은 모든 보기가 맞아야 정답으로 채점합니다. 해설에는 정답 보기와 오답 보기의 이유를 함께 적습니다.</li>"
              "<li><b>오류 점검</b> — 정답 인덱스, 해설·암기 팁 누락, 문항 ID 중복, 도식 렌더까지 하나씩 대조해 확인합니다.</li>"
              "<li><b>수정 이력</b> — 문항을 고치면 data.js 버전과 수정일을 올리고 정적 페이지를 다시 생성합니다.</li>"
              "</ul>"]),
            ("운영 비용과 광고",
             ["<p>무료로 운영하며 서버·도메인 비용은 운영자가 부담합니다. 운영 비용을 위해 <b>Google AdSense 광고</b>를 게재할 수 있습니다. 광고는 콘텐츠와 분리해 표시하며, 광고 시청을 조건으로 문제를 공개하지 않습니다.</p>",
              "<p>자세한 내용은 <a href=\"privacy.html\">개인정보처리방침</a>을 참고하세요.</p>"]),
            ("문의·오류 신고",
             ["<p>문항 오류·오탈자·해설 보강이 필요한 부분을 알려 주시면 확인 후 반영합니다.</p>",
              "<ul>"
              "<li>네이버 카페 <a href=\"https://cafe.naver.com/ganjonara\">간호나라</a> 게시판</li>"
              "<li>네이버 프리미엄콘텐츠 <a href=\"https://contents.premium.naver.com/ganjopass/ganjonara\">간호공부 채널</a></li>"
              "</ul>"]),
        ],
    },
}

PRIVACY_SECTIONS = [
    ("이 방침의 적용 범위",
     ["<p>이 개인정보처리방침은 <b>{site}</b>(이하 ‘사이트’)가 제공하는 모든 페이지에 적용됩니다. 사이트는 회원가입 절차가 없으며, 이름·전화번호·주민등록번호 같은 개인정보를 직접 입력받지 않습니다.</p>",
      "<p>사이트에서 외부 링크(네이버 카페, 네이버 프리미엄콘텐츠, 다른 사이트)를 눌러 이동한 경우에는 그 서비스의 개인정보처리방침이 적용됩니다.</p>"]),
    ("수집하는 정보와 이용 목적",
     ["<p>사이트는 서버에 개인 식별 정보를 저장하지 않습니다. 다만 다음 정보가 자동으로 생성·처리될 수 있습니다.</p>",
      "<ul>"
      "<li><b>접속 기록</b> — GitHub Pages 호스팅 과정에서 IP 주소, 브라우저 종류, 접속 시각, 요청한 페이지가 서비스 제공자의 서버 로그에 남을 수 있습니다. 보안과 서비스 안정성을 위한 것입니다.</li>"
      "<li><b>학습 기록(localStorage)</b> — 푼 문항, 점수, 설정(해설 표시 여부)은 방문자의 브라우저에만 저장됩니다. 서버로 전송되지 않으며, 브라우저 데이터를 지우면 함께 삭제됩니다.</li>"
      "</ul>"]),
    ("쿠키와 광고(Google AdSense)",
     ["<p>사이트는 운영 비용 충당을 위해 <b>Google AdSense</b>를 통해 광고를 게재할 수 있습니다. 광고가 게재되는 경우 다음 내용이 적용됩니다.</p>",
      "<ul>"
      "<li>Google을 포함한 제3자 광고 사업자는 쿠키를 사용해 방문자가 이 사이트 또는 다른 사이트를 방문한 기록을 바탕으로 광고를 표시할 수 있습니다.</li>"
      "<li>Google이 광고 쿠키를 사용하면 Google과 파트너가 방문자의 이 사이트 및 인터넷의 다른 사이트 방문 기록을 토대로 광고를 게재할 수 있습니다.</li>"
      "<li>방문자는 <a href=\"https://www.google.com/settings/ads\" rel=\"nofollow noopener\" target=\"_blank\">Google 광고 설정</a>에서 맞춤 광고를 사용 중지할 수 있습니다. 제3자 광고 사업자의 맞춤 광고는 <a href=\"https://optout.aboutads.info/\" rel=\"nofollow noopener\" target=\"_blank\">aboutads.info</a>에서 일괄 해제할 수 있습니다.</li>"
      "<li>맞춤 광고를 사용 중지해도 광고는 계속 표시되며, 이때는 방문 기록이 아닌 페이지 내용을 기준으로 한 광고가 나옵니다.</li>"
      "<li>Google의 데이터 처리 방식은 <a href=\"https://policies.google.com/technologies/partner-sites\" rel=\"nofollow noopener\" target=\"_blank\">Google 파트너 사이트 정책</a>에서 확인할 수 있습니다.</li>"
      "</ul>",
      "<p>사이트는 광고 클릭을 유도하거나 광고를 콘텐츠로 오인하게 만드는 배치를 쓰지 않습니다.</p>"]),
    ("분석 도구",
     ["<p>사이트는 방문 통계를 위해 별도의 방문자 추적 스크립트를 두지 않습니다. 다만 Google AdSense가 광고 게재 과정에서 자체적으로 집계하는 정보는 위 ‘쿠키와 광고’ 항목을 따릅니다. 향후 분석 도구를 도입하면 이 방침을 먼저 갱신합니다.</p>"]),
    ("보관 기간과 파기",
     ["<p>사이트가 직접 보관하는 개인정보는 없습니다. 학습 기록은 방문자의 브라우저에만 남고, 브라우저 설정에서 삭제할 수 있습니다. 호스팅 사업자의 접속 로그는 해당 사업자의 보관 정책을 따릅니다.</p>"]),
    ("이용자의 권리",
     ["<p>방문자는 언제든지 브라우저의 쿠키·사이트 데이터 삭제 기능으로 학습 기록과 광고 쿠키를 지울 수 있습니다. 맞춤 광고를 원하지 않으면 위 링크에서 사용 중지할 수 있습니다.</p>"]),
    ("아동의 개인정보",
     ["<p>사이트는 만 14세 미만 아동을 대상으로 하지 않으며, 아동의 개인정보를 의도적으로 수집하지 않습니다.</p>"]),
    ("방침의 변경",
     ["<p>법령이나 서비스 내용이 바뀌면 이 방침을 수정하고, 페이지 상단에 시행일을 표시합니다. 중요한 변경이 있으면 사이트 첫 화면이나 이 페이지에서 안내합니다.</p>"]),
    ("문의처",
     ["<p>개인정보와 관련한 문의는 아래 채널로 보내 주세요. 확인 후 7일 이내에 답변드립니다.</p>",
      "<ul>"
      "<li>네이버 카페 <a href=\"https://cafe.naver.com/ganjonara\">간호나라</a> 게시판</li>"
      "<li>네이버 프리미엄콘텐츠 <a href=\"https://contents.premium.naver.com/ganjopass/ganjonara\">간호공부 채널</a></li>"
      "</ul>"]),
]


def build_about(cfg, key):
    a = ABOUT[key]
    body = []
    for h, paras in a["sections"]:
        body.append(f"    <section>\n      <h2>{esc(h)}</h2>\n      <div class=\"card\">\n")
        body.append("".join("        " + p + "\n" for p in paras))
        body.append("      </div>\n    </section>\n")
    url = cfg["root"] + "about.html"
    return (
        head(a["title"], a["desc"], url, "doc.css", "", "website")
        + header_nav(cfg, "", "about")
        + f"""<div class="hero">
  <div class="wrap">
    <p class="eyebrow">{esc(cfg["site_name"])} · 사이트 소개</p>
    <h1>{esc(a["h1"])}</h1>
    <p class="lead">{esc(a["lead"])}</p>
    <div class="cta-row">
      <a class="btn primary" href="index.html">모의고사 풀러 가기</a>
      <a class="btn ghost" href="study/index.html">문제·해설 보기</a>
    </div>
  </div>
</div>
<main id="main">
  <div class="wrap">
{chr(10).join(body)}  </div>
</main>
"""
        + footer(cfg, "")
    )


def build_privacy(cfg):
    site = cfg["site_name"]
    body = []
    for h, paras in PRIVACY_SECTIONS:
        body.append(f"    <section>\n      <h2>{esc(h)}</h2>\n      <div class=\"card\">\n")
        body.append("".join("        " + p.replace("{site}", site) + "\n" for p in paras))
        body.append("      </div>\n    </section>\n")
    title = "개인정보처리방침 | " + site
    desc = f"{site}의 개인정보처리방침입니다. 수집하는 정보, 쿠키와 Google AdSense 광고, 학습 기록(localStorage), 보관 기간, 이용자 권리, 문의처를 안내합니다."
    url = cfg["root"] + "privacy.html"
    return (
        head(title, desc, url, "doc.css", "", "website")
        + header_nav(cfg, "", "privacy")
        + f"""<div class="hero">
  <div class="wrap">
    <p class="eyebrow">시행일 2026년 12월 7일</p>
    <h1>개인정보처리방침</h1>
    <p class="lead">{esc(site)}는 회원가입 없이 이용하는 무료 학습 사이트입니다. 어떤 정보가 남고 남지 않는지 이 페이지에 모두 적었습니다.</p>
  </div>
</div>
<main id="main">
  <div class="wrap">
{chr(10).join(body)}  </div>
</main>
"""
        + footer(cfg, "")
    )


def build_robots(cfg, urls):
    return "User-agent: *\nAllow: /\n\nSitemap: {root}sitemap.xml\n".format(root=cfg["root"])


def build_sitemap(cfg, urls):
    items = []
    for u, prio in urls:
        items.append(
            "  <url>\n"
            f"    <loc>{u}</loc>\n"
            "    <lastmod>2026-12-21</lastmod>\n"
            f"    <priority>{prio}</priority>\n"
            "  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(items)
        + "\n</urlset>\n"
    )

KICKERS = {
    "kna-r1": ("간호조무사 1회차", "2027 간호조무사 1회차 80문항 전체 문제·해설", "5과목 80문항의 문제·보기·정답·해설. 그림 도식 8문항 포함."),
    "kna-r2": ("간호조무사 2회차", "2027 간호조무사 2회차 40문항 — 실전 사례", "상황 판단·최신 법령 중심 40문항. 기초간호 8·보건간호 7·공중보건 8·의료법규 6·실기 11."),
    "ybs-r1": ("요양보호사 1회차", "2027 요양보호사 1회차 80문항 전체 문제·해설", "4영역 80문항의 문제·보기·정답·해설. 그림 도식 8문항 포함."),
    "ybs-r2": ("요양보호사 2회차", "2027 요양보호사 2회차 40문항 — 현장 실전", "4영역 각 10문항, 상황 판단과 최신 장기요양 제도 중심 40문항."),
    "kna": ("간호조무사 1회차", "2027 간호조무사 1회차 80문항 전체 문제·해설", "5과목 80문항의 문제·보기·정답·해설. 그림 도식 8문항 포함."),
    "ybs": ("요양보호사 80문항", "2027 요양보호사 80문항 전체 문제·해설", "4영역 80문항의 문제·보기·정답·해설. 그림 도식 8문항 포함."),
    "rn-r1": ("간호사 국시 1회차", "국시 1회차 30문항 — 기본 종합", "8과목을 고르게 담은 기본 세트 30문항."),
    "rn-r2": ("간호사 국시 2회차", "국시 2회차 30문항 — 질환 집중", "심전도·ABGA·체위 도식, 급성기 질환 집중 30문항."),
    "rn-r3": ("간호사 국시 3회차", "국시 3회차 30문항 — 약물·검사", "디곡신 독성·태아안녕검사·인슐린·산소 기구 30문항."),
    "rn-r4": ("간호사 국시 4회차", "국시 4회차 30문항 — 응급·법규", "COPD·견인·화상 수액·산후정신증·아동학대 신고 30문항."),
    "nclex-r1": ("NCLEX 1회차", "NCLEX 1회차 25문항 — 기본 종합", "우선순위·위임·약리·전해질·응급·모성소아 25문항."),
    "nclex-r2": ("NCLEX 2회차", "NCLEX 2회차 25문항 — Acute Care", "Sepsis·PE·stroke·고칼륨혈증·전자간증 25문항."),
    "nclex-r3": ("NCLEX 3회차", "NCLEX 3회차 25문항 — Medication & Safety", "오피오이드·리튬·저칼슘·화상·크룹·황달 25문항."),
    "nclex-r4": ("NCLEX 4회차", "NCLEX 4회차 25문항 — Critical Care", "두부손상·구획증후군·수혈 반응·흉관·ABG 25문항."),
}


def main():
    data = load_data()
    guess = "rn" if any(t["id"] == "nclex" for t in data["tracks"]) else "nursing"
    cfg = SITES[guess]
    specs = PAGES[guess]
    for s in specs:
        key = s.get("round") or s["track"]
        k, t, d = KICKERS[key]
        s.setdefault("kicker", k)
        s.setdefault("card_title", t)
        s.setdefault("card_desc", d)

    os.makedirs(os.path.join(REPO, "study"), exist_ok=True)

    for s in specs:
        path = os.path.join(REPO, s["file"])
        open(path, "w", encoding="utf-8").write(build_page(cfg, s, data, specs))
        print("wrote", s["file"])

    open(os.path.join(REPO, "study", "index.html"), "w", encoding="utf-8").write(build_study_index(cfg, specs))
    print("wrote study/index.html")

    open(os.path.join(REPO, "about.html"), "w", encoding="utf-8").write(build_about(cfg, guess))
    print("wrote about.html")
    open(os.path.join(REPO, "privacy.html"), "w", encoding="utf-8").write(build_privacy(cfg))
    print("wrote privacy.html")

    urls = [(cfg["root"], "1.0"), (cfg["root"] + "study/", "0.9")]
    for s in specs:
        urls.append((cfg["root"] + s["file"], "0.8"))
    urls += [(cfg["root"] + "about.html", "0.4"), (cfg["root"] + "privacy.html", "0.3")]

    open(os.path.join(REPO, "robots.txt"), "w", encoding="utf-8").write(build_robots(cfg, urls))
    open(os.path.join(REPO, "sitemap.xml"), "w", encoding="utf-8").write(build_sitemap(cfg, urls))
    print("wrote robots.txt, sitemap.xml")

    # doc.css 최신본 배포
    css = open(os.path.join(HERE, "doc.css"), encoding="utf-8").read()
    open(os.path.join(REPO, "doc.css"), "w", encoding="utf-8").write(css)
    print("wrote doc.css")


if __name__ == "__main__":
    main()
