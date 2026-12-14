# -*- coding: utf-8 -*-
"""리포트에 들어가는 그림(그래프·다이어그램)을 report.json 에서 그린다.

자리(slot)마다 꼴(variant)을 고른다. 고른 값은 report.json 의 design.charts 에 있고,
없으면 DEFAULTS 를 쓴다. 숫자는 전부 여기서 센다 — 문항(items)이 정본이다.

색은 값으로 적지 않는다. 테마의 --primary · --accent · --ink · --muted 만 쓰므로
테마 파일을 고치지 않아도 어느 테마에서나 선다. 조각마다 글자를 직접 달아
흑백 복사에서도 읽힌다.
"""
import html as _html
import math

DIFFS = ("상", "중상", "중", "중하", "하")

# 자리 → 고를 수 있는 꼴. 맨 앞이 ver1 꼴(판형에 원래 있던 것)이다.
SLOTS = {
    "cover": ("classic", "swiss", "editorial"),
    "overview": ("cards", "bento"),
    "tags": ("none", "chips"),
    "difficulty": ("boxes", "stack", "columns"),
    "types": ("bars", "donut", "radar", "waffle"),
    "trend": ("none", "spark", "line"),
    "gauge": ("none", "ring", "bar"),
    "cross": ("none", "heatmap", "dots"),
    "flow": ("none", "line", "strip"),
    "steps": ("list", "indicator"),
    "source": ("bars", "stack", "treemap"),
    "plan": ("table", "timeline", "steps", "stamps"),
}
# trend 는 누적 데이터(history)가 있어야 그려서 기본은 끈다. gauge 는 누적 막대의 꺾쇠와 같은 말이라 끈다.
DEFAULTS = {"cover": "swiss", "overview": "bento", "tags": "chips", "steps": "indicator", "trend": "none",
            "difficulty": "stack", "types": "donut", "gauge": "none", "cross": "heatmap", "flow": "line",
            "source": "stack", "plan": "timeline"}
LEGACY = {k: v[0] for k, v in SLOTS.items()}
SLOT_NAMES = {"cover": "표지", "overview": "시험 개요", "tags": "평가 태그", "steps": "킬러 문항 푸는 순서",
              "trend": "회차별 추이", "difficulty": "난이도", "types": "유형", "gauge": "상위 난도 비중", "flow": "문항 순서별 난이도",
              "cross": "유형 × 난이도",
              "source": "출처", "plan": "학습 계획"}
SLOT_ASK = {"cover": "첫 장을 어떤 얼굴로 낼까요?", "overview": "숫자 넷을 어떻게 놓을까요?",
            "tags": "이 시험을 낱말 몇 개로 말하면?", "steps": "푸는 순서를 어떻게 보일까요?",
            "trend": "지난 회차와 견주면 어떻게 달라졌나요? (이전 회차 둘 이상 필요)",
            "difficulty": "어려운 문제가 몇 점어치였나요?", "types": "어떤 유형에 점수가 몰렸나요?",
            "gauge": "어려운 문제가 전체의 몇 %였나요?", "flow": "어려운 문제가 시험지 어디에 놓였나요?",
            "cross": "어려운 문제는 어느 유형에 있었나요?", "source": "어디서 출제됐나요?",
            "plan": "이제 무엇을 하면 되나요?"}
VARIANT_NAMES = {"classic": "색 면 표지", "swiss": "스위스", "editorial": "에디토리얼", "cards": "숫자 카드",
                 "bento": "벤토 격자", "chips": "태그", "list": "카드 목록", "indicator": "스텝 인디케이터",
                 "spark": "스파크라인", "stamps": "도장판", "boxes": "숫자 상자", "stack": "누적 막대", "columns": "세로 막대",
                 "bars": "가로 막대", "donut": "도넛", "radar": "레이다", "waffle": "와플", "none": "넣지 않음",
                 "ring": "진행 고리", "bar": "진행 막대", "line": "선 그래프", "strip": "띠 그림",
                 "heatmap": "히트맵", "dots": "점 그림", "treemap": "트리맵",
                 "table": "표", "timeline": "타임라인", "steps": "스텝 카드"}


class ChartError(Exception):
    pass


def choices(data):
    """design.charts 를 읽어 자리마다 꼴 하나를 돌려준다. 모르는 이름은 막는다."""
    given = ((data.get("design") or {}).get("charts")) or {}
    if not isinstance(given, dict):
        raise ChartError("design.charts 는 {자리: 꼴} 이어야 합니다: %r" % (given,))
    out = dict(DEFAULTS)
    for slot, variant in given.items():
        if slot not in SLOTS:
            raise ChartError("그런 그림 자리가 없습니다: %s (있는 것: %s)" % (slot, " · ".join(SLOTS)))
        if variant not in SLOTS[slot]:
            raise ChartError("«%s» 자리에 그런 꼴이 없습니다: %s (있는 것: %s)"
                             % (slot, variant, " · ".join(SLOTS[slot])))
        out[slot] = variant
    return out


# ------------------------------------------------------------------ 셈
def num(v):
    f = float(v or 0)
    return str(int(f)) if f == int(f) else ("%.1f" % f)


def diff_rows(data):
    """[(라벨, 문항 수, 배점)] 다섯 줄. 문항에서 직접 센다."""
    acc = {d: [0, 0.0] for d in DIFFS}
    for it in data.get("items") or []:
        d = it.get("difficulty")
        if d in acc:
            acc[d][0] += 1
            acc[d][1] += float(it.get("points") or 0)
    return [(d, acc[d][0], acc[d][1]) for d in DIFFS]


