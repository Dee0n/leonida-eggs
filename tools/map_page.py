#!/usr/bin/env python3
"""Генератор интерактивной карты Леониды (map.html / en/map.html)."""

from __future__ import annotations

import html
import json
from pathlib import Path

MAP_BOUNDS = {"minX": 128, "minY": 160, "width": 576, "height": 640}

SECTION_COLORS = {
    "keys": "#f4c542",
    "city": "#ff6b9d",
    "north": "#5fd17a",
    "water": "#4cc9f0",
    "cars": "#fb8500",
    "ultimate": "#c77dff",
}

UI_STRINGS = {
    "ru": {
        "title": "Интерактивная карта пасхалок GTA 6 — ЛЕОНИДА",
        "brand": "Карта Леониды",
        "sub": "метки без спойлеров",
        "all": "Все",
        "search": "Поиск по карте...",
        "hide_found": "Скрыть найденные",
        "found": "Найдено",
        "reset": "Сброс",
        "modern": "Листок",
        "old": "Старый вид",
        "lang_label": "EN",
        "mark": "Отметить найденным",
        "marked": "Найдено ✓",
        "open_entry": "Открыть в листке",
        "chapter": "глава",
        "screen": "Скрин",
        "empty": "Кликни по любой метке на карте, чтобы увидеть место и подсказку без спойлеров.",
        "attr": 'Карта: <a href="https://map.gtadb.org" target="_blank" rel="noopener">GTA VI Map Tiles (CC BY 4.0)</a>',
        "conf": {"confirmed": "подтверждено", "single": "одно сообщение", "rumor": "слух"},
    },
    "en": {
        "title": "GTA 6 Interactive Easter Eggs Map — LEONIDA",
        "brand": "Leonida Map",
        "sub": "spoiler-free pins",
        "all": "All",
        "search": "Search map...",
        "hide_found": "Hide found",
        "found": "Found",
        "reset": "Reset",
        "modern": "Leaflet",
        "old": "Old-school",
        "lang_label": "RU",
        "mark": "Mark as found",
        "marked": "Found ✓",
        "open_entry": "Open in leaflet",
        "chapter": "chapter",
        "screen": "Screenshot",
        "empty": "Click any pin on the map to see the spot and spoiler-free hint.",
        "attr": 'Map: <a href="https://map.gtadb.org" target="_blank" rel="noopener">GTA VI Map Tiles (CC BY 4.0)</a>',
        "conf": {"confirmed": "confirmed", "single": "one report", "rumor": "rumor"},
    },
}

