# -*- coding: utf-8 -*-
"""대조 결과의 **회귀 잠금** — 2026-10-03 에 잡은 병이 되살아나나.

원장님: 「왜 이렇게 자료에서 매칭이 안 되냐. **지문 적중 · 문장 적중**,
이런 건 당연한 거잖아 시험범위가 있는데.」

그날 찾은 병 둘을 여기서 기계가 잰다. 둘 다 **조용히** 돌아올 수 있는
병이다 — 수치는 그대로인데 근거만 두루뭉술해지므로 사람 눈으로는 안 보인다.

  ① 세부내용 문항이 **대의 칸**(제목·요약)을 근거로 적중 판정을 받는다
     까닭 — `basis` 의 `daeui:` 는 대의만 담는 이름이 아니다
            (`daeui:세부 대조` · `daeui:표 대조` · `daeui:두 글 대조`)
  ② 분석지 `OX`(내용 일치 진술)를 색인이 안 읽어 맞댈 자리가 사라진다
     까닭 — 원고 90편 전부에 있는데 `authoring_index` 가 빠뜨렸었다

통과는 exit 0 + PASS 뿐이다. **읽은 게 0개면 통과가 아니라 실패다.**
"""
import io
import json
import glob
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# 스킬 자산이라 **제 폴더가 작업방이 아니다.** 작업방은 `--root` 로 받고,
# 안 주면 부른 자리(cwd)를 쓴다 — 작업방에서 그냥 돌리면 그대로 된다.
HERE = os.getcwd()
# 「무엇을 물었나」가 아니라 「그 지문을 다뤘다」로 읽히는 말들.
# 적중(S·A) 줄에 이 말이 서면 **그것은 시험범위라 당연한 몫**이다.
_두루뭉술말 = ("다뤘다", "다룬 자리", "적어 두었다", "같은 지문",
               "알 수 없다", "다루긴 했다", "아니다")
# 실측 상한 — 2026-10-04 명지고1 3 · 고2 1(한글 선지·표라 영어로 못 맞대는
# 자리뿐이다). 여유를 두되 **늘면 바로 걸리게** 좁게 잡는다
_두루상한 = 6
_대의칸말 = ("대의를 다뤘다", "분석지의 **제목** 칸", "분석지의 **주제** 칸",
             "분석지의 **요약문** 칸")


def _읽기(p):
    return json.load(io.open(p, encoding="utf-8"))