def type_rows(data):
    rows = [(str(r.get("name")), int(r.get("count") or 0), float(r.get("points") or 0))
            for r in data.get("types") or []]
    if len(rows) < 2:                       # 요약본은 types 를 상위 3으로 잘라 온다 — 문항에서 다시 센다
        rows = []
    items = data.get("items") or []
    if items:
        acc, order = {}, []
        for it in items:
            t = str(it.get("type"))
            if t not in acc:
                acc[t] = [0, 0.0]
                order.append(t)
            acc[t][0] += 1
            acc[t][1] += float(it.get("points") or 0)
        rows = [(t, acc[t][0], acc[t][1]) for t in order]
    return sorted(rows, key=lambda r: -r[2])


def cross_rows(data):
    """[(유형, [난이도별 문항 수 5])] — 어려운 유형이 위로 오게 놓는다."""
    acc = {}
    for it in data.get("items") or []:
        t, d = str(it.get("type")), it.get("difficulty")
        if d not in DIFFS:
            continue
        acc.setdefault(t, [0] * 5)[DIFFS.index(d)] += 1
    def mean(row):
        return sum(i * v for i, v in enumerate(row)) / float(sum(row) or 1)
    return sorted(acc.items(), key=lambda kv: (mean(kv[1]), -sum(kv[1])))


def source_rows(data):
    return [(str(r.get("name")), int(r.get("count") or 0), float(r.get("points") or 0))
            for r in data.get("chapters") or []]


# ------------------------------------------------------------------ 그리기 도구
def esc(s):
    return _html.escape(str(s), quote=True)


def text(x, y, s, size, weight=400, cls="cd", anchor="middle"):
    return ('<text x="%.1f" y="%.1f" font-size="%s" font-weight="%d" class="%s" text-anchor="%s">%s</text>'
            % (x, y, size, weight, cls, anchor, esc(s)))


def rect(x, y, w, h, cls, rx=0):
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" class="%s"/>' % (x, y, max(w, 0), max(h, 0), rx, cls)


def width_of(s, size):
    """글자 폭 어림 — 한글 1em, 그 밖 0.56em. 라벨이 칸에 들어가는지 볼 때만 쓴다."""
    return sum(size if ord(c) > 0x2E7F else size * 0.56 for c in str(s))


def svg(slot, variant, n, w, h, body, label):
    return ('<svg class="chart" data-chart="%s:%s" data-n="%d" viewBox="0 0 %d %d" role="img" aria-label="%s">%s</svg>'
            % (slot, variant, n, w, h, esc(label), body))


def shade(i):
    return "cf%d" % (min(i, 4) + 1)


def ink(i):
    return "ci" if i < 3 else "cd"


# ------------------------------------------------------------------ 난이도
def difficulty_stack(data, size):
    rows = diff_rows(data)
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("난이도 누적 막대를 그릴 배점이 없습니다 (items 가 비었습니다)")
    # l = 상세본 전폭 · s = 요약본 넓은 칸 · x = 요약본 좁은 칸
    W, bh, top, fs, fb = {"l": (720, 50, 26, 13, 21), "s": (330, 36, 20, 10.5, 16),
                          "x": (204, 46, 20, 10.5, 16)}[size]
    o, x = "", 0.0
    for i, (lab, c, p) in enumerate(rows):
        w = W * p / total
        if p <= 0:
            continue
        o += rect(x, top, w - 2, bh, shade(i))
        cx = x + (w - 2) / 2
        if w >= width_of(num(p), fb) + 6:
            o += text(cx, top + bh / 2 + fb * 0.36, num(p), fb, 900, ink(i))
        o += text(cx, top + bh + fs + 5, lab, fs, 700)
        cnt = "%d문항" % c
        o += text(cx, top - 7, cnt if w >= width_of(cnt, fs) + 4 else str(c), fs, 400, "cm")
        x += w
    upper = rows[0][2] + rows[1][2]
    H = top + bh + fs + 12
    if 0 < upper < total:
        y = H + 2
        wx = W * upper / total - 2
        o += '<path d="M1 %.1f v7 H%.1f v-7" class="cs" stroke-width="2"/>' % (y, wx, )
        o += text(0, y + 9 + fs + 6, "상·중상 %s점 / 전체 %s점" % (num(upper), num(total)), fs + 1, 700, "ca", "start")
        H = y + 9 + fs + 12
    return svg("difficulty", "stack", sum(1 for r in rows if r[2] > 0), W, int(H), o, "난이도별 배점 누적 막대")


def difficulty_columns(data, size):
    rows = diff_rows(data)
    top = max(c for _, c, _ in rows)
    if top <= 0:
        raise ChartError("난이도 세로 막대를 그릴 문항이 없습니다")
    W, H, fs = {"l": (720, 190, 13), "s": (330, 128, 10.5), "x": (204, 124, 9.5)}[size]
    base, room = H - fs - 12, H - fs - 12 - fs - 12
    step, bw = W / 5.0, W / 5.0 * 0.46
    o = '<line x1="0" y1="%d" x2="%d" y2="%d" class="cl" stroke-width="1.5"/>' % (base, W, base)
    for i, (lab, c, p) in enumerate(rows):
        h = room * c / float(top)
        x = step * i + (step - bw) / 2
        o += rect(x, base - h, bw, h, shade(i))
        o += text(x + bw / 2, base - h - 6, "%d문항" % c, fs + 1, 900)
        o += text(x + bw / 2, base + fs + 5, "%s · %s점" % (lab, num(p)) if size == "l" else lab, fs, 700)
    return svg("difficulty", "columns", 5, W, H, o, "난이도별 문항 수 세로 막대")


