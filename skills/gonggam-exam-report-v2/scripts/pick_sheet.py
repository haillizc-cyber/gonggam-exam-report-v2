#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""report.json → **견본판** 한 장 (HTML + PNG). 그림 꼴과 색을 «보고» 고르게 한다.

    python pick_sheet.py report.json out_dir [--theme=gonggam]

무엇이 나오나
    out_dir/견본판.html · 견본판.png
    · 자리 다섯(난이도·유형·유형×난이도·출처·학습 계획)마다 고를 수 있는 꼴 전부.
      **이 시험의 숫자로** 그린다 — 남의 예시 그림이 아니다.
    · 색 여섯 벌(테마). 같은 그림을 색만 바꿔 나란히 놓는다.

왜 판형에서 길어 오나
    견본을 여기서 따로 그리면 견본과 실제 종이가 갈라진다. 그래서 판형(template.html)의
    PICK 덩어리를 그대로 꺼내 같은 조판 함수로 채운다. 견본에 보인 것이 종이에 나온다.

고른 뒤
    exam.json 에  "design": {"charts": {"difficulty": "stack", ...}}  와
    "brand": {"theme": "..."} 를 적고 report_build.py → render_report.py → gate_check.py.
    이 파일로 «확인했다» 고 말하지 않는다 — 쪽수는 재지 않는다.