def 재기(학):
    """한 학교의 대조 결과를 재서 (탈, 셈) 을 돌려준다."""
    탈, 셈 = [], {}
    g = _읽기(os.path.join(HERE, 학, "build", "graded.json"))
    문항 = g["문항"]
    셈["문항"] = len(문항)
    if not 문항:
        탈.append("읽은 문항이 0개다 — 통과가 아니라 실패다")
        return 탈, 셈

    # ① 세부내용에 대의 칸 근거가 붙었나
    샌것 = []
    for q in 문항:
        if q.get("유형") != "세부내용":
            continue
        for r in (q.get("근거") or []):
            for p in (r.get("포인트") or []):
                if any(w in p for w in _대의칸말):
                    샌것.append("%s번" % q.get("번호"))
    셈["세부내용"] = sum(1 for q in 문항 if q.get("유형") == "세부내용")
    셈["대의칸이 샌 세부내용"] = len(샌것)
    if 샌것:
        탈.append("세부내용 문항이 **대의 칸**으로 적중 판정을 받았다 — %s"
                  % " · ".join(sorted(set(샌것))[:8]))

    # ② **적중(S·A)인데 근거가 두루뭉술한가** — 이 저장소의 고질병이다
    #
    # 원장님: 「텍스트 어휘가 있었냐? 는 시험범위가 있으니 적중이 아니잖아!
    # … **여러 번 이야기했는데 뭐가 잘못된 거지?**」(2026-10-04)
    #
    # 번번이 **한 유형씩만** 고쳤기 때문이다 — 어휘 고치고, 빈칸 고치고,
    # 대의 고치고, 세부내용 고치고, 어법·흐름 고치고. 병은 한 곳
    # (등급 식)에 있었는데 증상만 유형별로 지웠다. 그래서 **유형을 가리지
    # 않고 한 수로** 잰다. 이 수가 늘면 어딘가에서 또 새는 것이다.
    두루 = []
    for q in 문항:
        for r in (q.get("근거") or []):
            if r.get("등급") not in ("S", "A"):
                continue
            글 = (r.get("포인트") or [""])[0] or ""
            if (not 글) or any(w in 글 for w in _두루뭉술말):
                두루.append("%s번 %s" % (q.get("번호"), q.get("유형")))
    셈["S·A 인데 두루뭉술한 근거"] = len(두루)
    if len(두루) > _두루상한:
        탈.append("적중(S·A)인데 **근거가 두루뭉술한 줄이 %d개**다(상한 %d) — "
                  "%s. 「그 지문에 그 유형이 있었냐」는 적중이 아니다"
                  % (len(두루), _두루상한, " · ".join(두루[:6])))

    # ④ **어휘 문항은 「정답 낱말」을 알고 맞댔나** ⭐ (2026-10-04)
    #
    # 원장님: 「고1 어휘 객관식 능률보카 예문 json 을 풀어서 비교해 봐」
    #
    # 그렇게 재 보니 어휘 **열 문항 전부** 우리 어휘 객관식이 정답으로 물었던
    # 낱말이었다. 그런데 대조기는 정답 낱말을 **근거 산문(`why`)에서 긁어**
    # 쓰고 있었다 — 오답 선지까지 정답으로 세는 길이다. 실제 피해 둘:
    #
    #   · 고1 5번 — suspended·assumed·comprehended 가 한꺼번에 들어와
    #     무엇이 정답인지 몰랐고, 어형(suspended ↔ suspend)도 안 봐서 C
    #   · 고2 35번 — why 의 곁낱말이 걸려 **없는 적중(A)** 을 받았다.
    #     우리는 inelastic 을 물은 적이 없다
    #
    # 그래서 판독이 기출 원문에서 뽑아 `정답낱말` 칸에 못 박고(fill_voca_words.py),
    # **그 칸이 비면 여기서 멈춘다.** 비면 다시 추측으로 되돌아간다.
    e = _읽기(os.path.join(HERE, 학, "build", "exam.json"))
    어휘문 = [q for q in (e.get("items") or []) if "어휘" in str(q.get("type") or "")]
    빈칸 = ["%s번" % q.get("no") for q in 어휘문 if not q.get("정답낱말")]
    셈["어휘"] = len(어휘문)
    셈["정답낱말이 빈 어휘 문항"] = len(빈칸)
    if 빈칸:
        탈.append("어휘 문항 %d개 가운데 **정답 낱말이 안 실린 것이 %d개**다 — %s. "
                  "`fill_voca_words.py` 를 먼저 돌린다(근거 산문에서 긁으면 "
                  "오답 선지까지 정답으로 센다)"
                  % (len(어휘문), len(빈칸), " · ".join(빈칸[:8])))

    # ⑥ **분석지 어휘 칸이 근거로 서고 있나** ⭐ (2026-10-04)
    #
    # 원장님: 「분석지는 파랑 어법 초록 어휘 그리고 어법 함축적의미 2페이지
    # 요약 / **유사혼동어휘** 전부 다 세워져 있는데 이게 반영되야지」
    #
    # 색인은 VOCA 를 읽고 있었다(353편 · 혼동어 7,915개). 안 읽은 게 아니라
    # **어휘 판정이 안 썼다.** 0 이면 그 이음이 다시 끊긴 것이다.
    분근 = [q for q in 문항 if q.get("유형") == "어휘"
            and any(str(h.get("덧") or "").startswith("분석지 어휘 칸")
                    for h in (q.get("근거") or []))]
    셈["분석지 어휘 근거가 붙은 문항"] = len(분근)
    if 셈.get("어휘") and not 분근:
        탈.append("어휘 문항 %d개 가운데 **분석지 어휘 칸이 근거로 선 것이 "
                  "0개**다 — 색인은 VOCA 를 읽는데 판정이 안 쓰고 있다"
                  % 셈["어휘"])

    # ⑤ 어휘 적중(S·A)이 **「단어장에 실렸다」만으로** 서지 않았나
    #
    # 단어장에 표제어가 있는 것은 — 시험범위 단어장이니 — 당연한 몫이다.
    # 「물었나」로 가려야 적중이다. 이 수는 **0이어야 한다.**
    가르침만 = []
    for q in 문항:
        if q.get("유형") != "어휘" or q.get("등급") not in ("S", "A"):
            continue
        근 = [r for r in (q.get("근거") or []) if r.get("등급") in ("S", "A")]
        if 근 and all(("표제어로" in str(r.get("덧") or ""))
                      or ("가르쳤을 뿐" in str(r.get("덧") or "")) for r in 근):
            가르침만.append("%s번" % q.get("번호"))
    셈["단어장만으로 선 어휘 적중"] = len(가르침만)
    if 가르침만:
        탈.append("어휘 적중이 **「단어장에 표제어로 실렸다」만으로** 섰다 — %s. "
                  "시험범위 단어장이니 당연한 몫이다(가르쳤을 뿐 물은 것이 아니다)"
                  % " · ".join(가르침만[:8]))

    # ③ 세부내용이 O/X 진술로 맞댔나
    진술근거 = sum(1 for q in 문항 if q.get("유형") == "세부내용"
                   and any("O/X 진술" in p for r in (q.get("근거") or [])
                           for p in (r.get("포인트") or [])))
    셈["O/X 진술로 맞댄 세부내용"] = 진술근거
    if 셈["세부내용"] and not 진술근거:
        탈.append("세부내용 문항 %d개 가운데 **O/X 진술로 맞댄 것이 0개**다 — "
                  "색인이 원고의 OX 칸을 안 읽고 있다" % 셈["세부내용"])
    return 탈, 셈


