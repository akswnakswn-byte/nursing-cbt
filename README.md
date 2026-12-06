# 간호·요양 CBT 미니 모의고사 (무료 모바일 웹)

간호조무사와 요양보호사 시험을 준비하는 사람을 위한 무료 미니 모의고사입니다.
설치·빌드 없이 **순수 HTML + CSS + Vanilla JS**라서 폴더째 GitHub Pages에 올리면 바로 동작합니다.

- 트랙 1: **2027 간호조무사 CBT 모의고사** 30문항 — 기초간호학개요 7 · 보건간호학개요 5 · 공중보건학개론 6 · 의료관계법규 5 · 실기 7 (5지선다, 간호사 전용 내용 제외)
- 트랙 2: **2027 요양보호사 CBT 모의고사** 30문항 — 요양보호개론·장기요양보험 6 · 노인건강·치매 8 · 요양보호 각론·실무 10 · 응급·감염·노인권익 6 (5지선다)
- 총 **60문항**. 모든 문항은 국시원 기출 원문을 복제하지 않고 임상 10년 RN 관점에서 새로 쓴 자체 창작 문제입니다.
- NCLEX-RN은 별도 사이트(`downloads/rn-cbt/`)로 분리했습니다.

---

## 파일 구조

| 파일 | 역할 |
| --- | --- |
| `index.html` | 화면 뼈대, PWA·검색(SEO)·공유 메타태그 |
| `style.css` | 모바일 퍼스트 UI (최대 480px 중앙 정렬, 화이트+딥네이비+민트, 다크 모드 대응) |
| `app.js` | 홈 → 문제 풀이 → 채점/해설/CTA 화면 전환, 채점, 기록 저장 |
| `data.js` | **60문항 전체 데이터** (영역·5지선다·정답·해설·암기팁) |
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
- 주소를 바꾼 뒤에는 `sw.js`의 `CACHE = "nursing-cbt-v3"` 이름을 올리면 방문자 캐시가 즉시 갱신됩니다.

---

## 문항 추가·수정 방법

`data.js`의 `tracks[].questions` 배열에 객체를 추가합니다.

```js
{
  id: "ybs-31",                       // 고유 ID
  subject: "요양보호 각론·실무",        // 반드시 tracks[].subjects 안의 값
  topic: "식사 돕기",                  // 화면에 보이는 소주제
  type: "mcq",                        // "mcq"(5지선다)
  stem: "질문 내용",
  choices: ["보기1", "보기2", "보기3", "보기4", "보기5"],
  answer: 2,                          // 0부터 시작! 위 배열의 3번째가 정답
  explanation: "해설 1~2줄",
  tip: "암기 팁 한 줄"
}
```

- 문항 수를 바꾸면 결과 화면의 100점 환산과 영역별 막대가 자동으로 다시 계산됩니다.

---

## 검수 결과 (2026-12-06)

`validate.py` (헤드리스 Chromium)로 실제 화면을 클릭하며 확인한 결과입니다.

- JS 문법·실행 오류: **0건** (콘솔 에러·페이지 에러 없음)
- 문항 데이터: **60문항**, 정답 인덱스/해설/암기팁/과목명 누락 **0건**, ID 중복 **0건**
- 간호조무사 30문항 완주 → 100점 → 영역별 막대 5개 → 전체 해설 30개 → CTA 토스트 정상
- 요양보호사 30문항 완주 → 100점 → 영역별 막대 4개 → 전체 해설 30개 → CTA 토스트 정상
- 오답 채점·해설 표시, 시험 중 나가기 다이얼로그, 결과 localStorage 저장 정상
- 홈 문구 "실전 CBT로 내 약점이 보인다" / "간호조무사 30제 · 요양보호사 30제", '만든 사람' 배지 없음 확인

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