"""

import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import charts                      # noqa: E402
import render_pdf                  # noqa: E402
import render_report as R          # noqa: E402
from preview import PREVIEW_FONT   # noqa: E402

WIDTH = 1500                       # 견본판 너비(px). 종이가 아니라 화면에서 본다
TALL = 6000                        # 찍는 창 높이. 남는 아래쪽은 잘라 낸다
BG = (242, 244, 240)               # 견본판 바탕 #F2F4F0 — 자를 때 이 색 줄을 버린다
ROOT_RE = re.compile(r":root\s*\{([^}]*)\}", re.S)
COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
STYLE_RE = re.compile(r"<style>(.*?)</style>", re.S)

SHEET_CSS = """
html,body{margin:0;background:#F2F4F0}
body{font-family:'ReportKR',sans-serif;color:#1B2420;width:%dpx}
.ps{padding:44px 48px 40px}
.ps-h{font-size:30px;font-weight:900;margin:0 0 6px}
.ps-s{font-size:15px;color:#5C6862;margin:0 0 30px}
.ps-q{display:flex;align-items:baseline;gap:12px;margin:34px 0 12px;border-top:2px solid #1B2420;padding-top:12px}
.ps-q b{font-size:21px;font-weight:900}
.ps-q span{font-size:14px;color:#5C6862}
.ps-row{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;align-items:start}
.ps-row.th{grid-template-columns:repeat(6,1fr);gap:12px}
.ps-c{background:#fff;border:1px solid #D9DFDA;border-radius:10px;padding:14px 16px 16px;min-width:0}
.ps-c.on{border:2.5px solid #1B2420;padding:12.5px 14.5px 14.5px}
.ps-t{display:flex;justify-content:space-between;align-items:baseline;font-size:14px;margin-bottom:10px}
.ps-t b{font-weight:700}
.ps-t code{font-family:Consolas,monospace;font-size:12.5px;color:#5C6862}
.ps-t em{font-style:normal;font-weight:700;font-size:12px}
.ps-b{zoom:.62}
.ps-row.th .ps-b{zoom:1}
.ps-none{font-size:14px;color:#5C6862;padding:26px 0}
.ps-c[data-slot],.ps-c[data-theme]{cursor:pointer}
.ps-c.off{cursor:default;opacity:.6}
.ps-c.on .ps-t b::after{content:" · 고름";font-weight:700;font-size:12px}
.ps-b .cover{margin:0;min-height:0;padding:40px 34px}
.ps-bar{display:flex;gap:16px;align-items:center;justify-content:space-between;margin-top:30px;background:#1B2420;color:#fff;
  border-radius:10px;padding:14px 18px;font-size:13px}
.ps-bar code{display:block;font-family:Consolas,monospace;font-size:12px;color:#C9D3CD;margin-top:6px;word-break:break-all}
.ps-btn{display:flex;gap:8px;flex:none}
.ps-btn button{font:inherit;font-weight:700;border:0;border-radius:8px;padding:9px 14px;background:#fff;color:#1B2420;cursor:pointer}
.ps-live .ps-bar{position:sticky;bottom:12px}
.ps-f{font-size:13px;color:#5C6862;margin-top:30px;line-height:1.7}
.ps-f code{font-family:Consolas,monospace;color:#1B2420}
""" % WIDTH


SHEET_JS = r"""
(function(){
  var out=document.getElementById('ps-out'), cnt=document.getElementById('ps-n');
  if(window.innerHeight<3000) document.body.classList.add('ps-live');
  function state(){
    var charts={}, theme=null;
    document.querySelectorAll('.ps-c.on[data-slot]').forEach(function(c){charts[c.dataset.slot]=c.dataset.variant;});
    var t=document.querySelector('.ps-c.on[data-theme]'); if(t) theme=t.dataset.theme;
    return {charts:charts, theme:theme};
  }
  function show(){var s=state(); out.textContent=JSON.stringify(s); cnt.textContent='그림 '+Object.keys(s.charts).length+'자리 · 색 '+s.theme;}
  document.addEventListener('click',function(e){
    var c=e.target.closest('.ps-c'); if(!c||c.classList.contains('off')) return;
    if(c.dataset.slot){
      document.querySelectorAll('.ps-c[data-slot="'+c.dataset.slot+'"]').forEach(function(x){x.classList.remove('on');});
      c.classList.add('on');
    } else if(c.dataset.theme){
      document.querySelectorAll('.ps-c[data-theme]').forEach(function(x){x.classList.remove('on');});
      c.classList.add('on');
      c.getAttribute('style').split(';').forEach(function(d){
        var i=d.indexOf(':'); if(i>0) document.documentElement.style.setProperty(d.slice(0,i).trim(), d.slice(i+1).trim());
      });
    } else return;
    show();
  });
  document.getElementById('ps-copy').addEventListener('click',function(){
    var b=this; navigator.clipboard.writeText(out.textContent).then(function(){b.textContent='복사됨';},function(){b.textContent='복사 실패 — 아래 글자를 직접 고르세요';});
  });
  document.getElementById('ps-save').addEventListener('click',function(){
    var a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(state(),null,2)],{type:'application/json'}));
    a.download='design.json'; a.click();
  });
  show();
})();
"""


def fragments(data):
    """판형의 PICK 덩어리를 {자리: {꼴: 채운 HTML 또는 못 그린 까닭}} 로. 견본은 판형과 한 몸이다.

    판형을 통째로 펼친 다음 자리·꼴마다 **첫 덩어리**를 쓴다 — 킬러 카드처럼 REPEAT 안에 든
    PICK 도 그래야 채워진 채로 잡힌다. 섹션이 꺼져 있으면 그 자리 덩어리는 없다."""
    def sub(m):
        if m.group(1) in R.KEEP_KEYS:
            return m.group(0)
        try:
            return R.esc(R.as_text(R.lookup(data, m.group(1))))
        except KeyError:
            return m.group(0)

    tpl = io.open(R.template_path(False), encoding="utf-8").read()
    body = R.apply_internal(tpl, False)
    body, _ = R.apply_sections(body, list(data.get("sections") or []))
    body = R.apply_repeats(body, data, strip_internal=True)
    body = R.ROW_RE.sub(sub, body)
    body = body.replace("{{COVER_LOGO_BLOCK}}", R.logo_block(data.get("brand") or {}))
    out = {}
    for m in R.PICK_RE.finditer(body):
        slot = m.group(1)
        for variant in m.group(2).split(","):
            if variant in out.setdefault(slot, {}):
                continue
            try:
                html = R.CHART_RE.sub(lambda c, v=variant: charts.draw(c.group(1), v, data, c.group(2)), m.group(3))
            except charts.ChartError as e:
                out[slot][variant] = ("", str(e))
                continue
            left = [x for x in R.LEFT_RE.findall(html) if x.strip("{}") not in R.KEEP_KEYS]
            if left:
                raise SystemExit("견본 «%s:%s» 에 채워지지 않은 자리: %s"
                                 % (slot, variant, " ".join(sorted(set(left))[:6])))
            out[slot][variant] = (html, "")
    return tpl, out


def theme_vars(name):
    """테마의 변수 선언만 한 줄로 — 견본 카드 하나에 그 색을 가둔다."""
    m = ROOT_RE.search(COMMENT_RE.sub("", R.theme_css(name)))
    if not m:
        raise SystemExit("테마 %s 에서 변수 묶음을 못 찾았습니다." % name)
    return " ".join(m.group(1).split()).replace('"', "'")


def build(report_path, theme=None):
    data = json.load(io.open(report_path, encoding="utf-8"))
    brand = data.setdefault("brand", {})
    if theme:
        brand["theme"] = theme
    theme = brand.get("theme") or "clean"
    data = R.derive(data)
    try:
        picked = charts.choices(data)
    except charts.ChartError as e:
        raise SystemExit(str(e))
    tpl, frags = fragments(data)

    style = STYLE_RE.search(tpl)
    if not style:
        raise SystemExit("판형에서 스타일 묶음을 못 찾았습니다.")
    css = style.group(1).replace("{{FONT_CSS}}", PREVIEW_FONT)
    css = css.replace("{{THEME_CSS}}", charts.CSS + R.theme_css(theme))

    meta = data.get("meta") or {}
    parts = ['<div class="ps"><h1 class="ps-h">견본판 — %s</h1>' % R.esc(" ".join(str(meta[k]) for k in ("school", "grade_label", "term", "subject") if meta.get(k)) or "이 시험"),
             '<p class="ps-s">이 시험의 숫자로 그린 그림입니다. 자리마다 하나씩 고르고, 맨 아래에서 색을 고릅니다. '
             '굵은 테두리가 지금 골라져 있는 것입니다.</p>']
    shown = 0
    for slot, variants in charts.SLOTS.items():
        parts.append('<div class="ps-q"><b>%s</b><span>%s</span></div><div class="ps-row">'
                     % (R.esc(charts.SLOT_NAMES[slot]), R.esc(charts.SLOT_ASK[slot])))
        for i, variant in enumerate(variants, 1):
            inner, why = (frags.get(slot) or {}).get(variant) or ("", "")
            if variant == "none":
                why = "이 그림을 넣지 않습니다."
            elif not inner and not why:
                why = "이 시험에는 이 자리가 없습니다 (섹션이 꺼져 있습니다)."
            off = bool(why) and variant != "none"
            parts.append('<div class="ps-c%s%s" data-slot="%s" data-variant="%s"><div class="ps-t"><b>%d. %s</b><code>%s</code></div>%s</div>' % (
                " on" if picked[slot] == variant else "", " off" if off else "", slot, variant,
                i, R.esc(charts.VARIANT_NAMES[variant]), variant,
                '<div class="ps-b">%s</div>' % inner if inner else '<div class="ps-none">%s</div>' % R.esc(why)))
            shown += 1 if inner else 0
        parts.append("</div>")

    themes = sorted(x[:-4] for x in os.listdir(R.THEMES) if x.endswith(".css"))
    parts.append('<div class="ps-q"><b>색</b><span>같은 그림을 색만 바꿨습니다.</span></div><div class="ps-row th">')
    swatch = charts.draw("types", "donut", data, "x") + charts.draw("difficulty", "stack", data, "x")
    for name in themes:
        parts.append('<div class="ps-c%s" data-theme="%s" style="%s"><div class="ps-t"><b>%s</b></div><div class="ps-b">%s</div></div>' % (
            " on" if name == theme else "", name, theme_vars(name), name, swatch))
    parts.append("</div>")
    parts.append('<div class="ps-bar"><div><b>고른 것</b> <span id="ps-n"></span><code id="ps-out">%s</code></div>'
                 '<div class="ps-btn"><button type="button" id="ps-copy">복사</button>'
                 '<button type="button" id="ps-save">design.json 저장</button></div></div>'
                 '<p class="ps-f">카드를 누르면 고른 것이 바뀌고, 색을 누르면 이 화면 전체가 그 색으로 바뀝니다. '
                 '「저장」으로 받은 design.json 을 Claude 에게 주거나 <code>python scripts/pick_apply.py exam.json design.json</code> 으로 적습니다.</p></div>'
                 % R.esc(json.dumps({"charts": picked, "theme": theme}, ensure_ascii=False)))

    if shown == 0 or not themes:
        raise SystemExit("견본이 하나도 안 그려졌습니다 (그림 %d · 색 %d)." % (shown, len(themes)))
    html = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>견본판 · 고르기</title>'
            "<style>%s%s</style></head><body>%s<script>%s</script></body></html>" % (css, SHEET_CSS, "".join(parts), SHEET_JS))
    return html, shown, len(themes)


def crop(png_path):
    """아래쪽 빈 바탕을 잘라 낸다. 못 자르면 그대로 둔다(그림은 이미 있다)."""
    try:
        import fitz
    except ImportError:
        return
    pix = fitz.Pixmap(png_path)
    n, row = pix.n, pix.stride
    blank = bytes(BG) + (b"\xff" if n == 4 else b"")
    data = pix.samples
    last = pix.height - 1
    while last > 0 and data[last * row:last * row + pix.width * n] == blank * pix.width:
        last -= 1
    keep = min(pix.height, last + 24)
    out = fitz.Pixmap(pix.colorspace, fitz.IRect(0, 0, pix.width, keep), pix.alpha)
    out.copy(pix, fitz.IRect(0, 0, pix.width, keep))
    out.save(png_path)


def shoot(html_path, png_path):
    browser = render_pdf.find_browser()
    if not browser:
        raise SystemExit("크롬·엣지를 못 찾았습니다. 견본판.html 을 브라우저로 직접 여세요: %s" % html_path)
    cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--window-size=%d,%d" % (WIDTH, TALL), "--screenshot=%s" % os.path.abspath(png_path),
           render_pdf.to_url(html_path)]
    try:
        subprocess.run(cmd, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (subprocess.SubprocessError, OSError) as e:
        raise SystemExit("견본판을 찍지 못했습니다(%s). 견본판.html 을 브라우저로 직접 여세요: %s"
                         % (type(e).__name__, html_path))
    if not os.path.exists(png_path) or os.path.getsize(png_path) < 10000:
        raise SystemExit("견본판 그림이 비었습니다: %s" % png_path)
    crop(png_path)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    theme = next((f.split("=", 1)[1] for f in flags if f.startswith("--theme=")), None)
    try:
        html, shown, colors = build(args[0], theme)
    except (R.RenderError, charts.ChartError) as e:
        raise SystemExit(str(e))
    os.makedirs(args[1], exist_ok=True)
    html_path = os.path.join(args[1], "견본판.html")
    png_path = os.path.join(args[1], "견본판.png")
    io.open(html_path, "w", encoding="utf-8", newline="\n").write(html)
    shoot(html_path, png_path)
    print("견본판: 그림 %d개 · 색 %d벌 → %s" % (shown, colors, png_path))
    print("pick sheet ok")


if __name__ == "__main__":
    main()
