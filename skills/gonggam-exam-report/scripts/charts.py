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
    "difficulty": ("boxes", "stack", "columns"),
    "types": ("bars", "donut"),
    "cross": ("none", "heatmap", "dots"),
    "source": ("bars", "stack", "treemap"),
    "plan": ("table", "timeline", "steps"),
}
DEFAULTS = {"difficulty": "stack", "types": "donut", "cross": "heatmap",
            "source": "stack", "plan": "timeline"}
LEGACY = {k: v[0] for k, v in SLOTS.items()}
SLOT_NAMES = {"difficulty": "난이도", "types": "유형", "cross": "유형 × 난이도",
              "source": "출처", "plan": "학습 계획"}
SLOT_ASK = {"difficulty": "어려운 문제가 몇 점어치였나요?", "types": "어떤 유형에 점수가 몰렸나요?",
            "cross": "어려운 문제는 어느 유형에 있었나요?", "source": "어디서 출제됐나요?",
            "plan": "이제 무엇을 하면 되나요?"}
VARIANT_NAMES = {"boxes": "숫자 상자", "stack": "누적 막대", "columns": "세로 막대",
                 "bars": "가로 막대", "donut": "도넛", "none": "넣지 않음",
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
        cells += ('<div class="pl-i">%s<small>%s</small><strong>%s</strong><p>%s</p></div>'
                  % (head, esc(p.get("week", "")), esc(p.get("focus", "")), esc(p.get("todo", ""))))
    return ('<div class="chart-plan pl-%s" data-chart="plan:%s" data-n="%d" style="--n:%d">%s</div>'
            % (variant, variant, len(plan), len(plan), cells))


def plan_timeline(data, size):
    return _plan(data, "timeline")


def plan_steps(data, size):
    return _plan(data, "steps")


DRAW = {
    ("difficulty", "stack"): difficulty_stack, ("difficulty", "columns"): difficulty_columns,
    ("types", "donut"): types_donut,
    ("cross", "heatmap"): cross_heatmap, ("cross", "dots"): cross_dots,
    ("source", "stack"): source_stack, ("source", "treemap"): source_treemap,
    ("plan", "timeline"): plan_timeline, ("plan", "steps"): plan_steps,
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
.pl-steps{gap:8px}
.pl-steps .pl-i{border:1px solid var(--line);border-radius:10px;padding:10px 11px 11px}
.pl-steps .pl-i:first-child{border:2px solid var(--primary)}
.pl-steps .pn{display:inline-flex;width:20px;height:20px;border-radius:50%;background:var(--ink);color:#fff;font-style:normal;font-weight:900;font-size:11px;align-items:center;justify-content:center;margin-bottom:5px}
"""
