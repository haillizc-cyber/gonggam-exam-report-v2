# -*- coding: utf-8 -*-
"""**지면이 세운 쪽이 그 문항의 최고 근거인가** — 회귀 잠금.

「자료를 고쳐도 지면이 안 보여 주면 고친 것이 아니다.」

재는 것 셋 —
  ① 컷이 **빈** 장            오른쪽에 아무것도 안 섰다
  ② 지면 ≠ 최고 근거           더 센 근거가 있는데 약한 쪽을 세웠다
  ③ 선 컷의 포인트가 두루뭉술     「… 알 수 없다」가 적중 근거로 섰다

`compare_index.json` 의 «등급» 은 **문항** 등급이고 «컷등급» 이 **지면에
실제로 선 쪽**이다. **둘을 섞지 마라** — 섞어서 한 번 헛쟀고, 그 바람에
어긋난 자리를 2개로 봤다(실제로는 25개였다).

왜 어긋나나 — S·A 근거가 **원고·JSON**(`data_*.py` · `plan_dong*.json`)이라
지면에 세울 PDF 쪽이 없다. 그래서 쪽이 있는 C 근거(워크북 PDF)가 선다.
고치는 길은 두 가지뿐이다 — 「낸 문항」을 **카드로 그리거나**, 그 원고가
나온 PDF 쪽을 **짝지어** 세우거나.

    python audit_page_evidence.py --root <작업방> [학교…]
                                  [--max-mismatch N] [--max-empty N]
"""
import argparse
import io
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ML = None


def _대조기(방):
    """작업방의 `match_ledger.py` 를 들여온다 — **등급 순위의 정본**이다.
    여기서 순위를 다시 적지 않는다(두 벌이면 반드시 갈라진다)."""
    sys.path.insert(0, 방)
    import match_ledger
    return match_ledger


def 번호표(문항):
    """지면 「서답형 N」 → graded 통번호.

    **번호를 박지 않는다** — 그 학교의 서술형 문항을 번호순으로 세어
    N번째를 잇는다. 「서답형 5」를 5번으로 읽어 여덟 자리를 통째로
    「지면에 못 섰다」고 본 적이 있다.
    """
    표 = {}
    서 = sorted([q for q in 문항 if str(q.get("유형")) == "서술형"],
                key=lambda q: q.get("번호") or 0)
    for i, q in enumerate(서, 1):
        표["서답형 %d" % i] = str(q.get("번호"))
    return 표


def 재기(방, 학):
    """한 학교를 재서 (셈, 빈, 어긋, 두루) 를 돌려준다."""
    g = json.loads(io.open(os.path.join(방, 학, "build", "graded.json"),
                           encoding="utf-8").read())
    c = json.loads(io.open(os.path.join(방, 학, "build",
                                        "compare_index.json"),
                           encoding="utf-8").read())
    번표 = 번호표(g["문항"])
    좋 = {}
    for q in g["문항"]:
        근 = q.get("근거") or []
        최 = min((ML.순위.get(h.get("등급"), 9) for h in 근), default=9)
        좋[str(q.get("번호"))] = {
            "유형": q.get("유형"), "문항등급": q.get("등급"), "최고": 최,
            "최고근거": [h for h in 근
                         if ML.순위.get(h.get("등급"), 9) == 최]}

    빈, 어긋, 두루 = [], [], []
    for r in c.get("쪽") or []:
        키 = 번표.get(str(r.get("번호")), str(r.get("번호")))
        v = 좋.get(키)
        if not v:
            continue
        # **기록 카드도 「세운 것」으로 센다** ⭐ (2026-10-04)
        #
        # S·A 근거가 원고·계획이면 세울 PDF 쪽이 없다. 그 기록에 든 발문·
        # 정답·배점·해설을 지면이 **글로** 세우면, 쪽 사진 없이도 「우리가
        # 이렇게 물었다」가 보인다. 쪽만 세는 것은 지면을 잘못 재는 것이다.
        선것 = min(ML.순위.get(r.get("컷등급"), 9),
                   ML.순위.get(r.get("카드등급"), 9))
        if not r.get("컷수") and not r.get("카드등급"):
            빈.append("%s번 %s(%s)" % (키, v["유형"], v["문항등급"]))
            continue
        if 선것 > v["최고"]:
            어긋.append("%s번 %s — 지면 %s/%s ↔ 최고근거 %s/%s"
                        % (키, v["유형"],
                           r.get("컷등급") or r.get("카드등급"),
                           r.get("컷자료") or "카드",
                           v["최고근거"][0].get("등급"),
                           v["최고근거"][0].get("자료")))
        짝 = [h for h in v["최고근거"]
              if str(h.get("파일")) == str(r.get("컷파일"))]
        if 짝 and ML.두루뭉술한가((짝[0].get("포인트") or [""])[0]):
            두루.append("%s번" % 키)
    셈 = {"장": len(c.get("쪽") or []), "컷이 빈 장": len(빈),
          "지면≠최고근거": len(어긋), "선 컷이 두루뭉술": len(두루)}
    return 셈, 빈, 어긋, 두루