MAP_CSS = """
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; height: 100%; background: #0b1622; color: #e8ecf1;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; overflow: hidden; }
.wrap { display: flex; flex-direction: column; height: 100vh; height: 100dvh; }
.top { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 8px 12px;
  background: #12161f; border-bottom: 1px solid #242b38; z-index: 20; }
.brand { font-weight: 700; font-size: 16px; color: #f4c542; white-space: nowrap; }
.brand small { display: block; font-size: 11px; font-weight: 400; color: #8c96a8; }
.filters { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
.fbtn { background: #1c222e; border: 1px solid #2d3646; color: #cdd4e0; border-radius: 6px;
  padding: 5px 9px; font-size: 12px; cursor: pointer; display: inline-flex; align-items: center; gap: 5px; }
.fbtn:hover { border-color: #4b5870; }
.fbtn.on { background: #262f40; border-color: #f4c542; color: #fff; }
.fbtn i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-left: auto; font-size: 12px; }
.tools input[type="search"] { background: #1c222e; border: 1px solid #2d3646; color: #fff;
  border-radius: 6px; padding: 5px 9px; font-size: 13px; width: 170px; outline: none; }
.tools input[type="search"]:focus { border-color: #f4c542; }
.chk { display: inline-flex; align-items: center; gap: 5px; color: #b8c1d1; cursor: pointer; user-select: none; }
.nav { display: inline-flex; gap: 6px; }
.nav a { color: #b8c1d1; text-decoration: none; border: 1px solid #2d3646; border-radius: 6px;
  padding: 5px 8px; font-size: 12px; background: #181d27; }
.nav a:hover { border-color: #f4c542; color: #fff; }

.body { position: relative; flex: 1; display: flex; min-height: 0; overflow: hidden; }
.stage { position: relative; flex: 1; overflow: hidden; background: #0b2e4a; cursor: grab; touch-action: none; user-select: none; }
.stage.drag { cursor: grabbing; }
.world { position: absolute; top: 0; left: 0; width: 3240px; height: 3600px; transform-origin: 0 0; will-change: transform; }
.world img.bg { display: block; width: 3240px; height: 3600px; pointer-events: none; user-select: none; }

.pin { position: absolute; width: 18px; height: 18px; border-radius: 50%; border: 2px solid #0b1622;
  box-shadow: 0 1px 4px rgba(0,0,0,.65); cursor: pointer; padding: 0;
  transform: translate(-50%, -50%) scale(calc(1 / var(--s, 1)));
  transition: box-shadow .15s, opacity .15s; z-index: 2; }
.pin:hover { z-index: 5; box-shadow: 0 0 0 3px rgba(255,255,255,.55); }
.pin.sel { z-index: 6; box-shadow: 0 0 0 3px #fff, 0 0 12px rgba(244,197,66,.9); }
.pin.done { opacity: .42; }
.pin::after { content: ""; position: absolute; inset: 4px; border-radius: 50%; background: rgba(0,0,0,.28); }
.pin.done::after { background: #fff; }

.zoomctrl { position: absolute; left: 12px; bottom: 28px; display: flex; flex-direction: column; gap: 4px; z-index: 10; }
.zoomctrl button { width: 34px; height: 34px; border-radius: 8px; border: 1px solid #2d3646;
  background: rgba(18,22,31,.92); color: #fff; font-size: 17px; cursor: pointer; }
.zoomctrl button:hover { border-color: #f4c542; }
.zoomctrl button.rst { font-size: 11px; font-weight: 600; }
.attr { position: absolute; left: 12px; bottom: 6px; font-size: 11px; color: #9db0c7;
  background: rgba(11,22,34,.75); padding: 2px 7px; border-radius: 4px; z-index: 10; }
.attr a { color: #c8dcf2; }

.side { width: 350px; max-width: 100%; background: #141923; border-left: 1px solid #242b38;
  padding: 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; z-index: 15; }
.side .empty { color: #8c96a8; font-size: 14px; line-height: 1.5; margin-top: 20px; }
.card-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.badge { font-size: 11px; padding: 2px 7px; border-radius: 4px; background: #202736; color: #b8c1d1; }
.close-card { background: none; border: 1px solid #2d3646; color: #b8c1d1; border-radius: 6px;
  padding: 2px 8px; cursor: pointer; font-size: 14px; display: none; }
.card h2 { margin: 0; font-size: 17px; line-height: 1.35; color: #fff; }
.card .meta { font-size: 12px; color: #8c96a8; }
.card .hint { font-size: 14px; line-height: 1.55; color: #d8dee9; background: #19202c;
  padding: 10px 12px; border-radius: 8px; border: 1px solid #252e3f; }
.card img.shot { width: 100%; border-radius: 8px; border: 1px solid #252e3f; display: block; }
.card .cap { font-size: 11px; color: #8c96a8; margin-top: 4px; }
.card .cap a { color: #9db8e0; }
.card .acts { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.btn-mark { flex: 1; padding: 9px 12px; border-radius: 8px; border: 1px solid #354156;
  background: #1e2636; color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; }
.btn-mark.on { background: #1d4d2f; border-color: #3da362; color: #c8f7d6; }
.btn-link { padding: 9px 12px; border-radius: 8px; border: 1px solid #354156;
  background: #181e2b; color: #f4c542; font-size: 13px; text-decoration: none; text-align: center; }
.btn-link:hover { border-color: #f4c542; }

@media (max-width: 820px) {
  .tools input[type="search"] { width: 130px; }
  .side { position: absolute; left: 0; right: 0; bottom: 0; width: 100%; max-height: 55vh;
    border-left: none; border-top: 1px solid #2d3646; border-radius: 14px 14px 0 0;
    box-shadow: 0 -8px 24px rgba(0,0,0,.55); display: none; }
  .side.open { display: flex; }
  .close-card { display: inline-block; }
}
"""