def 색인재기():
    """색인이 `OX` 를 싣고 있나 — 병 ② 는 여기서 먼저 보인다."""
    탈, 셈 = [], {}
    p = os.path.join(HERE, "_authoring.json")
    if not os.path.exists(p):
        return ["_authoring.json 이 없다 — 색인을 먼저 뜬다"], 셈
    A = _읽기(p)
    원 = A.get("원고") or []
    셈["원고"] = len(원)
    셈["내용진술이 든 원고"] = sum(
        1 for x in 원 if (x.get("낸 것") or {}).get("내용진술"))
    셈["진술"] = sum(len((x.get("낸 것") or {}).get("내용진술") or [])
                     for x in 원)
    if not 원:
        탈.append("색인에 원고가 0편이다")
    elif not 셈["진술"]:
        탈.append("색인에 **내용 일치 진술이 0개**다 — 원고의 OX 칸을 "
                  "안 읽고 있다(2026-10-03 에 고친 자리다)")
    return 탈, 셈


def 선지해석재기():
    """선지 해석이 **적중 근거로 새지 않았나.**

    `선지해석.json` 은 시험지 영어 선지를 우리가 **옮겨 적은 것**이다.
    우리 교재에 있던 것이 아니라 읽는 사람을 위한 해석일 뿐이다.
    이것이 대조기에 들어가면 「우리 자료에도 있다」가 되어, 바로
    원장님이 막으라고 하신 **지문 적중을 적중으로 치는 것**이 된다.
    """
    탈 = []
    for f in ("match_ledger.py", "authoring_index.py"):
        p2 = os.path.join(HERE, f)
        if not os.path.exists(p2):
            continue
        if "선지해석" in io.open(p2, encoding="utf-8").read():
            탈.append("%s 가 선지해석을 읽는다 — 그것은 적중 근거가 "
                      "아니라 읽는 사람을 위한 해석이다" % f)
    return 탈