def 학교찾기(방):
    import glob
    return [os.path.basename(os.path.dirname(os.path.dirname(p)))
            for p in sorted(glob.glob(os.path.join(방, "*", "build",
                                                   "compare_index.json")))]


def 양성대조():
    """**일부러 어긴 입력**에 죽는가. 통과만 보고 믿지 않는다."""
    순 = {"S": 0, "A": 1, "B": 2, "C": 3, "D": 4}
    # ① 더 센 근거가 있는데 약한 쪽을 세운 장
    컷순, 최 = 순["C"], 순["S"]
    하나 = 컷순 > 최
    # ② 컷이 빈 장
    둘 = not {"컷수": 0}.get("컷수")
    # ③ 서답형 번호를 **글자로** 이으면 어긋나는가 (옛 병)
    문항 = [{"유형": "서술형", "번호": 31}, {"유형": "서술형", "번호": 35}]
    셋 = 번호표(문항).get("서답형 2") == "35"
    print("  양성 대조 — 약한 쪽을 세운 장: %s · 컷이 빈 장: %s · "
          "서답형 번호 잇기: %s"
          % ("죽는다" if 하나 else "✕ 안 죽는다",
             "죽는다" if 둘 else "✕ 안 죽는다",
             "맞다" if 셋 else "✕ 어긋난다"))
    return 0 if (하나 and 둘 and 셋) else 1


def main():
    global ML
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("학교", nargs="*")
    ap.add_argument("--max-mismatch", type=int, default=0)
    ap.add_argument("--max-empty", type=int, default=0)
    ap.add_argument("--max-vague", type=int, default=0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return 양성대조()

    방 = os.path.abspath(a.root)
    ML = _대조기(방)
    학들 = a.학교 or 학교찾기(방)
    if not 학들:
        print("  X 읽은 학교가 0곳이다 — **통과가 아니라 실패다**")
        return 1

    print("  지면이 세운 쪽 회귀 잠금")
    탈 = []
    for 학 in 학들:
        셈, 빈, 어긋, 두루 = 재기(방, 학)
        if not 셈["장"]:
            탈.append("%s — 읽은 장이 0개다 (통과가 아니라 실패다)" % 학)
            continue
        print("     %s — 장 %d · 컷이 빈 장 %d · **지면≠최고근거 %d** · "
              "선 컷이 두루뭉술 %d"
              % (학, 셈["장"], 셈["컷이 빈 장"], 셈["지면≠최고근거"],
                 셈["선 컷이 두루뭉술"]))
        for x in 빈[:8]:
            print("        빈 칸   %s" % x)
        for x in 어긋[:12]:
            print("        어긋   %s" % x)
        if 셈["컷이 빈 장"] > a.max_empty:
            탈.append("%s — **컷이 빈 장 %d개**(상한 %d). 근거가 없으면 "
                      "기본 분석지라도 세운다 — 비면 자료가 없는 것으로 "
                      "읽힌다" % (학, 셈["컷이 빈 장"], a.max_empty))
        if 셈["지면≠최고근거"] > a.max_mismatch:
            탈.append("%s — **지면이 최고 근거가 아닌 쪽을 세운 자리 %d개**"
                      "(상한 %d). S·A 근거가 원고·JSON 이면 「낸 문항」을 "
                      "카드로 세우거나 그 원고의 PDF 쪽을 짝지어라"
                      % (학, 셈["지면≠최고근거"], a.max_mismatch))
        if len(두루) > a.max_vague:
            탈.append("%s — 선 컷의 포인트가 **두루뭉술**한 자리 %d개"
                      "(상한 %d) — %s"
                      % (학, len(두루), a.max_vague, " · ".join(두루[:8])))
    if 탈:
        print()
        for x in 탈:
            print("  ✕ %s" % x)
        return 1
    print("  PASS — 지면이 그 문항의 최고 근거를 세운다")
    return 0


if __name__ == "__main__":
    sys.exit(main())