# ------------------------------------------------------------------ 유형
def types_donut(data, size):
    rows = type_rows(data)
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("유형 도넛을 그릴 배점이 없습니다")
    rest = []
    if len(rows) > 5:
        rest = rows[4:]
        rows = rows[:4] + [("그 밖", sum(r[1] for r in rest), sum(r[2] for r in rest))]
    big = size == "l"
    W, H = (720, 230) if big else (330, 150)
    fs = 14 if big else 10.5
    r = H * 0.31
    sw = r * 0.66
    cx, cy = r + sw / 2 + 4, H / 2.0
    circ = 2 * math.pi * r
    o = '<g transform="translate(%.1f %.1f) rotate(-90)" fill="none" stroke-width="%.1f">' % (cx, cy, sw)
    acc = 0.0
    for i, (_, _, p) in enumerate(rows):
        seg = circ * p / total
        o += ('<circle r="%.1f" class="%s" stroke-dasharray="%.2f %.2f" stroke-dashoffset="%.2f"/>'
              % (r, "cs%d" % (min(i, 4) + 1), max(seg - 1.6, 0.1), circ, -acc))
        acc += seg
    o += "</g>"
    o += text(cx, cy + fs * 0.2, "%s점" % num(total), fs + 5, 900)
    o += text(cx, cy + fs * 1.35, "%d문항" % sum(c for _, c, _ in rows), fs - 1, 400, "cm")
    lx = cx + r + sw / 2 + (30 if big else 14)
    gap = (H - 16) / float(len(rows) + (1 if rest else 0))
    gap = min(gap, fs * 2.5)
    y = (H - gap * (len(rows) + (1 if rest else 0))) / 2 + gap * 0.5
    for i, (name, c, p) in enumerate(rows):
        o += rect(lx, y - fs * 0.62, fs, fs, shade(i) + " cb")
        o += text(lx + fs + 8, y + fs * 0.3, name, fs + 1, 700, "cd", "start")
        o += text(W, y + fs * 0.3, "%s점 · %d문항" % (num(p), c), fs, 400, "cm", "end")
        y += gap
    if rest:
        note = "그 밖 = " + " · ".join(n for n, _, _ in rest)
        room = W - lx
        while width_of(note, fs - 1) > room and " · " in note:
            note = note.rsplit(" · ", 1)[0] + " 외"
            if note.endswith(" 외 외"):
                note = note[:-2]
        o += text(lx, y + fs * 0.3, note, fs - 1, 400, "cm", "start")
    return svg("types", "donut", len(rows), W, H, o, "유형별 배점 비중 도넛")


# ------------------------------------------------------------------ 유형 × 난이도
def _cross(data, size, variant):
    rows = cross_rows(data)
    if not rows:
        raise ChartError("유형 × 난이도를 그릴 문항이 없습니다")
    big = size == "l"
    W = 720 if big else 330
    fs = 13 if big else 10
    lab = max(width_of(n, fs + 1) for n, _ in rows) + 12
    ch = 30 if big else 20
    cw = (W - lab) / 5.0
    top = fs + 10
    peak = max(max(r) for _, r in rows)
    o = ""
    for j, d in enumerate(DIFFS):
        o += text(lab + cw * j + cw / 2, fs, d, fs, 700, "cm")
    for i, (name, row) in enumerate(rows):
        y = top + i * (ch + 3)
        o += text(lab - 10, y + ch / 2 + fs * 0.36, name, fs + 1, 700, "cd", "end")
        for j, v in enumerate(row):
            x = lab + cw * j
            if variant == "heatmap":
                level = 0 if v == 0 else int(math.ceil(3.0 * v / peak))
                o += rect(x, y, cw - 3, ch, ("ce", "cf4", "cf3", "cf1")[level])
                if v:
                    o += text(x + (cw - 3) / 2, y + ch / 2 + fs * 0.4, v, fs + 2, 900, "ci" if level == 3 else "cd")
            else:
                o += rect(x, y, cw - 3, ch, "ce")
                if v:
                    rr = ch * 0.16 + ch * 0.3 * v / peak
                    o += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="cf1"/>' % (x + (cw - 3) / 2 - fs, y + ch / 2, rr)
                    o += text(x + (cw - 3) / 2 + fs * 0.9, y + ch / 2 + fs * 0.38, v, fs + 1, 900)
    H = top + len(rows) * (ch + 3)
    return svg("cross", variant, sum(sum(r) for _, r in rows), W, int(H), o, "유형과 난이도로 본 문항 수")


def cross_heatmap(data, size):
    return _cross(data, size, "heatmap")


def cross_dots(data, size):
    return _cross(data, size, "dots")


# ------------------------------------------------------------------ 출처
def source_stack(data, size):
    rows = source_rows(data)
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("출처 누적 막대를 그릴 배점이 없습니다 (chapters 가 비었습니다)")
    big = size == "l"
    W, bh = (720, 50) if big else (330, 36)
    fs, fb = (13, 20) if big else (10.5, 15)
    o, x = "", 0.0
    for i, (name, c, p) in enumerate(rows):
        w = W * p / total
        o += rect(x, 0, w - 2, bh, shade(i))
        if w >= width_of(num(p), fb) + 6:
            o += text(x + (w - 2) / 2, bh / 2 + fb * 0.36, num(p), fb, 900, ink(i))
        x += w
    lx, ly = 0.0, bh + fs + 12
    for i, (name, c, p) in enumerate(rows):
        label = "%s %s점" % (name, num(p))
        need = fs + 6 + width_of(label, fs) + 18
        if lx + need > W and lx > 0:
            lx, ly = 0.0, ly + fs + 9
        o += rect(lx, ly - fs * 0.82, fs, fs, shade(i) + " cb")
        o += text(lx + fs + 6, ly, label, fs, 700, "cd", "start")
        lx += need
    return svg("source", "stack", len(rows), W, int(ly + 8), o, "출처별 배점 누적 막대")