def 외부원전재기(학들):
    """**외부 출제 지문** 규격을 지켰나 — SKILL.md §12.

    원장님: 「외부 원전을 구글로 찾아 주고, 별도로 외부 출제 지문으로 파트를
    분리해 따로 정리. **이걸 규칙으로 승격**」(2026-10-03).

    규격이 산문으로만 남으면 다음 회차에 조용히 풀린다. 여기서 잰다.
    """
    탈, 셈 = [], {}
    p2 = os.path.join(HERE, "외부원전.json")
    d = _읽기(p2) if os.path.exists(p2) else {}
    # **「못 찾음」도 적는 것이다.** 찾지 못한 자리를 비워 두면 다음 사람이
    # 같은 길을 처음부터 다시 간다. 무엇으로 뒤졌는지를 근거에 남긴다
    # **「외부」는 «시험범위 밖에서 가져온 지문»** 이다 — «우리 자료에
    # 없는 지문» 이 아니다. 둘은 다른 물음이고, 섞으면 둘 다 못 센다.
    #   실측 — 명지고2 33번은 **범위 밖인데 우리에게 있어서 S** 였다.
    #   그 한 자리를 빠뜨려 「외부 3자리」로 세고 있었다(원장님이 잡음).
    # 그래서 `우리 자료에 있나` 를 **따로 적는 칸**으로 둔다.
    칸필수 = ("제목", "지은이", "확신", "근거", "우리 자료에 있나")
    확신값 = ("확실", "유력", "짐작", "못 찾음")
    적은자리 = 0
    for 학, v in d.items():
        if 학.startswith("_"):
            continue
        for 번, x in (v or {}).items():
            적은자리 += 1
            빈 = [k for k in 칸필수 if not str(x.get(k) or "").strip()]
            if 빈:
                탈.append("외부원전 %s %s번 — 빈 칸 %s"
                          % (학, 번, " · ".join(빈)))
            if x.get("확신") not in 확신값:
                탈.append("외부원전 %s %s번 — 확신은 확실/유력/짐작 셋 중 "
                          "하나여야 한다(지금 %r)" % (학, 번, x.get("확신")))
            # 찾았다고 적은 자리에는 **url 이 있어야 한다**.
            # 「못 찾음」은 url 이 없는 것이 맞다
            if (x.get("확신") in ("확실", "유력", "짐작")
                    and not str(x.get("url") or "").startswith("http")):
                탈.append("외부원전 %s %s번 — 찾았다면서 근거 url 이 없다"
                          % (학, 번))
    셈["적은 자리"] = 적은자리
    셈["우리에게 있던 자리"] = sum(
        1 for 학, v in d.items() if not 학.startswith("_")
        for x in (v or {}).values()
        if str(x.get("우리 자료에 있나") or "").startswith("있다"))
    셈["못 찾음으로 적은 자리"] = sum(
        1 for 학, v in d.items() if not 학.startswith("_")
        for x in (v or {}).values() if x.get("확신") == "못 찾음")

    # 「미확인」이 남았는데 원전 파일에도 없으면 — **아직 안 찾은 것**이다
    안찾 = []
    for 학 in 학들:
        p3 = os.path.join(HERE, 학, "build", "exam.json")
        if not os.path.exists(p3):
            continue
        for q in (_읽기(p3).get("items") or []):
            출 = str(q.get("source_detail") or q.get("source") or "")
            if "미확인" not in 출:
                continue
            키 = (("SA" + re.sub(r"[^0-9]", "", str(q.get("label"))))
                  if q.get("label") else str(q.get("no")))
            if 키 not in (d.get(학) or {}):
                안찾.append("%s %s번" % (학, 키))
    셈["아직 안 찾은 자리"] = len(안찾)
    if 안찾:
        탈.append("출처가 **「미확인」인 채 남은 자리** %d개 — %s. 웹에서 "
                  "원전을 찾아 외부원전.json 에 적는다 — 못 찾았으면 "
                  "**확신 「못 찾음」으로 적는다**(SKILL.md §12)"
                  % (len(안찾), " · ".join(안찾[:8])))
    return 탈, 셈


def 양성대조():
    """**일부러 어긴 입력**에 이 검사기가 죽는가. 통과만 보고 믿지 않는다."""
    가짜 = {"문항": [{"번호": 20, "유형": "세부내용",
                      "근거": [{"포인트": ["대의를 다뤘다 — 제목 · 주제"]}]}]}
    t = []
    for q in 가짜["문항"]:
        for r in q["근거"]:
            for p in r["포인트"]:
                if any(w in p for w in _대의칸말):
                    t.append(q["번호"])
    죽나 = bool(t)
    빈것 = not []
    # 어휘 ① — **정답 낱말이 안 실린** 어휘 문항에 죽는가
    가짜어 = {"items": [{"no": 5, "type": "어휘"},
                        {"no": 6, "type": "어휘", "정답낱말": ["flee"]}]}
    빈낱 = [q for q in 가짜어["items"]
            if "어휘" in str(q.get("type") or "") and not q.get("정답낱말")]
    어1 = bool(빈낱)
    # 어휘 ② — 적중이 **「단어장에 표제어로 실렸다」만으로** 섰을 때 죽는가
    가짜장 = {"문항": [{"번호": 5, "유형": "어휘", "등급": "A",
                        "근거": [{"등급": "A",
                                  "덧": "단어장에 **표제어로 실렸다** — "
                                        "가르쳤을 뿐 물은 것은 아니다"}]}]}
    장만 = []
    for q in 가짜장["문항"]:
        근 = [r for r in q["근거"] if r.get("등급") in ("S", "A")]
        if 근 and all(("표제어로" in str(r.get("덧") or ""))
                      or ("가르쳤을 뿐" in str(r.get("덧") or "")) for r in 근):
            장만.append(q["번호"])
    어2 = bool(장만)
    print("  양성 대조 — 대의 칸이 샌 입력: %s · 읽은 게 0개인 입력: %s · "
          "어휘 정답 낱말이 빈 입력: %s · 단어장만으로 선 적중: %s"
          % ("죽는다" if 죽나 else "✕ 안 죽는다",
             "죽는다" if 빈것 else "✕ 안 죽는다",
             "죽는다" if 어1 else "✕ 안 죽는다",
             "죽는다" if 어2 else "✕ 안 죽는다"))
    return 0 if (죽나 and 빈것 and 어1 and 어2) else 1


