# 간호·요양 CBT 미니 모의고사 (무료 모바일 웹)

간호조무사와 요양보호사 시험을 준비하는 사람을 위한 무료 미니 모의고사입니다.
설치·빌드 없이 **순수 HTML + CSS + Vanilla JS**라서 폴더째 GitHub Pages에 올리면 바로 동작합니다.

- 트랙 1: **2027 간호조무사 CBT 모의고사** 120문항 — 1회차 80문항(기초간호학개요 16 · 보건간호학개요 14 · 공중보건학개론 16 · 의료관계법규 12 · 실기 22), 2회차 40문항(기초간호 8 · 보건간호 7 · 공중보건 8 · 의료법규 6 · 실기 11). 회차 선택 시트에서 골라 풀고, 회차별 최고 점수가 따로 남습니다. (5지선다, 간호사 전용 내용 제외)
- 트랙 2: **2027 요양보호사 CBT 모의고사** 80문항 — 요양보호개론·장기요양보험 20 · 노인건강·치매 20 · 요양보호 각론·실무 20 · 응급·감염·노인권익 20 (5지선다)
- 총 **200문항**. 모든 문항은 국시원 기출 원문을 복제하지 않고 임상 10년 RN 관점에서 새로 쓴 자체 창작 문제입니다.
- **그림(도식) 문제 16문항** — 간호조무사 8(맥박 부위·반좌위·멸균영역·산소 기구·근육주사 부위·정맥수액·가슴압박 위치·혈압 커프) + 요양보호사 8(욕창 압력 부위·체위 비교·지팡이 보행 순서·휠체어 각도·옷 입히기 순서·보행기 높이·하임리히 손 위치·가슴압박 위치). 문제 화면에서 발문 아래 카드형 그림 박스(`.q-diagram`)로 SVG가 반응형으로 렌더링됩니다.
- NCLEX-RN은 별도 사이트(`downloads/rn-cbt/`)로 분리했습니다.

---

## 파일 구조

| 파일 | 역할 |
| --- | --- |
| `index.html` | 화면 뼈대, PWA·검색(SEO)·공유 메타태그 |
| `style.css` | 모바일 퍼스트 UI (최대 480px 중앙 정렬, 화이트+딥네이비+민트, 다크 모드 대응) |
| `app.js` | 홈 → 문제 풀이 → 채점/해설/CTA 화면 전환, 채점, 기록 저장 |
| `data.js` | **200문항 전체 데이터** (회차·영역·5지선다·정답·해설·암기팁·그림 도식 SVG) |
| `config.js` | **CTA 링크 3종** — 실제 주소는 여기 한 곳만 고치면 됩니다 |
| `manifest.json` | 홈 화면 추가(PWA) 설정 |
| `sw.js` | 오프라인 대비 서비스워커(네트워크 우선 → 실패 시 캐시) |
| `icons/` | 앱 아이콘 192·512·maskable·apple-touch(180) |
| `validate.py` | Playwright 검수 스크립트 (로컬 전용) |
| `README.md` | 이 문서 |

---

## 로컬에서 확인하기

```bash
cd downloads/nursing-cbt
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000
```

휴대폰에서 보려면 같은 Wi‑Fi에서 `http://<PC IP>:8000` 으로 접속하거나, 배포 후 실제 주소로 확인하세요.

---

## GitHub Pages 배포

1. 저장소 `akswnakswn-byte/nursing-cbt`의 `main` 브랜치에 이 폴더의 파일을 올립니다. `index.html`이 root에 있어야 합니다.
2. 저장소 → **Settings → Pages** → Source **Deploy from a branch**, Branch **main / (root)**.
3. `https://akswnakswn-byte.github.io/nursing-cbt/` 가 열립니다.
4. 휴대폰 브라우저에서 **공유 → 홈 화면에 추가** 하면 앱처럼 실행됩니다.

---

## 결과 화면 CTA 링크 교체

`config.js` 상단 한 곳만 고치면 됩니다.

```js
window.CTA_LINKS = {
  naverPremium: "https://contents.premium.naver.com/ganjopass/ganjonara", // '간호공부' 채널
  kmongKna: "",   // ← 크몽 '간호조무사 전 과목 암기표 + 오답함정 40선'
  kmongCare: "",  // ← 크몽 '요양보호사 기출 포인트 암기표'
  pendingMessage: "링크 준비 중이에요. 곧 실제 주소로 연결됩니다.",
  openInNewTab: true
};
```

- `kmongKna` / `kmongCare`가 빈 문자열이면 버튼을 눌렀을 때 **"준비 중" 안내가 뜨고 아무 데도 이동하지 않습니다.** (지금 상태 — 안전)
- 주소를 바꾼 뒤에는 `sw.js`의 `CACHE = "nursing-cbt-v4"` 이름을 올리면 방문자 캐시가 즉시 갱신됩니다.

---

## 문항 추가·수정 방법

`data.js`의 각 트랙 `rounds[].questions` 배열에 객체를 추가합니다. 새 회차는 `rounds` 배열에 항목을 하나 더 넣고 `storeKey`를 새로 지정합니다(1회차의 `kna`·`ybs` 키는 기존 기록 호환을 위해 그대로 둡니다).

```js
{
  id: "ybs-31",                       // 고유 ID
  subject: "요양보호 각론·실무",        // 반드시 tracks[].subjects 안의 값
  topic: "식사 돕기",                  // 화면에 보이는 소주제
  type: "mcq",                        // "mcq"(5지선다)
  stem: "질문 내용",
  diagram: `<svg viewBox="0 0 320 160" role="img" aria-label="도식 설명"> … </svg>`, // 선택: 그림 문제
  diagramCaption: "그림 아래 작게 표시되는 설명",                                  // 선택
  choices: ["보기1", "보기2", "보기3", "보기4", "보기5"],
  answer: 2,                          // 0부터 시작! 위 배열의 3번째가 정답
  explanation: "해설 1~2줄",
  tip: "암기 팁 한 줄"
}
```