def source_treemap(data, size):
    rows = sorted(source_rows(data), key=lambda r: -r[2])
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("출처 트리맵을 그릴 배점이 없습니다 (chapters 가 비었습니다)")
    big = size == "l"
    W, H = (720, 200) if big else (330, 130)
    fs = 13 if big else 10
    left, acc = [], 0.0
    for r in rows:
        if acc / total >= 0.62 and left:
            break
        left.append(r)
        acc += r[2]
    right = rows[len(left):]
    lw = W * acc / total if right else W
    o, x = "", 0.0

    def cell(x, y, w, h, i, name, p):
        out = rect(x, y, w - 2, h - 2, shade(i))
        cx, cy = x + (w - 2) / 2, y + (h - 2) / 2
        if h >= fs * 2.7 and width_of(name, fs) + 6 <= w:
            out += text(cx, cy - 2, name, fs, 700, ink(i)) + text(cx, cy + fs + 5, "%s점" % num(p), fs + 3, 900, ink(i))
        elif h >= fs + 4 and width_of("%s %s" % (name, num(p)), fs) + 6 <= w:
            out += text(cx, cy + fs * 0.36, "%s %s" % (name, num(p)), fs, 700, ink(i))
        elif h >= fs + 2:
            out += text(cx, cy + fs * 0.36, num(p), fs, 900, ink(i))
        return out

    for i, (name, c, p) in enumerate(left):
        w = lw * p / acc
        o += cell(x, 0, w, H, i, name, p)
        x += w
    y, rest = 0.0, total - acc
    for k, (name, c, p) in enumerate(right):
        h = H * p / rest
        o += cell(lw, y, W - lw + 2, h, len(left) + k, name, p)
        y += h
    return svg("source", "treemap", len(rows), W, H, o, "출처별 배점 트리맵")


# ------------------------------------------------------------------ 학습 계획 (글이 길어 HTML 로 짠다)
def _plan(data, variant):
    plan = [p for p in (data.get("study_plan") or []) if isinstance(p, dict)]
    if not plan:
        raise ChartError("학습 계획 그림을 그릴 study_plan 이 없습니다")
    cells = ""
    for i, p in enumerate(plan):
        head = '<i class="pn">%d</i>' % (i + 1) if variant == "steps" else ""
        if variant == "stamps":
            head = '<i class="pst">확인</i>'

        cells += ('<div class="pl-i">%s<small>%s</small><strong>%s</strong><p>%s</p></div>'
                  % (head, esc(p.get("week", "")), esc(p.get("focus", "")), esc(p.get("todo", ""))))
    return ('<div class="chart-plan pl-%s" data-chart="plan:%s" data-n="%d" style="--n:%d">%s</div>'
            % (variant, variant, len(plan), len(plan), cells))


def plan_stamps(data, size):
    return _plan(data, "stamps")


def plan_timeline(data, size):
    return _plan(data, "timeline")


def plan_steps(data, size):
    return _plan(data, "steps")


# ------------------------------------------------------------------ 유형 — 레이다 · 와플
def types_radar(data, size):
    rows = type_rows(data)[:8]
    if len(rows) < 3:
        raise ChartError("레이다는 유형이 셋 이상이어야 그립니다 (지금 %d) — 도넛이나 막대를 고르세요" % len(rows))
    big = size == "l"
    W, H = (720, 300) if big else (330, 190)
    fs = 13 if big else 10
    cx, cy, R = W / 2.0, H / 2.0 + 2, H / 2.0 - fs * 2.6
    peak = max(p for _, _, p in rows) or 1.0
    n = len(rows)

    def at(i, k):
        a = -math.pi / 2 + 2 * math.pi * i / n
        return cx + R * k * math.cos(a), cy + R * k * math.sin(a)

    o = ""
    for k in (1 / 3.0, 2 / 3.0, 1.0):
        o += '<polygon points="%s" class="cg"/>' % " ".join("%.1f,%.1f" % at(i, k) for i in range(n))
    for i in range(n):
        o += '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="cg"/>' % ((cx, cy) + at(i, 1))
    o += '<polygon points="%s" class="cp"/>' % " ".join("%.1f,%.1f" % at(i, rows[i][2] / peak) for i in range(n))
    for i, (name, c, p) in enumerate(rows):
        x, y = at(i, rows[i][2] / peak)
        o += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="cf1"/>' % (x, y, 4 if big else 3)
        lx, ly = at(i, 1.0)
        anchor = "middle" if abs(lx - cx) < 6 else ("start" if lx > cx else "end")
        lx += 0 if anchor == "middle" else (8 if lx > cx else -8)
        ly += -fs * 1.5 if ly < cy - R * 0.9 else (fs * 1.1 if ly > cy + R * 0.5 else 0)
        o += text(lx, ly, name, fs + 1, 700, "cd", anchor)
        o += text(lx, ly + fs + 3, "%s점 · %d문항" % (num(p), c), fs, 400, "cm", anchor)
    return svg("types", "radar", n, W, H, o, "유형별 배점 레이다")