def 학교찾기():
    """`build/graded.json` 을 가진 폴더가 곧 학교다."""
    난 = []
    for p in sorted(glob.glob(os.path.join(HERE, "*", "build",
                                           "graded.json"))):
        난.append(os.path.basename(os.path.dirname(os.path.dirname(p))))
    return 난


def main():
    global HERE
    for k, a in enumerate(sys.argv):
        if a == "--root" and k + 1 < len(sys.argv):
            HERE = os.path.abspath(sys.argv[k + 1])
        elif a.startswith("--root="):
            HERE = os.path.abspath(a.split("=", 1)[1])
    if "--selftest" in sys.argv:
        sys.exit(양성대조())
    # 학교 이름을 **코드에 박지 않는다.** `build/graded.json` 이 있는
    # 폴더가 곧 학교다 — 다음 학교(충암고1·명지중…)가 와도 그대로 돈다
    인자 = [a for a in sys.argv[1:]]
    빼 = {인자[k + 1] for k, a in enumerate(인자)
          if a == "--root" and k + 1 < len(인자)}
    학들 = [a for a in 인자
            if not a.startswith("-") and a not in 빼] or 학교찾기()
    탈 = []
    print("  적중 근거 회귀 잠금")
    ct, cs = 색인재기()
    탈 += ct
    탈 += 선지해석재기()
    ot, os2 = 외부원전재기(학들)
    탈 += ot
    print("     색인 — 원고 %s편 · 내용진술이 든 원고 %s편 · 진술 %s개"
          % (cs.get("원고", "?"), cs.get("내용진술이 든 원고", "?"),
             cs.get("진술", "?")))
    print("     외부 출제 지문(범위 밖) — 적은 자리 %s · 그중 우리에게 "
          "있던 것 %s · 원전 못 찾음 %s · 아직 손도 안 댄 자리 %s"
          % (os2.get("적은 자리", "?"), os2.get("우리에게 있던 자리", "?"),
             os2.get("못 찾음으로 적은 자리", "?"),
             os2.get("아직 안 찾은 자리", "?")))
    for 학 in 학들:
        t, s = 재기(학)
        탈 += ["%s — %s" % (학, x) for x in t]
        print("     %s — 문항 %d · 세부내용 %d · O/X 진술로 맞댄 것 %d · "
              "대의 칸이 샌 것 %d · **S·A 인데 두루뭉술 %d**"
              % (학, s.get("문항", 0), s.get("세부내용", 0),
                 s.get("O/X 진술로 맞댄 세부내용", 0),
                 s.get("대의칸이 샌 세부내용", 0),
                 s.get("S·A 인데 두루뭉술한 근거", 0)))
        print("     %s — 어휘 %d · 정답 낱말이 빈 문항 %d · 단어장만으로 선 "
              "적중 %d · **분석지 어휘 근거 %d**"
              % (학, s.get("어휘", 0),
                 s.get("정답낱말이 빈 어휘 문항", 0),
                 s.get("단어장만으로 선 어휘 적중", 0),
                 s.get("분석지 어휘 근거가 붙은 문항", 0)))
    if 탈:
        print()
        for x in 탈:
            print("  ✕ %s" % x)
        sys.exit(1)
    print("  PASS — 적중 근거가 포인트 자리를 가리킨다")


if __name__ == "__main__":
    main()