def render_map(
    data: dict,
    *,
    lang: str = "ru",
    map_img: str = "leonida-map.webp",
    img_prefix: str = "",
    modern_href: str = "modern.html",
    old_href: str = "index.html",
    alt_href: str = "en/map.html",
    entry_href_prefix: str = "modern.html#e-",
    need_credit: bool = True,
) -> str:
    ui = UI_STRINGS[lang]
    sec_titles = {}
    for s in data["sections"]:
        t = s["title"]
        if "." in t[:5]:
            t = t.split(".", 1)[1].strip()
        sec_titles[s["id"]] = t

    pins = []
    sec_counts: dict[str, int] = {}
    counter = 0
    for sec in data["sections"]:
        if sec.get("type") == "checklist":
            continue
        rows = [e for e in data["entries"] if e["section"] == sec["id"]]
        rows = [e for e in rows if e.get("kind", "egg") != "poi"] + [e for e in rows if e.get("kind") == "poi"]
        for e in rows:
            counter += 1
            c = e.get("coords")
            if not c:
                continue
            rel_img = e.get("image", "")
            has_img = bool(rel_img) and (not need_credit or bool(e.get("image_source")))
            pins.append({
                "n": counter,
                "id": e["id"],
                "sec": e["section"],
                "sec_name": sec_titles.get(e["section"], e["section"]),
                "color": SECTION_COLORS.get(e["section"], "#f4c542"),
                "title": e["title"],
                "hint": e["hint"],
                "conf": e["confidence"],
                "chapter": e.get("chapter"),
                "chapter_note": e.get("chapter_note", ""),
                "x": c[0],
                "y": c[1],
                "img": (img_prefix + rel_img) if has_img else "",
                "img_src": e.get("image_source") if has_img else None,
            })
            sec_counts[e["section"]] = sec_counts.get(e["section"], 0) + 1

    filter_btns = [f'<button class="fbtn on" data-sec="all">{html.escape(ui["all"])} <b>{len(pins)}</b></button>']
    for sid in ("keys", "city", "north", "water", "cars", "ultimate"):
        if sec_counts.get(sid):
            col = SECTION_COLORS.get(sid, "#f4c542")
            lbl = html.escape(sec_titles.get(sid, sid))
            filter_btns.append(
                f'<button class="fbtn" data-sec="{sid}"><i style="background:{col}"></i>{lbl} <b>{sec_counts[sid]}</b></button>'
            )

    payload = json.dumps(
        {
            "pins": pins,
            "bounds": MAP_BOUNDS,
            "ui": ui,
            "entryPrefix": entry_href_prefix,
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<meta name="theme-color" content="#0b1622">
<title>{html.escape(ui["title"])}</title>
<style>{MAP_CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div class="brand">{html.escape(ui["brand"])}<small>{html.escape(ui["sub"])} · <span id="fcnt">0</span>/{len(pins)}</small></div>
    <div class="filters">{"".join(filter_btns)}</div>
    <div class="tools">
      <input id="mq" type="search" placeholder="{html.escape(ui["search"])}" autocomplete="off">
      <label class="chk"><input id="mhide" type="checkbox"> {html.escape(ui["hide_found"])}</label>
      <nav class="nav">
        <a href="{html.escape(modern_href)}">{html.escape(ui["modern"])}</a>
        <a href="{html.escape(old_href)}">{html.escape(ui["old"])}</a>
        <a href="{html.escape(alt_href)}">{html.escape(ui["lang_label"])}</a>
      </nav>
    </div>
  </header>
  <div class="body">
    <div class="stage" id="stage">
      <div class="world" id="world">
        <img class="bg" src="{html.escape(map_img)}" alt="Leonida map" draggable="false">
      </div>
      <div class="zoomctrl">
        <button type="button" id="zin" title="+">+</button>
        <button type="button" id="zout" title="-">−</button>
        <button type="button" class="rst" id="zrst" title="{html.escape(ui["reset"])}">100%</button>
      </div>
      <div class="attr">{ui["attr"]}</div>
    </div>
    <aside class="side" id="side">
      <div class="empty">{html.escape(ui["empty"])}</div>
    </aside>
  </div>
</div>
<script>
(function() {{
  var DATA = {payload};
  var W = 3240, H = 3600, B = DATA.bounds, UI = DATA.ui;
  var stage = document.getElementById("stage"), world = document.getElementById("world"), side = document.getElementById("side");
  var mq = document.getElementById("mq"), mhide = document.getElementById("mhide"), fcnt = document.getElementById("fcnt");
  var marks = {{}};
  try {{ marks = JSON.parse(localStorage.getItem("marks") || "{{}}") || {{}}; }} catch (e) {{}}
  function isDone(id) {{ return !!(marks[id] && marks[id][0]); }}
  function toggleMark(id) {{
    marks[id] = [isDone(id) ? 0 : 1, Date.now()];
    try {{ localStorage.setItem("marks", JSON.stringify(marks)); }} catch (e) {{}}
    syncMarks();
  }}
  function updateCount() {{
    var c = 0;
    DATA.pins.forEach(function(p) {{ if (isDone(p.id)) c++; }});
    fcnt.textContent = UI.found + ": " + c;
  }}

  var scale = 1, minScale = 0.2, maxScale = 4, tx = 0, ty = 0;
  function clamp() {{
    var sw = stage.clientWidth, sh = stage.clientHeight;
    var vw = W * scale, vh = H * scale;
    var pad = 120;
    if (vw <= sw) tx = (sw - vw) / 2;
    else tx = Math.min(pad, Math.max(sw - vw - pad, tx));
    if (vh <= sh) ty = (sh - vh) / 2;
    else ty = Math.min(pad, Math.max(sh - vh - pad, ty));
  }}
  function applyTransform() {{
    clamp();
    world.style.transform = "translate(" + tx + "px," + ty + "px) scale(" + scale + ")";
    world.style.setProperty("--s", scale);
  }}
  function fit() {{
    var sw = stage.clientWidth || window.innerWidth, sh = stage.clientHeight || (window.innerHeight - 60);
    scale = Math.min(sw / W, sh / H) * 0.96;
    minScale = scale * 0.7;
    tx = (sw - W * scale) / 2;
    ty = (sh - H * scale) / 2;
    applyTransform();
  }}
  function zoomAt(factor, cx, cy) {{
    var next = Math.min(maxScale, Math.max(minScale, scale * factor));
    var r = next / scale;
    tx = cx - (cx - tx) * r;
    ty = cy - (cy - ty) * r;
    scale = next;
    applyTransform();
  }}

  var curSec = "all", curPin = null, pinEls = {{}};
  function esc(s) {{
    return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }}
  DATA.pins.forEach(function(p) {{
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pin";
    btn.title = "#" + p.n + " " + p.title;
    btn.style.left = ((p.x - B.minX) / B.width * W) + "px";
    btn.style.top = ((p.y - B.minY) / B.height * H) + "px";
    btn.style.background = p.color;
    btn.addEventListener("click", function(ev) {{
      ev.stopPropagation();
      selectPin(p);
    }});
    world.appendChild(btn);
    pinEls[p.id] = btn;
  }});

  function selectPin(p) {{
    if (curPin && pinEls[curPin.id]) pinEls[curPin.id].classList.remove("sel");
    curPin = p;
    pinEls[p.id].classList.add("sel");
    side.classList.add("open");
    renderCard(p);
  }}
  function renderCard(p) {{
    var done = isDone(p.id);
    var ch = p.chapter ? " · " + UI.chapter + " " + p.chapter + (p.chapter_note ? " (" + esc(p.chapter_note) + ")" : "") : "";
    var shot = "";
    if (p.img) {{
      var cap = p.img_src ? '<div class="cap">' + esc(UI.screen) + ': <a href="' + esc(p.img_src.url) + '" target="_blank" rel="noopener">' + esc(p.img_src.name) + '</a></div>' : '';
      shot = '<a href="' + esc(p.img) + '" target="_blank"><img class="shot" src="' + esc(p.img) + '" alt=""></a>' + cap;
    }}
    side.innerHTML =
      '<div class="card">' +
      '<div class="card-top"><span class="badge">#' + p.n + ' · ' + esc(p.sec_name) + '</span>' +
      '<button type="button" class="close-card" id="cclose">✕</button></div>' +
      '<h2>' + esc(p.title) + '</h2>' +
      '<div class="meta">' + esc(UI.conf[p.conf] || p.conf) + ch + '</div>' +
      '<div class="hint">' + esc(p.hint) + '</div>' +
      shot +
      '<div class="acts">' +
      '<button type="button" class="btn-mark' + (done ? ' on' : '') + '" id="cmark">' + esc(done ? UI.marked : UI.mark) + '</button>' +
      '<a class="btn-link" href="' + esc(DATA.entryPrefix + p.id) + '">' + esc(UI.open_entry) + '</a>' +
      '</div></div>';
    document.getElementById("cmark").addEventListener("click", function() {{ toggleMark(p.id); renderCard(p); }});
    document.getElementById("cclose").addEventListener("click", function() {{ side.classList.remove("open"); }});
  }}

  function syncMarks() {{
    var hide = mhide.checked;
    var q = mq.value.trim().toLowerCase();
    DATA.pins.forEach(function(p) {{
      var el = pinEls[p.id];
      var done = isDone(p.id);
      el.classList.toggle("done", done);
      var okSec = (curSec === "all" || p.sec === curSec);
      var okHide = !(hide && done);
      var okQ = !q || (p.title + " " + p.hint).toLowerCase().indexOf(q) >= 0;
      el.style.display = (okSec && okHide && okQ) ? "" : "none";
    }});
    updateCount();
  }}

  document.querySelectorAll(".fbtn").forEach(function(b) {{
    b.addEventListener("click", function() {{
      document.querySelectorAll(".fbtn").forEach(function(x) {{ x.classList.remove("on"); }});
      b.classList.add("on");
      curSec = b.getAttribute("data-sec");
      syncMarks();
    }});
  }});
  mq.addEventListener("input", syncMarks);
  mhide.addEventListener("change", syncMarks);

  // Pan & zoom (mouse + touch)
  var dragging = false, sx = 0, sy = 0, stx = 0, sty = 0;
  stage.addEventListener("mousedown", function(e) {{
    if (e.target.closest(".pin") || e.target.closest(".zoomctrl")) return;
    dragging = true; stage.classList.add("drag");
    sx = e.clientX; sy = e.clientY; stx = tx; sty = ty;
  }});
  window.addEventListener("mousemove", function(e) {{
    if (!dragging) return;
    tx = stx + (e.clientX - sx); ty = sty + (e.clientY - sy);
    applyTransform();
  }});
  window.addEventListener("mouseup", function() {{ dragging = false; stage.classList.remove("drag"); }});
  stage.addEventListener("wheel", function(e) {{
    e.preventDefault();
    var rect = stage.getBoundingClientRect();
    zoomAt(e.deltaY < 0 ? 1.18 : 1 / 1.18, e.clientX - rect.left, e.clientY - rect.top);
  }}, {{ passive: false }});

  var pts = [], lastDist = 0;
  stage.addEventListener("touchstart", function(e) {{
    if (e.target.closest(".pin") || e.target.closest(".zoomctrl")) return;
    pts = Array.prototype.slice.call(e.touches);
    if (pts.length === 1) {{ stx = tx; sty = ty; sx = pts[0].clientX; sy = pts[0].clientY; }}
    if (pts.length === 2) {{
      lastDist = Math.hypot(pts[0].clientX - pts[1].clientX, pts[0].clientY - pts[1].clientY);
    }}
  }}, {{ passive: true }});
  stage.addEventListener("touchmove", function(e) {{
    if (e.touches.length === 1 && pts.length === 1) {{
      e.preventDefault();
      tx = stx + (e.touches[0].clientX - sx); ty = sty + (e.touches[0].clientY - sy);
      applyTransform();
    }} else if (e.touches.length === 2) {{
      e.preventDefault();
      var d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
      if (lastDist > 0) {{
        var rect = stage.getBoundingClientRect();
        var cx = (e.touches[0].clientX + e.touches[1].clientX) / 2 - rect.left;
        var cy = (e.touches[0].clientY + e.touches[1].clientY) / 2 - rect.top;
        zoomAt(d / lastDist, cx, cy);
      }}
      lastDist = d;
    }}
  }}, {{ passive: false }});
  stage.addEventListener("touchend", function(e) {{ pts = Array.prototype.slice.call(e.touches); if (pts.length < 2) lastDist = 0; }});

  document.getElementById("zin").addEventListener("click", function() {{ zoomAt(1.3, stage.clientWidth / 2, stage.clientHeight / 2); }});
  document.getElementById("zout").addEventListener("click", function() {{ zoomAt(1 / 1.3, stage.clientWidth / 2, stage.clientHeight / 2); }});
  document.getElementById("zrst").addEventListener("click", fit);
  window.addEventListener("resize", applyTransform);

  fit();
  syncMarks();
}})();
</script>
</body>
</html>
"""