def types_waffle(data, size):
    rows = type_rows(data)
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("유형 와플을 그릴 배점이 없습니다")
    if len(rows) > 5:
        rest = rows[4:]
        rows = rows[:4] + [("그 밖", sum(r[1] for r in rest), sum(r[2] for r in rest))]
    # 100칸을 배점 비로 나눈다 — 내림한 뒤 나머지가 큰 순으로 한 칸씩 (합이 꼭 100)
    exact = [100.0 * p / total for _, _, p in rows]
    cells = [int(e) for e in exact]
    for i in sorted(range(len(rows)), key=lambda i: exact[i] - cells[i], reverse=True)[:100 - sum(cells)]:
        cells[i] += 1
    big = size == "l"
    W, H = (720, 230) if big else (330, 150)
    fs = 14 if big else 10.5
    c = (H - 8) / 10.0
    owner = [i for i, k in enumerate(cells) for _ in range(k)]
    o = ""
    for k, i in enumerate(owner):
        o += rect((k // 10) * c, 4 + (k % 10) * c, c - 2.5, c - 2.5, shade(i) + " cb", 2)
    lx = c * 10 + (30 if big else 14)
    gap = min((H - 16) / float(len(rows)), fs * 2.5)
    y = (H - gap * len(rows)) / 2 + gap * 0.5
    for i, (name, cnt, p) in enumerate(rows):
        o += rect(lx, y - fs * 0.62, fs, fs, shade(i) + " cb")
        o += text(lx + fs + 8, y + fs * 0.3, name, fs + 1, 700, "cd", "start")
        o += text(W, y + fs * 0.3, "%d칸 · %s점" % (cells[i], num(p)), fs, 400, "cm", "end")
        y += gap
    return svg("types", "waffle", len(owner), W, H, o, "유형별 배점 와플 — 한 칸이 1퍼센트")


# ------------------------------------------------------------------ 상위 난도 비중
def upper_share(data):
    rows = diff_rows(data)
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("상위 난도 비중을 그릴 배점이 없습니다")
    upper = rows[0][2] + rows[1][2]
    return upper, total, rows[0][1] + rows[1][1], sum(c for _, c, _ in rows), int(round(100.0 * upper / total))


def gauge_ring(data, size):
    upper, total, uc, tc, pct = upper_share(data)
    W, H, fs = 720, 150, 14
    r, sw = 52, 20
    cx, cy = r + sw / 2 + 4, H / 2.0
    circ = 2 * math.pi * r
    o = '<g transform="translate(%.1f %.1f) rotate(-90)" fill="none" stroke-width="%d">' % (cx, cy, sw)
    o += '<circle r="%d" class="cs5"/>' % r
    if pct > 0:
        o += '<circle r="%d" class="cs1" stroke-dasharray="%.2f %.2f"/>' % (r, circ * pct / 100.0, circ)
    o += "</g>"
    o += text(cx, cy + 9, "%d%%" % pct, 26, 900)
    lx = cx + r + sw / 2 + 30
    o += text(lx, cy - 14, "상·중상 문항이 전체 배점의 %d%%" % pct, fs + 5, 900, "cd", "start")
    o += text(lx, cy + 12, "%s점 / %s점 · %d문항 / %d문항" % (num(upper), num(total), uc, tc), fs, 400, "cm", "start")
    o += text(lx, cy + 34, "고리의 진한 부분 = 상·중상 배점", fs - 2, 400, "cm", "start")
    return svg("gauge", "ring", pct, W, H, o, "상위 난도 배점 비중 고리")


def gauge_bar(data, size):
    upper, total, uc, tc, pct = upper_share(data)
    W, fs, bh, top = 720, 14, 26, 34
    o = text(0, 20, "상·중상 문항이 전체 배점의 %d%%" % pct, fs + 4, 900, "cd", "start")
    o += text(W, 20, "%s점 / %s점 · %d문항 / %d문항" % (num(upper), num(total), uc, tc), fs, 400, "cm", "end")
    o += rect(0, top, W, bh, "cf5", bh / 2.0)
    if pct > 0:
        o += rect(0, top, max(W * pct / 100.0, bh), bh, "cf1", bh / 2.0)
    for k in (25, 50, 75):
        o += text(W * k / 100.0, top + bh + fs + 4, "%d%%" % k, fs - 2, 400, "cm")
    return svg("gauge", "bar", pct, W, top + bh + fs + 10, o, "상위 난도 배점 비중 막대")


# ------------------------------------------------------------------ 문항 순서별 난이도
def flow_rows(data):
    rows = [(str(it.get("no")), DIFFS.index(it.get("difficulty")), float(it.get("points") or 0))
            for it in data.get("items") or [] if it.get("difficulty") in DIFFS]
    if not rows:
        raise ChartError("문항 순서별 난이도를 그릴 문항이 없습니다")
    return rows


def flow_line(data, size):
    rows = flow_rows(data)
    W, fs, left, top, lane = 720, 12, 44, 10, 26
    n = len(rows)
    step = (W - left - 12) / float(max(n - 1, 1))
    o = ""
    for j, d in enumerate(DIFFS):
        y = top + lane * j + lane / 2.0
        o += '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="cg"/>' % (left, y, W, y)
        o += text(left - 10, y + fs * 0.36, d, fs, 700, "cm", "end")
    pts = [(left + 6 + step * i, top + lane * lv + lane / 2.0) for i, (_, lv, _) in enumerate(rows)]
    o += '<polyline points="%s" class="cs1" fill="none" stroke-width="2.5" stroke-linejoin="round"/>' % " ".join("%.1f,%.1f" % p for p in pts)
    base = top + lane * 5 + fs + 4
    skip = 1 if n <= 30 else (2 if n <= 50 else 5)
    for i, ((x, y), (no, lv, _)) in enumerate(zip(pts, rows)):
        o += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="%s"/>' % (x, y, 5.5 if lv < 2 else 4, "cf1" if lv < 2 else "cf3")
        if i % skip == 0:
            o += text(x, base, no, fs - 1, 400, "cm")
    return svg("flow", "line", n, W, int(base + 8), o, "문항 순서별 난이도 선 그래프")


def flow_strip(data, size):
    rows = flow_rows(data)
    W, fs = 720, 12
    n = len(rows)
    per = min(n, 25)                                   # 한 줄에 스물다섯 문항까지
    cw, ch = W / float(per), 34
    o = ""
    for i, (no, lv, p) in enumerate(rows):
        x, y = (i % per) * cw, (i // per) * (ch + fs + 12) + fs + 6
        o += text(x + (cw - 2) / 2, y - 5, no, fs - 1, 400, "cm")
        o += rect(x, y, cw - 2, ch, shade(lv) + " cb", 3)
        if cw >= width_of(num(p), fs) + 6:
            o += text(x + (cw - 2) / 2, y + ch / 2 + fs * 0.36, num(p), fs, 700, ink(lv))
    y = ((n - 1) // per + 1) * (ch + fs + 12) + fs + 2
    x = 0.0
    for j, d in enumerate(DIFFS):
        o += rect(x, y - fs * 0.8, fs, fs, shade(j) + " cb")
        o += text(x + fs + 5, y + 1, d, fs, 700, "cd", "start")
        x += fs + 5 + width_of(d, fs) + 18
    o += text(W, y + 1, "위 숫자 = 문항 번호 · 칸의 숫자 = 배점", fs - 1, 400, "cm", "end")
    return svg("flow", "strip", n, W, int(y + 8), o, "문항 순서별 난이도 띠 그림")


# ------------------------------------------------------------------ 시험 개요 — 벤토 · 평가 태그
def overview_bento(data, size):
    """숫자 카드와 같은 칸(info-card)을 크기만 달리 놓는다 — 칸의 뜻과 게이트는 그대로다."""
    cards = [c for c in ((data.get("overview") or {}).get("cards") or []) if isinstance(c, dict)]
    if len(cards) < 3:
        raise ChartError("벤토 격자는 overview.cards 가 셋 이상이어야 합니다 (지금 %d)" % len(cards))
    o = ""
    for c in cards:
        o += ('<div class="info-card %s"><div class="value"><span class="num">%s</span><span class="unit">%s</span></div>'
              '<div class="label">%s</div></div>'
              % (esc(c.get("key", "")), esc(c.get("num", "")), esc(c.get("unit", "")), esc(c.get("label", ""))))
    return '<div class="info-grid bento" data-chart="overview:bento" data-n="%d">%s</div>' % (len(cards), o)


def tag_rows(data):
    """이 시험을 말하는 낱말 — 전부 문항에서 센 «사실» 이다. 평가하는 말은 여기서 짓지 않는다."""
    out = []
    types = type_rows(data)
    if types:
        out.append("%s %s점 · 최다 유형" % (types[0][0], num(types[0][2])))
    rows = diff_rows(data)
    total = sum(p for _, _, p in rows)
    if total > 0:
        out.append("상·중상 %d%%" % int(round(100.0 * (rows[0][2] + rows[1][2]) / total)))
    src = sorted(source_rows(data), key=lambda r: -r[2])
    if src:
        out.append("%s %s점 · 최다 출처" % (src[0][0], num(src[0][2])))
    items = [it for it in data.get("items") or [] if float(it.get("points") or 0) > 0]
    if items:
        top = max(items, key=lambda it: float(it.get("points") or 0))
        out.append("최고 배점 %s점 · %s번" % (num(top.get("points")), top.get("no")))
    return out


def tags_chips(data, size):
    rows = tag_rows(data)
    if len(rows) < 2:
        raise ChartError("평가 태그를 지을 문항이 모자랍니다")
    return ('<div class="rtags" data-chart="tags:chips" data-n="%d">%s</div>'
            % (len(rows), "".join("<span>%s</span>" % esc(r) for r in rows)))


# ------------------------------------------------------------------ 회차별 추이 (누적 데이터)
HISTORY_HELP = ("회차별 추이는 누적 데이터가 있어야 그립니다 — exam.json 에 이전 회차가 둘 이상 든 history 가 필요합니다. "
                "python scripts/history_add.py exam.json <이전 회차 report.json> <그 다음 회차 report.json> 로 채웁니다 (옛 것부터)")


def history_row(report):
    """report.json 한 벌 → 누적 한 줄. 이전 회차도 이번 회차도 같은 함수로 센다."""
    meta = report.get("meta") or {}
    rows = diff_rows(report)
    total = sum(p for _, _, p in rows)
    if total <= 0:
        raise ChartError("누적 한 줄을 지을 문항이 없습니다: %s" % (meta.get("term") or "?"))
    return {"label": str(meta.get("term") or ""), "total": total, "upper": rows[0][2] + rows[1][2],
            "types": {n: p for n, _, p in type_rows(report)}}


def history_rows(data):
    hist = data.get("history")
    if not isinstance(hist, list) or len(hist) < 2:
        raise ChartError(HISTORY_HELP + " (지금 %d회차)" % (len(hist) if isinstance(hist, list) else 0))
    out = []
    for i, h in enumerate(hist):
        ok = (isinstance(h, dict) and h.get("label") and isinstance(h.get("types"), dict)
              and float(h.get("total") or 0) > 0 and "upper" in h)
        if not ok:
            raise ChartError("history %d번째 줄이 규격과 다릅니다 (label · total · upper · types) — %s" % (i + 1, HISTORY_HELP))
        out.append({"label": str(h["label"]), "total": float(h["total"]), "upper": float(h["upper"]),
                    "types": {str(k): float(v or 0) for k, v in h["types"].items()}})
    return out + [history_row(data)]


def short(label, room, size):
    s = str(label)
    while len(s) > 2 and width_of(s, size) > room:
        s = s[:-1]
    return s if s == str(label) else s.rstrip() + "…"


def trend_spark(data, size):
    rounds = history_rows(data)
    names = [n for n, _ in sorted(rounds[-1]["types"].items(), key=lambda kv: -kv[1])[:5]]
    W, fs, rh, top = 720, 13, 34, 26
    # 선 구간은 전폭의 40% 를 넘기지 않는다 — 넘으면 평평한 줄 여럿이 표의 가로줄로 읽힌다 (gate_check._row_runs)
    x0, x1 = 170.0, 440.0
    peak = max(max(r["types"].get(n, 0) for n in names) for r in rounds) or 1.0
    step = (x1 - x0) / float(len(rounds) - 1)
    o = text(x0, 14, short(rounds[0]["label"], 170, fs - 2), fs - 2, 400, "cm", "start")
    o += text(x1, 14, short(rounds[-1]["label"], 170, fs - 2) + " (이번)", fs - 2, 700, "cd", "end")
    for i, n in enumerate(names):
        y = top + i * rh
        vals = [r["types"].get(n, 0) for r in rounds]
        pts = [(x0 + step * k, y + rh - 8 - (rh - 14) * v / peak) for k, v in enumerate(vals)]
        o += text(0, y + rh / 2 + fs * 0.36, n, fs + 1, 700, "cd", "start")
        o += '<polyline points="%s" class="cs2" fill="none" stroke-width="2.2" stroke-linejoin="round"/>' % " ".join("%.1f,%.1f" % p for p in pts)
        o += '<circle cx="%.1f" cy="%.1f" r="4.5" class="cf1"/>' % pts[-1]
        d = vals[-1] - vals[-2]
        o += text(x1 + 22, y + rh / 2 + fs * 0.36, "%s점" % num(vals[-1]), fs + 2, 900, "cd", "start")
        o += text(W, y + rh / 2 + fs * 0.36, "직전 회차와 같음" if d == 0 else "직전보다 %s%s점" % ("+" if d > 0 else "-", num(abs(d))),
                  fs - 1, 700 if d else 400, "ca" if d else "cm", "end")
    return svg("trend", "spark", len(rounds), W, top + len(names) * rh + 4, o, "유형별 배점 회차 추이 스파크라인")


def trend_line(data, size):
    rounds = history_rows(data)
    W, H, fs, left = 720, 190, 12, 40
    n = len(rounds)
    step = (W - left - 110) / float(n - 1)   # 맨 오른쪽 이름(이번 회차, 굵게)이 오른쪽 끝에서 잘리지 않게
    base, room = H - fs * 2 - 12, H - fs * 2 - 12 - 34
    o = ""
    for k in (0, 50, 100):
        y = base - room * k / 100.0
        o += '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="cg"/>' % (left, y, W, y)
        o += text(left - 8, y + fs * 0.36, "%d%%" % k, fs - 1, 400, "cm", "end")
    pct = [int(round(100.0 * r["upper"] / r["total"])) for r in rounds]
    pts = [(left + 30 + step * i, base - room * p / 100.0) for i, p in enumerate(pct)]
    o += '<polyline points="%s" class="cs1" fill="none" stroke-width="2.5" stroke-linejoin="round"/>' % " ".join("%.1f,%.1f" % p for p in pts)
    for i, ((x, y), r) in enumerate(zip(pts, rounds)):
        last = i == n - 1
        o += '<circle cx="%.1f" cy="%.1f" r="%.1f" class="%s"/>' % (x, y, 6 if last else 4.5, "cf1" if last else "cf3")
        o += text(x, y - 12, "%d%%" % pct[i], fs + (3 if last else 1), 900 if last else 700)
        o += text(x, base + fs + 8, short(r["label"], step - 8, fs - 1), fs - 1, 700 if last else 400, "cd" if last else "cm")
    o += text(left, H - 2, "상·중상 문항이 전체 배점에서 차지한 비중 · 맨 오른쪽이 이번 회차", fs - 1, 400, "cm", "start")
    return svg("trend", "line", n, W, H, o, "상위 난도 비중 회차 추이")


DRAW = {
    ("difficulty", "stack"): difficulty_stack, ("difficulty", "columns"): difficulty_columns,
    ("types", "donut"): types_donut, ("types", "radar"): types_radar, ("types", "waffle"): types_waffle,
    ("gauge", "ring"): gauge_ring, ("gauge", "bar"): gauge_bar,
    ("flow", "line"): flow_line, ("flow", "strip"): flow_strip,
    ("cross", "heatmap"): cross_heatmap, ("cross", "dots"): cross_dots,
    ("source", "stack"): source_stack, ("source", "treemap"): source_treemap,
    ("plan", "timeline"): plan_timeline, ("plan", "steps"): plan_steps, ("plan", "stamps"): plan_stamps,
    ("overview", "bento"): overview_bento, ("tags", "chips"): tags_chips,
    ("trend", "spark"): trend_spark, ("trend", "line"): trend_line,
}


def draw(slot, variant, data, size="l"):
    """그림 한 장의 HTML. 판형에 원래 있던 꼴(LEGACY)과 none 은 여기서 안 그린다."""
    fn = DRAW.get((slot, variant))
    if fn is None:
        raise ChartError("«%s:%s» 는 그리는 꼴이 아닙니다 (판형이 직접 그립니다)" % (slot, variant))
    return fn(data, size)


# 판형의 스타일 맨 앞(테마보다 앞)에 들어간다. 색 값을 적지 않는다 — 테마 변수만.
CSS = """
svg.chart{display:block;width:100%;height:auto;overflow:visible}
svg.chart text{font-family:inherit}
.chart .cf1{fill:var(--primary)}
.chart .cf2{fill:color-mix(in srgb,var(--primary) 76%,#fff)}
.chart .cf3{fill:color-mix(in srgb,var(--primary) 54%,#fff)}
.chart .cf4{fill:color-mix(in srgb,var(--primary) 32%,#fff)}
.chart .cf5{fill:color-mix(in srgb,var(--primary) 15%,#fff)}
.chart .cs1{stroke:var(--primary)}
.chart .cs2{stroke:color-mix(in srgb,var(--primary) 76%,#fff)}
.chart .cs3{stroke:color-mix(in srgb,var(--primary) 54%,#fff)}
.chart .cs4{stroke:color-mix(in srgb,var(--primary) 32%,#fff)}
.chart .cs5{stroke:color-mix(in srgb,var(--primary) 15%,#fff)}
.chart .cb{stroke:var(--line);stroke-width:1}
.chart .ce{fill:color-mix(in srgb,var(--muted) 9%,#fff)}
.chart .ci{fill:#fff}
.chart .cd{fill:var(--ink)}
.chart .cm{fill:var(--muted)}
.chart .ca{fill:var(--accent)}
.chart .cs{stroke:var(--accent);fill:none}
.chart .cl{stroke:var(--ink)}
.chart .cg{fill:none;stroke:var(--line);stroke-width:1}
.chart .cp{fill:color-mix(in srgb,var(--primary) 20%,transparent);stroke:var(--primary);stroke-width:2;stroke-linejoin:round}
.chart-wrap{margin:10px 0 6px;break-inside:avoid}
.chart-cap{font-size:11px;color:var(--muted);margin-top:6px}
.chart-plan{display:grid;grid-template-columns:repeat(var(--n),1fr);gap:0;position:relative;margin:16px 0 6px;break-inside:avoid}
.chart-plan .pl-i{position:relative;padding:0 12px 0 0}
.chart-plan small{display:block;font-size:11.5px;color:var(--muted)}
.chart-plan strong{display:block;font-size:17px;font-weight:900;line-height:1.3}
.chart-plan p{font-size:12px;line-height:1.5;margin:5px 0 0;color:var(--ink)}
.pl-timeline{padding-top:26px}
.pl-timeline::before{content:"";position:absolute;left:8px;right:0;top:6px;height:5px;border-radius:3px;background:color-mix(in srgb,var(--primary) 32%,#fff)}
.pl-timeline .pl-i::before{content:"";position:absolute;left:0;top:-26px;width:17px;height:17px;border-radius:50%;background:var(--primary);box-shadow:0 0 0 3px #fff}
.info-grid.bento{grid-template-columns:repeat(4,1fr);grid-auto-rows:minmax(78px,auto)}
.info-grid.bento .info-card{display:flex;flex-direction:column;justify-content:center}
.info-grid.bento .info-card:first-child{grid-column:span 2;grid-row:span 2;text-align:left;padding:20px 22px;background:var(--primary)}
.info-grid.bento .info-card:first-child .value{justify-content:flex-start;color:#fff}
.info-grid.bento .info-card:first-child .value .num{font-size:92px;color:#fff}
.info-grid.bento .info-card:first-child .value .unit{font-size:22px;color:#fff}
.info-grid.bento .info-card:first-child .label{color:#fff;font-size:14px}
.info-grid.bento .info-card:nth-child(4):last-child{grid-column:span 2}
.rtags{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}
.rtags span{border:1.5px solid var(--ink);border-radius:6px;padding:4px 11px;font-size:12.5px;font-weight:700;color:var(--ink)}
.rtags span:first-child{background:var(--ink);color:#fff}
.cover.swiss{background:#fff;color:var(--ink);text-align:left;border-radius:0;border-top:16px solid var(--primary);
  align-items:flex-start;justify-content:flex-end}
.cover.swiss h1{word-break:keep-all;font-size:62px;font-weight:900;letter-spacing:-.045em;line-height:1.06}
.cover.swiss h1 .highlight{color:var(--primary)}
.cover.swiss .subtitle{opacity:1;color:var(--ink);font-weight:700;margin-top:26px;padding-top:14px;border-top:2px solid var(--ink);align-self:stretch}
.cover.swiss .tags{justify-content:flex-start;margin-top:14px}
.cover.swiss .tag{border:0;border-radius:0;padding:0 14px 0 0;color:var(--muted)}
.cover.swiss .cover-brand-text{color:var(--primary)}
.cover.editorial{background:var(--paper);color:var(--ink);border-radius:0;border-top:1px solid var(--ink);border-bottom:1px solid var(--ink)}
.cover.editorial h1{word-break:keep-all;font-size:46px;font-weight:400;letter-spacing:-.02em;line-height:1.3}
.cover.editorial h1 .highlight{color:var(--ink);font-weight:900}
.cover.editorial .subtitle{opacity:1;color:var(--muted);margin-top:22px;padding-top:16px;border-top:1px solid var(--ink);min-width:46%}
.cover.editorial .tag{border:0;border-radius:0;padding:0 8px;color:var(--muted)}
.cover.editorial .cover-brand-text{color:var(--ink);letter-spacing:.3em;font-size:13px}
.steps.flow[data-chart]{display:grid !important;grid-template-columns:none !important;grid-auto-flow:column;grid-auto-columns:1fr;gap:0 !important;margin-top:8px}
.steps.flow[data-chart]>li{background:none !important;border:0 !important;border-radius:0 !important;display:block !important;
  padding:34px 14px 0 0 !important;margin:0 !important}
.steps.flow[data-chart]>li::before{left:0 !important;top:0 !important;width:24px !important;height:24px !important;border-radius:50% !important;font-size:12px !important;z-index:1}
.steps.flow[data-chart]>li::after{content:"";position:absolute;left:28px;right:4px;top:10px;height:5px;border-radius:3px;
  background:color-mix(in srgb,var(--primary) 32%,#fff)}
.steps.flow[data-chart]>li:last-child::after{display:none}
.steps.flow[data-chart]>li.em::before{background:var(--accent);box-shadow:0 0 0 3px var(--accent-pale)}
.steps.flow[data-chart]>li .concl{margin-top:5px !important;padding-top:0 !important;border-top:0 !important}
.steps.flow[data-chart]:has(> li:nth-child(5)){grid-auto-flow:row;grid-auto-columns:auto}
.steps.flow[data-chart]:has(> li:nth-child(5))>li{padding:0 0 12px 36px !important}
.steps.flow[data-chart]:has(> li:nth-child(5))>li::after{left:10px;right:auto;top:26px;bottom:2px;width:5px;height:auto}
.pl-stamps{gap:8px}
.pl-stamps .pl-i{border:1px solid var(--line);border-radius:10px;padding:10px 11px 11px;padding-right:11px}
.pl-stamps .pst{float:right;width:46px;height:46px;margin:0 0 4px 8px;border:2px dashed color-mix(in srgb,var(--primary) 54%,#fff);border-radius:50%;
  display:flex;align-items:center;justify-content:center;font-style:normal;font-size:10px;color:var(--muted)}
.pl-steps{gap:8px}
.pl-steps .pl-i{border:1px solid var(--line);border-radius:10px;padding:10px 11px 11px}
.pl-steps .pl-i:first-child{border:2px solid var(--primary)}
.pl-steps .pn{display:inline-flex;width:20px;height:20px;border-radius:50%;background:var(--ink);color:#fff;font-style:normal;font-weight:900;font-size:11px;align-items:center;justify-content:center;margin-bottom:5px}
"""