- 문항 수를 바꾸면 결과 화면의 100점 환산과 영역별 막대가 자동으로 다시 계산됩니다.
- 그림 문제는 `diagram`에 인라인 SVG를 그대로 넣습니다. `viewBox`만 맞추면 화면 폭에 맞춰 자동으로 줄고 늘어납니다. (정답이 그림에 글자로 드러나지 않게 기호 A~E·화살표로 표시)

---

## 검수 결과 (2026-12-14)

`validate.py`·`tools/validate_study.py` (헤드리스 Chromium)로 실제 화면을 클릭하며 확인한 결과입니다.

- JS 문법·실행 오류: **0건** (콘솔 에러·페이지 에러 없음)
- 문항 데이터: **200문항(간호조무사 1회차 80 + 2회차 40 + 요양보호사 80)**, 정답 인덱스/해설/암기팁/과목명 누락 **0건**, ID 중복 **0건**, 2회차 발문이 1회차와 중복 **0건**
- 과목 배분 계획 일치 — 간호조무사 1회차 16·14·16·12·22 / 2회차 8·7·8·6·11 / 요양보호사 20·20·20·20
- 간호조무사 1회차 80문항 → 100점 → 영역별 막대 5개 → 전체 해설 80개
- 간호조무사 2회차 40문항 → 100점 → 영역별 막대 5개 → 전체 해설 40개
- 요양보호사 1회차 80문항 → 100점 → 영역별 막대 4개 → 전체 해설 80개
- 회차 선택 시트: 간호조무사 2행(1회차·2회차), 요양보호사 1행, 회차별 '미응시'·'○○점 완료' 뱃지 정상
- 기존 1회차 기록 호환: `localStorage` 키 `kna`·`ybs`를 그대로 읽어 홈에 "2회차 중 1회 완료 · 최고 82점" 표시
- 그림(도식) 문제 **16문항**(간호조무사 1회차 8 + 요양보호사 8) 모두 `.q-diagram svg` 렌더 확인(332×154~214)
- 오답 채점·해설 표시, 해설 끄기 자동 진행, 시험 중 나가기 다이얼로그, 결과 localStorage 저장 정상
- 정적 페이지 5종 + 홈·소개·방침: 내부 링크 깨짐 0건, 목차 앵커 0건, 모바일(390px)·데스크톱(1280px) 가로 넘침 **0px**, 콘솔 에러 0건

다시 검수하려면 (Linux에서 Chromium 라이브러리 경로가 필요할 수 있음):

```bash
cd downloads/nursing-cbt
LD_LIBRARY_PATH=/workspace/.syslibs/root/usr/lib/x86_64-linux-gnu python3 validate.py
```

---

## 참고

- 개인정보를 수집하지 않습니다. 점수 기록은 방문자 브라우저의 localStorage에만 남습니다.
- 외부 라이브러리·폰트·추적 스크립트를 쓰지 않아 로딩이 빠릅니다(전체 1MB 미만).
- 문항·해설은 학습용이며 실제 시험의 문항 수·배점과 다를 수 있습니다. 이 안내는 홈 하단에 표시됩니다.

---

## 정적 학습 페이지 (/study) — 2026-12-07 추가

검색엔진·애드센스 심사를 위해, 앱 없이도 읽히는 **문제·정답·해설 HTML 페이지**를 추가했습니다.
문항은 `data.js`와 100% 동일하며, 문항을 고치면 아래 스크립트로 다시 생성하세요.

| 경로 | 내용 |
| --- | --- |
| `study/index.html` | 학습자료 목록(문제·해설 전체 안내) |
| `study/kna.html` | 간호조무사 1회차 80문항 전체 문제·보기·정답·해설 + 과목별 암기 팁 |
| `study/kna-2.html` | 간호조무사 2회차 40문항 전체 문제·보기·정답·해설 + 과목별 암기 팁 |
| `study/care.html` | 요양보호사 80문항 전체 문제·보기·정답·해설 + 영역별 암기 팁 |
| `about.html` | 사이트 소개·만든 사람·문항 편집 기준·문의 |
| `privacy.html` | 개인정보처리방침(AdSense·쿠키·localStorage) |
| `robots.txt` / `sitemap.xml` | 크롤러 안내 (sitemap에 위 URL 전체 포함) |
| `doc.css` | 위 문서 페이지 공통 스타일 (`tools/doc.css`가 원본) |

### 다시 생성하기

```bash
cd downloads/nursing-cbt
python3 tools/build_study.py          # study/*.html, about, privacy, robots, sitemap, doc.css 재생성
python3 tools/validate_study.py       # 레이아웃·링크·앵커·모바일 넘침·콘솔 오류 검수 (playwright)
python3 validate.py                   # CBT 앱 회귀 검수(3개 회차 완주·기록 호환 등)
```

- `index.html`에는 자바스크립트 실행 전 크롤러가 읽는 정적 안내 블록(`.seo-intro`)이 들어 있습니다.
  앱이 렌더되면 이 블록은 모의고사 화면으로 교체됩니다.
- 홈 하단에 `study/kna.html`·`study/kna-2.html`·`study/care.html` 링크가 추가되었습니다.
- `sw.js` 캐시 버전을 `v7`로 올리고 `study/kna.html`·`study/kna-2.html`·`study/care.html`을 프리캐시에 넣었습니다.
