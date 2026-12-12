#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""이전 회차 report.json 들 → exam.json 의 history (누적 데이터). 회차별 추이 그림이 읽는다.

    python history_add.py exam.json <이전 회차 report.json> [<그 다음 회차 report.json> ...]

옛 것부터 적는다. 이번 회차는 적지 않는다 — 그림이 이번 회차를 문항에서 직접 세어 맨 끝에 붙인다.
한 줄의 꼴은 charts.history_row 하나가 정한다: {"label", "total", "upper", "types"}.
둘 이상이어야 추이가 선다. 하나만 주면 막는다(점 두 개로는 추이라 부르지 않는다).
"""

import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import charts                      # noqa: E402


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 3:
        raise SystemExit(__doc__ + "\n이전 회차가 둘 이상 필요합니다 (지금 %d)." % max(len(args) - 1, 0))
    exam_path, prev = args[0], args[1:]
    try:
        exam = json.load(io.open(exam_path, encoding="utf-8"))
        rows = []
        for p in prev:
            report = json.load(io.open(p, encoding="utf-8"))
            if not report.get("items"):
                raise SystemExit("items 가 없습니다 — report.json 이 맞나요: %s" % p)
            rows.append(charts.history_row(report))
    except (OSError, ValueError) as e:
        raise SystemExit("읽지 못했습니다: %s" % e)
    except charts.ChartError as e:
        raise SystemExit(str(e))
    labels = [r["label"] for r in rows]
    if len(set(labels)) != len(labels) or not all(labels):
        raise SystemExit("회차 이름(meta.term)이 비었거나 겹칩니다: %s" % " · ".join(labels))
    exam["history"] = rows
    io.open(exam_path, "w", encoding="utf-8", newline="\n").write(json.dumps(exam, ensure_ascii=False, indent=2) + "\n")
    for r in rows:
        print("  %s — %s점 중 상·중상 %s점 · 유형 %d" % (r["label"], charts.num(r["total"]), charts.num(r["upper"]), len(r["types"])))
    print("history ok (%d회차)" % len(rows))


if __name__ == "__main__":
    main()
