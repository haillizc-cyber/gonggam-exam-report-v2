# Gates: 기출 분석 리포트 ver2 (2.2.0) — 그림을 보고 고른다

Scope: `SPEC-v2.md` 「첫 출시분」 V1~V6 + 2.2.0 의 W1~W4. 자리 다섯의 그림 꼴과 색을 고르면 그대로 조판되는가,
안 고르면 기본 꼴로, 전부 ver1 꼴로 고르면 ver1 지면으로 가는가.
SPEC 의 A5·A11·A12·A14 는 **이 원장 밖이다** (아직 안 지었다).

체커 — `python <gonggam-gates>/scripts/gate.py GATES-v2.md` (스킬 폴더 뿌리에서).
원칙 — **ALL MET 이 아니면 완료 보고를 쓰지 않는다.** 양성 대조(G7)가 막는 것을 함께 본다.

---

- [x] G1: MD 에서 요약본 report.json 이 지어진다 (한글 콘솔에서도 — 환경변수 없이)
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=4f12d195a9f0 bytes=1084 0.1s tools=report_build.py:ae4ba8f4
  CHECK: python scripts/report_build.py examples/samsung_h1_en/exam.json examples/samsung_h1_en .gatework/g2/sum.json --summary
  EXPECT: 삼성고등학교

- [x] G2: MD 에서 상세본 report.json 이 지어진다
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=8ff1e5dcaba3 bytes=669 0.1s tools=report_build.py:ae4ba8f4
  CHECK: python scripts/report_build.py examples/samsung_h1_en/exam.json examples/samsung_h1_en .gatework/g2/det.json --detail
  EXPECT: 삼성고등학교

- [x] G3: 요약본이 기본 꼴(누적 막대 · 도넛)로 구워지고 **1쪽**이다
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=58f3bcfe9e5d bytes=1402 24.2s tools=render_report.py:702b6d90
  NOTE: 넘치면 렌더러가 막는다. 쪽수는 렌더러가 PDF 를 재서 찍는다.
  CHECK: python scripts/render_report.py .gatework/g2/sum.json .gatework/g2/out --summary
  EXPECT: 기출 분석 요약→1쪽

- [x] G4: 상세본이 기본 꼴로 구워진다 (스위스 표지 · 벤토 · 태그 · 스텝 인디케이터 포함)
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=daf2b5723a0e bytes=1398 25.9s tools=render_report.py:702b6d90
  CHECK: python scripts/render_report.py .gatework/g2/det.json .gatework/g2/out
  EXPECT: 5. 난이도 분석

- [x] G5: 두 종이 게이트 전항을 통과한다 — 「그림」 네 줄(꼴 이름 · 종이에 있음 · 센 수 · 실제로 쟀다) 포함
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=9b1404dd92e6 bytes=13664 0.4s tools=gate_check.py:51f4c1b3
  NOTE: 표본의 해설 MD 한 줄에 화살표 글자가 있어 손대기 전에도 차단 1건이 났다.
        그 줄을 고친 뒤의 값이다 (examples/samsung_h1_en/기출정답해설.md).
  CHECK: python scripts/gate_check.py .gatework/g2/out .gatework/g2/det.json --exam examples/samsung_h1_en/exam.json --md examples/samsung_h1_en
  EXPECT: 게이트 통과

- [x] G6: 고르기가 말한 대로 돈다 — 테마 여섯 × 기본 꼴 · 전부 ver1 꼴이면 그림 0 · **누적 데이터 없이 추이를 고르면 막힘** · 누적 데이터를 주면 맨 끝 꼴 · 모르는 꼴 거절 · 색 값 0
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=947ea6449faa bytes=30 0.4s tools=checks.py:47e2d14c
  CHECK: python gates/checks.py picks
  EXPECT: picks ok

- [x] G7: **양성 대조** — 그림이 어긋나면 게이트가 막는다 (열 갈래) · 성한 종이는 통과시킨다
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=d4914110f88a bytes=799 0.1s tools=negative.py:87f3a63f
  CHECK: python gates/negative.py charts
  EXPECT: negative control ok

- [x] G8: 견본판 한 장이 찍힌다 — 이 시험 숫자로 그린 꼴 전부 + 색 여섯 벌
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=7511fae6a77b bytes=88 1.3s tools=pick_sheet.py:8bfc853d
  CHECK: python scripts/pick_sheet.py .gatework/g2/det.json .gatework/g2/pick
  EXPECT: pick sheet ok

- [x] G9: 옛 양성 대조가 그대로 산다 — 요약본 필수 블록을 빼면 막는다 (게이트를 느슨하게 만들지 않았나)
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=b8bc0151588d bytes=116 52.1s tools=negative.py:87f3a63f
  CHECK: python gates/negative.py summary
  EXPECT: negative control ok

- [x] G11: 고르기 화면 → design.json → exam.json 이 이어진다 — 카드가 SLOTS 와 같고, 어긋난 design.json 셋은 막는다
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=028b06ef7378 bytes=50 1.7s tools=checks.py:47e2d14c
  CHECK: python gates/checks.py pickflow
  EXPECT: pickflow ok

- [x] G12: 플러그인·스킬 이름이 전부 -v2 다 (ver1 과 같이 깔아도 안 겹친다)
  EVIDENCE: 2026-12-12T19:29:03 exit=0 match=yes cwd=C:\dev\apps\gonggam-claude-plugins-examv2\plugins\gonggam-exam-report\skills\gonggam-exam-report-v2 shell=cmd.exe sha256=f729c6d63935 bytes=86 0.1s tools=checks.py:47e2d14c
  CHECK: python gates/checks.py names
  EXPECT: names ok (gonggam-exam-report-v2

- [ ] G10: (수동) 원장님이 고르기 화면과 구운 두 종을 눈으로 본다
  NOTE: 기계가 못 재는 것 — 그림이 한눈에 읽히는가, 글자가 작지 않은가, 색이 학원에 맞는가.
        본 사람이 EVIDENCE 에 직접 적는다.
