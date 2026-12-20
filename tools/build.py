#!/usr/bin/env python3
"""Сборка листка пасхалок ЛЕОНИДЫ.

    python tools/build.py check     # проверить данные
    python tools/build.py build     # собрать out/*.html и out/*.txt
    python tools/build.py new "Название" city   # напечатать заготовку записи

Только стандартная библиотека. Без внешних зависимостей и без сети.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skin5  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "entries.json"
OUT = ROOT / "out"

# Игры листка: у каждой свой файл данных и своя папка на сайте. Первая лежит в корне docs/.
# Номера записей (id) общие на весь сайт: по ним хранятся отметки «найдено».
GAMES = {
    "Grand Theft Auto VI": {"key": "gta6", "data": DATA, "short": "GTA 6", "ru": "ГТА 6", "file": "GTA%20VI",
                            "platforms": "PS5 / Xbox Series", "dir": "", "out": "leonida_easter_eggs", "lists": "Сканы WAiNK",
                            "brand": "LEONIDA", "host": ".narod.ru", "best": "Internet Explorer 6.0 при разрешении 1024x768",
                            "cnt": ("1024x768", "IE 6.0"), "color": ("#003366", "#1d5674"), "skin": ("", "", "")},
    "Grand Theft Auto V": {"key": "gta5", "data": ROOT / "data" / "gta5.json", "short": "GTA 5", "ru": "ГТА 5", "file": "GTA%20V",
                           "platforms": "PS3 / PS4 / PS5 / Xbox / PC", "dir": "gta5", "out": "gta5_easter_eggs", "lists": "Собирательство",
                           "brand": "LOS SANTOS", "host": ".ucoz.ru", "best": "Google Chrome при разрешении 1920x1080",
                           "cnt": ("1920x1080", "Full HD"), "color": ("#0c0d0f", "#0c0d0f"), "skin": (skin5.OLD, skin5.MODERN, skin5.MODERN_PRINT)},
}


def game_of(data: dict) -> dict:
    """Настройки игры по meta.game."""
    return GAMES[data["meta"]["game"]]


def has_section(data: dict, sid: str) -> bool:
    return any(s["id"] == sid for s in data["sections"])


WAINK_HINT = "Только пешком: рядом телефон завибрирует. Зажми крестовину вверх, открой WAiNK и наведи камеру. 100 сканов из 108 дают трофей."


def list_hint(sec: dict) -> str:
    """Пояснение над чек-листом и его источники."""
    src = ", ".join(f'<a href="{esc(s["url"])}">{esc(s["name"])}</a>' for s in sec.get("sources", []))
    return esc(sec.get("hint", WAINK_HINT)) + (f" Источники: {src}." if src else "")


def load_polls(data: dict) -> list:
    """Опросы этой игры; свои вопросы стоят перед общими для двух игр."""
    path = ROOT / "data" / "polls.json"
    if not path.is_file():
        return []
    key = game_of(data)["key"]
    polls = [p for p in json.loads(path.read_text(encoding="utf-8")) if key in p["games"]]
    return polls if key == "gta6" else sorted(polls, key=lambda p: len(p["games"]))

CONFIDENCE_TAGS = {"confirmed": "●", "single": "○", "rumor": "◇"}
KINDS = ("egg", "poi")
POI_TITLE = "Отсылки: прийти и посмотреть"
# Разделы-справки: их не «находят», галочки там не нужны.
NO_MARK = {"cheats", "controls"}
CONFIDENCE_NAMES = {"confirmed": "подтверждено", "single": "одно сообщение", "rumor": "слух"}

# Слова, которые почти всегда означают, что автор описывает награду, а не путь к ней.
SPOILER_WORDS = [
    "награда", "награду", "получишь", "получите", "выдаст", "окажется",
    "сюрприз", "спойлер", "в итоге ты", "в конце ты",
]

SITE_CSS = """
  body { margin: 0; padding: 12px 0; background: #6b8eb3; font: 11px/1.4 Verdana, Tahoma, Arial, sans-serif; color: #000; }
  a { color: #0000cc; } a:visited { color: #551a8b; } a:hover { color: #cc0000; }
  table { border-collapse: collapse; }
  .main { width: 800px; margin: 0 auto; background: #fff; border: 1px solid #003366; }
  .top { background: #003366; padding: 10px 12px 8px; border-bottom: 3px solid #ffcc00; }
  .logo { font: bold 30px "Arial Black", Arial, sans-serif; color: #ffcc00; text-shadow: 2px 2px 0 #000; letter-spacing: -1px; }
  .logo span { color: #fff; }
  .logo small { font: bold 12px Verdana, sans-serif; color: #9fc3e6; text-shadow: none; letter-spacing: 0; }
  .slogan { color: #cfe0f2; font-size: 11px; margin-top: 2px; }
  .navbar { background: #336699; padding: 4px 8px; border-bottom: 1px solid #003366; }
  .navbar a { color: #fff; font-weight: bold; text-decoration: none; } .navbar a:hover { text-decoration: underline; color: #ffcc00; }
  .navbar span { color: #9fc3e6; padding: 0 3px; }
  .ticker { background: #ffffcc; border-bottom: 1px solid #cccc99; padding: 2px 6px; font-size: 11px; }
  .ticker b { color: #cc0000; }
  .left { width: 172px; background: #dde5ee; border-right: 1px solid #99aacc; padding: 8px 6px; vertical-align: top; }
  .box { border: 1px solid #6688aa; background: #f5f8fb; margin-bottom: 8px; }
  .box .bt { background: #336699; color: #fff; font-weight: bold; padding: 2px 5px; }
  .box .bb { padding: 4px 5px; }
  .po { display: block; margin: 3px 0 0; } .po b { float: right; } .po input { margin: 0 3px 0 0; vertical-align: -2px; }
  .bar { height: 7px; background: #fff; border: 1px solid #6688aa; margin-top: 1px; }
  .bar i { display: block; height: 100%; background: #336699; }
  .pt { margin-top: 4px; font-size: 10px; color: #555; }
  .btnv { display: inline-block; margin-top: 4px; padding: 1px 6px; background: #e0e8f0; border: 2px outset #c0c8d8;
          color: #000; text-decoration: none; font-size: 10px; }
  .cnt { display: inline-block; width: 86px; height: 29px; border: 1px solid #000; font: 9px/1.1 Verdana, sans-serif;
         text-align: center; margin: 2px 0; overflow: hidden; vertical-align: top; }
  .cnt b { display: block; font-size: 10px; }
  .cnt.c1 { background: #000; color: #0f0; } .cnt.c2 { background: #ffcc00; color: #003366; }
  .content { padding: 8px 12px 12px; vertical-align: top; }
  .crumbs { font-size: 10px; margin-bottom: 6px; }
  h1 { font: bold 16px Verdana, sans-serif; color: #003366; margin: 4px 0; }
  .info { font-size: 10px; color: #555; margin-bottom: 6px; }
  .intro { margin: 0 0 8px; padding: 5px 7px; background: #f0f4f8; border: 1px dashed #99aacc; }
  .news { margin: 0 0 8px; padding: 5px 7px; background: #ffffe0; border: 1px solid #cc9; } .news ul { margin: 3px 0 0 18px; padding: 0; }
  .codes { width: 100%; margin: 10px 0 2px; border: 1px solid #99aacc; }
  .codes th, .codes td { border: 1px solid #99aacc; padding: 3px 5px; vertical-align: top; text-align: left; }
  .codes .sech { background: #003366; color: #ffcc00; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; }
  .codes .colh { background: #e0e8f0; font-size: 10px; color: #333; }
  .codes .sub { background: #fff3cc; font-weight: bold; color: #664400; }
  .codes tr.r1 td { background: #f0f4f8; }
  .codes td.k { width: 38%; font-weight: bold; }
  .tag { color: #336699; }
  .code { font-weight: bold; color: #cc0000; }
  .new { color: #fff; background: #cc0000; font: bold 9px Verdana, sans-serif; padding: 0 3px; margin-left: 3px;
         animation: blink .8s steps(1) 3; }
  @keyframes blink { 50% { visibility: hidden; } }
  .th { float: right; margin: 0 0 3px 6px; text-align: center; font-size: 9px; color: #555; }
  .th img { display: block; width: 150px; border: 1px solid #000; }
  .up { text-align: right; font-size: 10px; }
  .map { width: 100%; border: 1px solid #000; display: block; }
  .ci { font-family: "Courier New", monospace; }
  .foot { background: #003366; color: #cfe0f2; font-size: 10px; text-align: center; padding: 6px; border-top: 3px solid #ffcc00; }
  .foot a { color: #ffcc00; }
  details { margin-top: 10px; font-size: 10px; }
  summary { cursor: pointer; color: #cc0000; font-weight: bold; }
  #lb { display: none; position: fixed; left: 0; top: 0; right: 0; bottom: 0; background: rgba(0, 0, 0, .8); z-index: 99;
        text-align: center; overflow: auto; }
  #lb.on { display: block; }
  #lb .fr { display: inline-block; margin: 40px auto 20px; background: #fff; padding: 10px 10px 6px; border: 1px solid #666;
            max-width: 92%; text-align: left; }
  #lb img { display: block; max-width: 100%; max-height: 78vh; }
  #lb .lc { font-size: 11px; padding-top: 6px; color: #333; }
  #lb .lx { float: right; font-weight: bold; color: #cc0000; cursor: pointer; text-decoration: none; }
  .th img, .map { cursor: zoom-in; }
  .msearch, .totop { display: none; }
  .mk { width: 15px; height: 15px; padding: 0; margin: 0 5px 0 0; vertical-align: -3px; background: #fff; border: 2px inset #c0c8d8;
        font: bold 13px/10px Verdana, sans-serif; color: #cc0000; cursor: pointer; }
  .mk[aria-checked="true"]:before { content: "\\2713"; }
  .codes tr.done td { color: #777; } .codes tr.done td.k { text-decoration: line-through; }
  .hidedone .codes tr.done { display: none !important; }
  #mk { display: none; position: fixed; inset: 0; z-index: 100; background: rgba(0, 0, 0, .6); overflow: auto; padding: 24px 12px; }
  #mk.on { display: block; }
  .mkbox { max-width: 360px; margin: 0 auto; background: #f5f8fb; border: 2px solid #003366; padding: 12px; font-size: 12px; }
  .mkt { display: block; background: #336699; color: #fff; padding: 3px 6px; margin: -12px -12px 8px; }
  .mkcode { font: bold 22px "Courier New", monospace; letter-spacing: 2px; text-align: center; user-select: all; }
  .mkbox input { font: 16px "Courier New", monospace; width: 150px; text-transform: uppercase; }
  .mkbox button { margin: 2px 0; padding: 4px 10px; }
  .codes tr:target td { background: #fff3a8; }
  /* телефон: одна колонка, поиск сверху, крупные кнопки, записи карточками «название, под ним что делать» */
  @media (max-width: 820px) {
    html { scroll-behavior: smooth; }
    body { padding: 0; font-size: 16px; line-height: 1.5; -webkit-text-size-adjust: 100%; }
    .main { display: flex; flex-direction: column; width: 100%; border: 0; }
    .main > tbody, .main > tbody > tr, .main > tbody > tr > td.left { display: contents; }
    .main > tbody > tr > td { display: block; width: auto; }
    .top { order: 1; } .navbar { order: 2; } .ticker { order: 3; font-size: 13px; }
    .main > tbody > tr > td.navbar { white-space: nowrap; overflow-x: auto; padding: 0 8px; line-height: 44px; font-size: 15px; scrollbar-width: none; }
    .main > tbody > tr > td.msearch { display: block; order: 4; position: sticky; top: 0; z-index: 5; background: #336699; padding: 8px 10px; }
    .msearch input { width: 100%; box-sizing: border-box; height: 40px; font: 16px Verdana, sans-serif; padding: 4px 10px; border: 2px inset #c0c8d8; border-radius: 0; }
    .msearch .none { display: none; color: #fff; font-size: 14px; padding-top: 6px; }
    .left > .box.secs { order: 5; }
    .content { order: 6; display: block; width: auto; padding: 8px 10px; min-width: 0; }
    .left > * { order: 7; margin-left: 10px; margin-right: 10px; }
    .left > .box.marks { order: 5; margin-top: 8px; font-size: 15px; }
    .box.marks label { display: block; padding: 6px 0; } .box.marks input { width: 20px; height: 20px; vertical-align: -5px; }
    .mk { width: 28px; height: 28px; margin-right: 8px; vertical-align: -8px; font-size: 22px; line-height: 22px; }
    .mkbox { font-size: 16px; } .mkbox button { padding: 10px 14px; font-size: 15px; } .mkbox input { height: 38px; width: 180px; }
    .left > .cnt { align-self: flex-start; }
    .foot { order: 8; font-size: 13px; line-height: 2; padding-bottom: 70px; }
    .logo { font-size: 26px; } .slogan { font-size: 13px; }
    .left > .box.secs { margin: 8px 10px 0; }
    .secs .bb { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; padding: 6px; }
    .secs .si { display: flex; align-items: center; gap: 4px; min-height: 46px; background: #fff; border: 2px outset #c0c8d8; padding: 2px 6px; font-size: 13px; line-height: 1.25; }
    .secs .si a { flex: 1; align-self: stretch; display: flex; align-items: center; text-decoration: none; }
    .crumbs, .secs .ar, .up { display: none; }
    h1 { font-size: 19px; }
    .codes, .codes > tbody, .codes tr, .codes td, .codes th { display: block; width: auto; }
    .codes { border: 0; scroll-margin-top: 56px; margin-bottom: 18px; }
    .codes .colh { display: none; }
    .codes .sech { font-size: 14px; position: sticky; top: 56px; z-index: 2; }
    .codes td.k { width: auto; border-bottom: 0; padding: 10px 10px 0; font-size: 16px; }
    .codes td.k + td { border-top: 0; padding: 4px 10px 12px; }
    .codes td { border-width: 1px; overflow-wrap: anywhere; }
    .codes tr { margin-bottom: 8px; scroll-margin-top: 96px; }
    .codes.chap td.k { border: 1px solid #99aacc; padding: 12px 10px; cursor: pointer; }
    .codes.chap td.k:after { content: " [показать]"; font-weight: normal; color: #0000cc; }
    .codes.chap tr.open td.k:after { content: " [скрыть]"; }
    .codes.chap td.k + td { display: none; line-height: 2.2; border: 1px solid #99aacc; }
    .codes.chap tr.open td.k + td { display: block; }
    .th { float: none; margin: 0 0 8px; font-size: 12px; } .th img { width: auto; max-width: 100%; max-height: 240px; margin: 0 auto; }
    details { font-size: 14px; } summary { padding: 10px 0; }
    .po { padding: 8px 0; font-size: 15px; } .po input { width: 20px; height: 20px; vertical-align: -5px; }
    .btnv { font-size: 15px; padding: 8px 16px; }
    .totop { display: block; position: fixed; right: 10px; bottom: calc(10px + env(safe-area-inset-bottom, 0px)); z-index: 20; background: #003366;
             color: #ffcc00; border: 2px outset #6688aa; font: bold 14px Verdana, sans-serif; padding: 12px 14px; text-decoration: none; }
    .totop:visited { color: #ffcc00; }
    #lb .lx { padding: 8px 0 8px 14px; }
  }
"""


def load_data(path: Path = DATA) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def validate(data: dict, strict: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    meta = data.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta: отсутствует или не объект")
        meta = {}
    for key in ("title", "subtitle", "issue", "date", "game", "intro"):
        if key not in meta:
            errors.append(f"meta: нет поля {key}")
    if meta.get("game") not in GAMES:
        errors.append(f"meta.game: неизвестная игра {meta.get('game')!r}, см. GAMES в tools/build.py")
    if not isinstance(meta.get("issue"), int):
        errors.append("meta.issue: должно быть целым числом")

    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        errors.append("sections: нужен непустой список")
        sections = []
    section_ids = []
    for i, sec in enumerate(sections):
        sid = sec.get("id")
        if not sid:
            errors.append(f"sections[{i}]: нет id")
            continue
        if not re.fullmatch(r"[a-z0-9-]+", sid):
            errors.append(f"sections[{i}].id: только a-z, 0-9 и дефис")
        if sid in section_ids:
            errors.append(f"sections: повторяется id {sid}")
        section_ids.append(sid)
        if not sec.get("title"):
            errors.append(f"sections[{i}]: нет title")

    checklists = data.get("checklists", {})
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        errors.append("entries: нужен непустой список")
        entries = []

    seen_ids = set()
    for i, e in enumerate(entries):
        where = f"entries[{i}] ({e.get('id', '?')})"
        for key in ("id", "section", "title", "hint", "confidence", "sources", "added", "added_by"):
            if key not in e:
                errors.append(f"{where}: нет поля {key}")
        eid = e.get("id", "")
        if eid in seen_ids:
            errors.append(f"{where}: повторяется id")
        seen_ids.add(eid)
        if not re.fullmatch(r"[a-z0-9-]+", str(eid)):
            errors.append(f"{where}: id только из a-z, 0-9 и дефиса")
        if e.get("section") not in section_ids:
            errors.append(f"{where}: неизвестная секция {e.get('section')!r}")
        conf = e.get("confidence")
        if conf not in CONFIDENCE_TAGS:
            errors.append(f"{where}: confidence должен быть confirmed / single / rumor")
        sources = e.get("sources")
        if not isinstance(sources, list):
            errors.append(f"{where}: sources должен быть списком")
            sources = []
        for j, src in enumerate(sources):
            if not isinstance(src, dict) or not src.get("name") or not src.get("url"):
                errors.append(f"{where}: sources[{j}] нужен name и url")
        if conf == "confirmed" and len(sources) < 2:
            msg = f"{where}: confirmed требует минимум 2 источника, есть {len(sources)}"
            (errors if strict else warnings).append(msg)
        if conf == "single" and len(sources) != 1:
            warnings.append(f"{where}: single обычно требует ровно 1 источник, есть {len(sources)}")

        hint = str(e.get("hint", ""))
        if len(hint) > 400:
            errors.append(f"{where}: hint длиннее 400 символов")
        if len(str(e.get("title", ""))) > 80:
            errors.append(f"{where}: title длиннее 80 символов")
        low = hint.lower()
        for word in SPOILER_WORDS:
            if word in low:
                warnings.append(f"{where}: в hint слово «{word}» — похоже на описание награды")
        if not hint.strip():
            errors.append(f"{where}: пустой hint")
        if "chapter" in e and not (isinstance(e["chapter"], int) and e["chapter"] >= 1):
            errors.append(f"{where}: chapter должен быть целым числом от 1")
        if e.get("kind", "egg") not in KINDS:
            errors.append(f"{where}: kind должен быть egg или poi")
        if e.get("image") and not e.get("image_source"):
            warnings.append(f"{where}: у картинки нет image_source, на сайт она не попадёт")
        if e.get("image") and not (ROOT / e["image"]).is_file():
            warnings.append(f"{where}: нет файла картинки {e['image']}, в листок не попадёт")
        if "coords" in e:
            c = e["coords"]
            if (not isinstance(c, list) or len(c) != 2
                    or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in c)):
                errors.append(f"{where}: coords должен быть массивом [x, y] из двух чисел")
            elif not (128 <= c[0] <= 704 and 160 <= c[1] <= 800):
                errors.append(f"{where}: coords вне границ карты Леониды ({c[0]}, {c[1]})")

    for sec in sections:
        if sec.get("image") and not (ROOT / sec["image"]).is_file():
            warnings.append(f"sections ({sec.get('id')}): нет файла картинки {sec['image']}, в листок не попадёт")

    for sec in sections:
        if sec.get("hint") and sec.get("type") == "checklist" and not sec.get("sources"):
            errors.append(f"sections ({sec.get('id')}): у чек-листа нет sources")
    for sid, items in checklists.items():
        if sid not in section_ids:
            errors.append(f"checklists: секции {sid} нет в sections")
        if not isinstance(items, list):
            errors.append(f"checklists.{sid}: должен быть список строк")

    for sec in sections:
        if sec.get("type") == "checklist" and sec["id"] not in checklists:
            errors.append(f"sections: у checklist-секции {sec['id']} нет данных в checklists")

    return errors, warnings


def numbered_entries(data: dict) -> list[tuple[int, dict]]:
    result: list[tuple[int, dict]] = []
    counter = 0
    for sec in data["sections"]:
        if sec.get("type") == "checklist":
            continue
        rows = [e for e in data["entries"] if e["section"] == sec["id"]]
        # сначала пасхалки с действием, потом точки интереса
        rows.sort(key=lambda e: e.get("kind", "egg") == "poi")
        for e in rows:
            counter += 1
            result.append((counter, e))
    return result


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


POLL_JS = """
<script>
(function () {
  var R = "Dee0n/leonida-eggs", OWNER = "Dee0n";
  function h(t) { var d = document.createElement("div"); d.textContent = t; return d.innerHTML; }
  var r = document.getElementById("rnd");
  if (r && window.POOL && POOL.length) {
    var p = POOL[Math.floor(Math.random() * POOL.length)];
    r.innerHTML = '<a href="#e-' + p[0] + '">' + h(p[1]) + '</a>';
  }
  // NEW!: при первом визите - добавленное за последние дни (сервер уже пометил),
  // дальше - только то, что появилось после прошлого визита
  var LV = null;
  try { LV = localStorage.getItem("lastVisit"); } catch (e) {}
  var today = new Date().toISOString().slice(0, 10);
  Array.prototype.forEach.call(document.querySelectorAll("[data-added]"), function (tr) {
    var add = tr.getAttribute("data-added"), mark = tr.querySelector(".new");
    if (!LV) return;
    if (add > LV && !mark) {
      mark = document.createElement("span"); mark.className = "new"; mark.textContent = document.documentElement.getAttribute("data-theme") === "modern" ? "новое" : "NEW!";
      tr.querySelector(".k").appendChild(mark);
    } else if (add <= LV && mark) { mark.parentNode.removeChild(mark); }
  });
  if (LV !== today) { try { localStorage.setItem("lastVisit", today); } catch (e) {} }
  // увеличение скринов на той же странице: фон темнеет, картинка по центру
  var lb = document.createElement("div");
  lb.id = "lb";
  lb.innerHTML = '<div class="fr"><img alt=""><div class="lc"><a class="lx" href="#">Закрыть [X]</a><span></span></div></div>';
  document.body.appendChild(lb);
  function lbClose() { lb.className = ""; lb.querySelector("img").src = ""; }
  lb.onclick = function (ev) { if (ev.target === lb || ev.target.className === "lx") { ev.preventDefault(); lbClose(); } };
  document.addEventListener("keydown", function (ev) { if (ev.key === "Escape") lbClose(); });
  Array.prototype.forEach.call(document.querySelectorAll("a.zoom"), function (a) {
    a.onclick = function (ev) {
      ev.preventDefault();
      var cap = a.parentNode.querySelector("a:not(.zoom)");
      lb.querySelector("img").src = a.getAttribute("href");
      lb.querySelector(".lc span").innerHTML = cap ? "Скрин: " + cap.outerHTML : "";
      lb.className = "on";
    };
  });
  var API = "__POLLS_API__";
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function req(path, body) {
    var ctl = window.AbortController ? new AbortController() : null;
    var t = setTimeout(function () { if (ctl) ctl.abort(); }, 15000);
    var opt = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
    if (ctl) opt.signal = ctl.signal;
    return fetch(API + path, opt).then(function (x) { clearTimeout(t); return x.ok ? x.json() : null; })
      .catch(function () { clearTimeout(t); return null; });
  }
  var boxes = Array.prototype.slice.call(document.querySelectorAll(".poll[data-poll]"));
  var all = null;
  try { all = JSON.parse(ls("poll-cache") || "null"); } catch (e) {}
  var ready = [];
  boxes.forEach(function (box) {
    var id = box.getAttribute("data-poll"), n = +box.getAttribute("data-n");
    var labels = Array.prototype.map.call(box.querySelectorAll(".po"), function (l) { return l.textContent.trim(); });
    var pr = box.querySelector(".pr"), pa = box.querySelector(".pa");
    var shown = false, note = "";
    function results(v) {
      if (!v || v.length !== n) return;
      var tot = v.reduce(function (a, b) { return a + b; }, 0), out = "";
      v.forEach(function (c, i) {
        var pc = tot ? Math.round(c * 100 / tot) : 0;
        out += '<div class="po">' + h(labels[i]) + ' <b>' + pc + '%</b><div class="bar"><i style="width:' + pc + '%"></i></div></div>';
      });
      pr.innerHTML = out;
      pa.innerHTML = '<div class="pt">Всего ответов: ' + tot + (note ? "<br>" + note : "") + "</div>";
      shown = true;
    }
    function vote(opt) {
      note = "Спасибо, ваш голос учтён!";
      var v = all && all[id] ? all[id].slice() : null;
      if (v) { v[opt]++; results(v); } else { pa.innerHTML = '<div class="pt">' + note + '<br>Результаты загружаются...</div>'; }
      req("/vote", { poll: id, option: opt }).then(function (r) {
        if (!r) { ls("poll-pending-" + id, String(opt)); return; }
        ls("poll-pending-" + id, "");
        results(r.results);
      });
    }
    var pending = ls("poll-pending-" + id);
    var voted = ls("poll-" + id) !== null;
    ready.push(function (data) {
      if ((voted || shown) && data && data[id]) results(data[id]);
    });
    if (pending) { vote(+pending); return; }
    if (voted) {
      note = "Вы уже голосовали.";
      if (all && all[id]) results(all[id]); else pa.innerHTML = '<div class="pt">' + note + '<br>Результаты загружаются...</div>';
      return;
    }
    box.querySelector(".vote").onclick = function () {
      var r = box.querySelector("input:checked");
      if (!r) { alert("Выберите вариант ответа!"); return; }
      ls("poll-" + id, r.value);
      vote(+r.value);
    };
    box.querySelector(".res").onclick = function (ev) {
      ev.preventDefault();
      if (all && all[id]) results(all[id]); else { shown = true; pa.innerHTML = '<div class="pt">Загрузка...</div>'; }
    };
  });
  if (boxes.length) req("/results").then(function (data) {
    if (!data) return;
    all = data; ls("poll-cache", JSON.stringify(data));
    ready.forEach(function (f) { f(data); });
  });
  var st = document.getElementById("stars");
  if (st) fetch("https://api.github.com/repos/" + R).then(function (x) { return x.json(); })
    .then(function (j) { if (j.stargazers_count !== undefined) st.firstChild.innerHTML = "&#9733; " + j.stargazers_count; })
    .catch(function () {});
})();
</script>
"""


def chapter_groups(data: dict) -> list[tuple[str, list[dict]]]:
    """Записи, которые зависят от главы, сгруппированные по главам; в конце читы (после финала)."""
    by: dict[int, list[dict]] = {}
    for _n, e in numbered_entries(data):
        if e.get("chapter"):
            by.setdefault(int(e["chapter"]), []).append(e)
    out = [(f"Глава {k}", by[k]) for k in sorted(by)]
    cheats = [e for _n, e in numbered_entries(data) if e["section"] == "cheats"]
    how = next((e for e in cheats if e["id"] == "cheat-how"), None)
    if how:
        n = len(cheats) - 1
        out.append(("После финала", [dict(how, title="Читы: как вводить", chapter_note=f"и все {n} известных кодов в разделе читов")]))
    return out


def chapter_item(e: dict) -> str:
    note = f" ({esc(e['chapter_note'])})" if e.get("chapter_note") else ""
    return f'<a href="#e-{esc(e["id"])}">{iconize(esc(e["title"]))}</a>{note}'


def news_html(meta: dict, cls: str = "news") -> str:
    """Блок «Что нового в выпуске» из meta.news; пусто, если его нет."""
    items = meta.get("news") or []
    if not items:
        return ""
    lis = "".join(f"<li>{esc(x)}</li>" for x in items)
    return f'<div class="{cls}"><b>{esc(meta.get("news_title", "Что нового"))}</b><ul>{lis}</ul></div>\n'


def _new_ids(data: dict, days: int = 2) -> set[str]:
    """Записи, добавленные за последние days дней от meta.date — помечаются NEW!"""
    from datetime import date, timedelta
    try:
        ref = date.fromisoformat(str(data["meta"]["date"]))
    except ValueError:
        return set()
    out = set()
    for e in data["entries"]:
        try:
            if ref - date.fromisoformat(str(e.get("added", ""))) < timedelta(days=days):
                out.add(e["id"])
        except ValueError:
            pass
    return out


def mk_btn(id_: str) -> str:
    return f'<button type="button" class="mk" role="checkbox" aria-label="Найдено" data-mark="{esc(id_)}"></button>'


def render_html(data: dict, links: dict | None = None, img_prefix: str = "../",
                need_credit: bool = False, print_href: str = "") -> str:
    """Обычная версия: сайт с кодами середины 2000-х (таблицы, меню слева, бегущая строка)."""
    links = links or {}
    meta = data["meta"]
    numbered = numbered_entries(data)
    by_section: dict[str, list[tuple[int, dict]]] = {}
    for num, e in numbered:
        by_section.setdefault(e["section"], []).append((num, e))
    fresh = _new_ids(data)
    y, m, d = str(meta["date"]).split("-")

    def lnk(name: str, text: str | None = None) -> str:
        href = links.get(name, "#")
        return f'<a href="{esc(href)}">{esc(text or name)}</a>'

    def thumb(item: dict) -> str:
        rel = item.get("image", "")
        if not rel or not (ROOT / rel).is_file():
            return ""
        src = item.get("image_source")
        if need_credit and not src:
            return ""
        url = f"{img_prefix}{esc(rel)}"
        cap = f'Скрин: <a href="{esc(src["url"])}">{esc(src["name"])}</a><br>' if src else ""
        return (f'<div class="th"><a class="zoom" href="{url}" target="_blank"><img src="{url}" alt="" loading="lazy"></a>'
                f'{cap}(нажми для увеличения)</div>')

    title = f"Коды к игре {meta['game']} :: {game_of(data)['brand']}-CHEATS"
    P: list[str] = []
    add = P.append
    add('<!DOCTYPE html>\n<html lang="ru" data-theme="old">\n<head>\n<meta charset="utf-8">\n')
    add('<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="' + game_of(data)["color"][0] + '">')
    add(f"<title>{esc(title)}</title>\n{THEME_JS}<style>{SITE_CSS}{BTN_CSS}{game_of(data)["skin"][0]}</style>\n</head>\n<body>\n<a name=\"top\"></a>\n")
    add('<table class="main"><tr><td colspan="2" class="top">'
        f'<div class="logo">{game_of(data)["brand"]}<span>-CHEATS</span> <small>{game_of(data)["host"]}</small></div>'
        '<div class="slogan">Коды, секреты и пасхалки к ' + game_of(data)["ru"] + '. Без спойлеров.</div></td></tr>\n')
    nav = [lnk("Главная"), lnk("Пасхалки")]
    nav += [lnk(n, t) for n, t, sid in (("Машины", None, "cars"), ("Ultimate", "Бонусы Ultimate", "ultimate"), ("Читы", None, "cheats"))
            if has_section(data, sid)]
    nav.append('<a href="#" data-mopen>Мои отметки</a>')
    if has_section(data, "controls"):
        nav.append(lnk("Кнопки", "Управление"))
    nav += [lnk("Версия для печати"), lnk("Файлы", "Скачать PDF"), lnk("Форум"), lnk("Гостевая книга")]
    if links.get("Карта"):
        nav.insert(2, f'<a href="{esc(links["Карта"])}" style="color:#00ffcc">Карта</a>')
    if links.get("Другая игра"):
        text, href = links["Другая игра"]
        nav.insert(1, f'<a href="{esc(href)}" style="color:#ffcc00">{esc(text)}</a>')
    if links.get("Современная версия"):
        nav.append(f'<a href="{esc(links["Современная версия"])}" style="color:#ffcc00">Современная версия &raquo;</a>')
    add('<tr><td colspan="2" class="navbar">' + "<span>|</span>".join(nav) + "</td></tr>\n")
    add('<tr><td colspan="2" class="msearch"><input id="mq" type="search" placeholder="Поиск: место, машина, чит" autocomplete="off">'
        '<div class="none" id="mnone">Ничего не нашлось. Попробуй короче.</div></td></tr>\n')

    latest = sorted(data["entries"], key=lambda e: str(e.get("added", "")), reverse=True)[:8]
    tick = " &nbsp;&nbsp;*&nbsp;&nbsp; ".join(
        f'{esc(".".join(reversed(str(e["added"]).split("-"))))}: {esc(e["title"])}' for e in latest)
    add(f'<tr><td colspan="2" class="ticker"><marquee scrollamount="3"><b>Новое на сайте:</b> {tick}</marquee></td></tr>\n')

    # left column
    add('<tr><td class="left">\n')
    add('<div class="box"><div class="bt">Меню</div><div class="bb">'
        + "".join(f"&raquo; {lnk(n, t)}<br>" for n, t in [
            ("Главная", None), ("Версия для печати", None), ("Файлы", "Скачать PDF"),
            ("Прислать пасхалку", None), ("Форум", None)])
        + "</div></div>\n")
    add('<div class="box marks"><div class="bt">Мои отметки</div><div class="bb">Найдено: <b data-mcount>0</b>'
        '<label><input type="checkbox" data-mhide> Спрятать найденное</label>'
        '<a href="#" data-mopen>Сохранить и перенести &raquo;</a></div></div>\n')
    add('<div class="box secs"><div class="bt">Разделы</div><div class="bb">'
        + ('<div class="si"><span class="ar">&raquo;</span> <a href="#chapters">По главам</a></div>' if chapter_groups(data) else ""))
    for sec in data["sections"]:
        if sec.get("type") == "checklist":
            n = len(data["checklists"].get(sec["id"], []))
        else:
            n = len(by_section.get(sec["id"], []))
        if n:
            add(f'<div class="si"><span class="ar">&raquo;</span> <a href="#{esc(sec["id"])}">{esc(sec["title"])}</a> ({n})</div>')
    add("</div></div>\n")
    add('<div class="box"><div class="bt">Обозначения</div><div class="bb">'
        + "<br>".join(f'<span class="tag">{CONFIDENCE_TAGS[k]}</span> {esc(CONFIDENCE_NAMES[k])}'
                      for k in CONFIDENCE_TAGS)
        + '<br><span class="new">NEW!</span> новое с вашего прошлого визита</div></div>\n')
    add(f'<div class="box"><div class="bt">Статистика</div><div class="bb">Записей: <b>{len(numbered)}</b><br>'
        f'Выпуск: <b>№{meta["issue"]}</b><br>Обновлено: <b>{d}.{m}.{y}</b></div></div>\n')
    if links.get("GitHub"):
        add('<div class="box"><div class="bt">Проект на GitHub</div><div class="bb">'
            f'Исходники, данные и история правок:<br>&raquo; <a href="{esc(links["GitHub"])}">{esc(links["GitHub"].replace("https://", ""))}</a><br>'
            f'Адрес сайта:<br>&raquo; <a href="{esc(SITE_URL)}">{esc(SITE_URL.replace("https://", ""))}</a></div></div>\n')
    polls = load_polls(data)
    for k, poll in enumerate(polls):
        pid = esc(poll["id"])
        opts = "".join(f'<label class="po"><input type="radio" name="p-{pid}" value="{n}"> {esc(o)}</label>'
                       for n, o in enumerate(poll["options"]))
        add(f'<div class="box poll" data-poll="{pid}" data-n="{len(poll["options"])}">'
            f'<div class="bt">{"Наш опрос" if k == 0 else "Опрос"}</div><div class="bb">'
            f'<b>{esc(poll["question"])}</b><div class="pr">{opts}</div>'
            f'<div class="pa"><button type="button" class="btnv vote">Голосовать</button> '
            f'<a href="#" class="res">Результаты</a></div></div></div>\n')
    pool = [[e["id"], e["title"]] for _n, e in numbered if e["section"] != "controls"]
    pool_js = json.dumps(pool, ensure_ascii=False).replace("</", "<\\/")
    add('<div class="box"><div class="bt">Случайная пасхалка</div><div class="bb" id="rnd">'
        f'<a href="#{esc(data["sections"][0]["id"])}">Обнови страницу</a></div></div>\n')
    add(f'<span class="cnt c1"><b>{len(numbered):06d}</b>записей</span> '
        f'<span class="cnt c2"><b>{game_of(data)["brand"]}</b>TOP 100</span> '
        f'<span class="cnt c1" id="stars"><b>&#9733; ...</b>на GitHub</span> '
        f'<span class="cnt c2"><b>{game_of(data)["cnt"][0]}</b>{game_of(data)["cnt"][1]}</span>\n')
    add("<script>var POOL=" + pool_js + ";</script>\n")
    add("</td>\n")

    # content
    add('<td class="content">\n')
    add(f'<div class="crumbs">{lnk("Главная")} &raquo; {lnk("Коды")} &raquo; {game_of(data)["platforms"]} &raquo; '
        f'<b>{esc(meta["game"])}</b></div>\n')
    add(f"<h1>Коды и пасхалки к игре {esc(meta['game'])}</h1>\n")
    pr = f' | {lnk("Версия для печати", "[Версия для печати]")}' if links.get("Версия для печати") else ""
    add(f'<div class="info">Добавлено: {d}.{m}.{y} | Выпуск №{meta["issue"]} | Записей: {len(numbered)}{pr}</div>\n')
    add(f'<p class="intro">{esc(meta["intro"])}</p>\n')
    add(news_html(meta))

    groups = chapter_groups(data)
    if groups:
        add('<a name="chapters"></a><table class="codes chap" id="chapters"><tr><th colspan="2" class="sech">По главам: что когда открывается</th></tr>\n'
            '<tr><th class="colh" style="width:110px">Глава</th><th class="colh">Что уже можно найти (ссылки ведут на запись)</th></tr>\n')
        for i, (name, items) in enumerate(groups):
            add(f'<tr class="r{i % 2}"><td class="k">{esc(name)}</td><td>' + "<br>".join(chapter_item(e) for e in items) + "</td></tr>\n")
        add('</table><div class="up"><a href="#top">[наверх]</a></div>\n')

    for sec in data["sections"]:
        sid = esc(sec["id"])
        if sec.get("type") == "checklist":
            items = data["checklists"].get(sec["id"], [])
            if not items:
                continue
            add(f'<a name="{sid}"></a><table class="codes" id="{sid}"><tr><th colspan="2" class="sech">'
                f'{esc(sec["title"])}</th></tr>\n'
                f'<tr><td colspan="2" class="sub">{list_hint(sec)}</td></tr>\n')
            for i, item in enumerate(items, 1):
                add(f'<tr class="r{i % 2}" data-mrow="{sid}-{i - 1}"><td class="ci" style="width:40px">'
                    f'<button type="button" class="mk" role="checkbox" aria-label="Найдено" data-mark="{sid}-{i - 1}"></button></td>'
                    f'<td>{i}. {esc(item)}</td></tr>\n')
            if sec.get("image") and (ROOT / sec["image"]).is_file() and (sec.get("image_source") or not need_credit):
                url = f"{img_prefix}{esc(sec['image'])}"
                src = sec.get("image_source")
                cap = f'<br>Скрин: <a href="{esc(src["url"])}">{esc(src["name"])}</a>' if src else ""
                add(f'<tr><td colspan="2"><a class="zoom" href="{url}" target="_blank"><img class="map" src="{url}" alt=""></a>'
                    f'<small>(нажми для увеличения){cap}</small></td></tr>\n')
            add('</table><div class="up"><a href="#top">[наверх]</a></div>\n')
            continue
        rows = by_section.get(sec["id"], [])
        if not rows:
            continue
        add(f'<a name="{sid}"></a><table class="codes" id="{sid}">'
            f'<tr><th colspan="2" class="sech">{esc(sec["title"])}</th></tr>\n'
            '<tr><th class="colh">Где / комбинация</th><th class="colh">Что делать</th></tr>\n')
        poi_started = False
        for i, (_num, e) in enumerate(rows):
            if e.get("kind") == "poi" and not poi_started:
                poi_started = True
                add(f'<tr><td colspan="2" class="sub">{esc(POI_TITLE)}</td></tr>\n')
            new = '<span class="new">NEW!</span>' if e["id"] in fresh else ""
            add(f'<tr class="r{i % 2}" id="e-{esc(e["id"])}" data-added="{esc(e.get("added", ""))}" data-mrow="{esc(e["id"])}"><td class="k">'
                f'{"" if e["section"] in NO_MARK else mk_btn(e["id"])}<span class="tag">{CONFIDENCE_TAGS[e["confidence"]]}</span> '
                f'{iconize(esc(e["title"]))}{new}</td><td>{thumb(e)}{render_hint(e["hint"])}</td></tr>\n')
        add('</table><div class="up"><a href="#top">[наверх]</a></div>\n')

    sources: list[tuple[str, str]] = []
    seen: set[str] = set()
    for e in data["entries"] + [s for s in data["sections"] if s.get("sources")]:
        for src in e.get("sources", []):
            if src["url"] not in seen:
                seen.add(src["url"])
                sources.append((src["name"], src["url"]))
    if sources:
        add("<details><summary>Источники (осторожно: в заголовках статей есть спойлеры)</summary><p>")
        add(" | ".join(f'<a href="{esc(u)}">{esc(n)}</a>' for n, u in sources))
        add("</p></details>\n")
    add("</td></tr>\n")
    add(f'<tr><td colspan="2" class="foot">&copy; 2026 {game_of(data)["brand"]}-CHEATS. При копировании материалов ссылка на сайт '
        f'обязательна.<br>Последнее обновление: {d}.{m}.{y} | {lnk("Прислать пасхалку")} | '
        f'{lnk("Форум")}<br>Сайт лучше всего смотрится в {game_of(data)["best"]}</td></tr>\n')
    add('<a class="totop" href="#top">&uarr; Меню</a>\n' + OLD_MOBILE_JS + MARKS_JS.replace("__POLLS_API__", POLLS_API))
    add("</table>\n" + POLL_JS.replace("__POLLS_API__", POLLS_API) + "</body>\n</html>\n")
    return "".join(P)

OLD_MOBILE_JS = """<script>
(function () {
  var q = document.getElementById("mq"), none = document.getElementById("mnone");
  var tables = Array.prototype.slice.call(document.querySelectorAll(".content > table.codes"));
  if (!q) return;
  q.addEventListener("input", function () {
    var v = q.value.trim().toLowerCase(), total = 0;
    tables.forEach(function (t) {
      var hits = 0;
      Array.prototype.forEach.call(t.querySelectorAll("tr"), function (tr) {
        if (tr.querySelector("th")) return;
        var ok = !v || (!t.classList.contains("chap") && !tr.querySelector(".sub") && tr.textContent.toLowerCase().indexOf(v) >= 0);
        tr.style.display = ok ? "" : "none";
        if (v && ok) hits++;
      });
      t.style.display = !v || hits ? "" : "none";
      total += hits;
    });
    Array.prototype.forEach.call(document.querySelectorAll(".left > *"), function (x) { if (x.tagName !== "SCRIPT") x.style.display = v ? "none" : ""; });
    Array.prototype.forEach.call(document.querySelectorAll(".content > h1, .content > .info, .content > .intro"), function (x) { x.style.display = v ? "none" : ""; });
    none.style.display = v && !total ? "block" : "none";
    if (v) window.scrollTo(0, q.parentNode.offsetTop);
  });
  Array.prototype.forEach.call(document.querySelectorAll(".codes.chap td.k"), function (td) {
    td.addEventListener("click", function () { td.parentNode.classList.toggle("open"); });
  });
  // переход по ссылке на запись при активном поиске: сначала снять фильтр
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (a && q.value) { q.value = ""; q.dispatchEvent(new Event("input")); }
  }, true);
})();
</script>
"""
MARKS_JS = """
<script>
(function () {
  // отметки «найдено», как галочки на бумажном листке: лежат в браузере, по коду переносятся между устройствами
  var API = "__POLLS_API__", root = document.documentElement;
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} return null; }
  var marks = {}; try { marks = JSON.parse(ls("marks") || "{}") || {}; } catch (e) {}
  var code = ls("marks-code") || "", timer = null, status = "";
  var ids = {};
  Array.prototype.forEach.call(document.querySelectorAll("[data-mark]"), function (el) { ids[el.getAttribute("data-mark")] = 1; });
  Object.keys(ids).forEach(function (id) {   // старые отметки WAiNK из прошлой версии
    if (!marks[id] && ls("ck-" + id) === "1") marks[id] = [1, 1];
  });
  function on(id) { return !!(marks[id] && marks[id][0]); }
  function save() { ls("marks", JSON.stringify(marks)); }
  function render() {
    var done = 0, total = 0;
    Object.keys(ids).forEach(function (id) { total++; if (on(id)) done++; });
    Array.prototype.forEach.call(document.querySelectorAll("[data-mark]"), function (el) {
      var v = on(el.getAttribute("data-mark"));
      if (el.type === "checkbox") el.checked = v; else el.setAttribute("aria-checked", v ? "true" : "false");
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-mrow]"), function (el) { el.classList.toggle("done", on(el.getAttribute("data-mrow"))); });
    Array.prototype.forEach.call(document.querySelectorAll("[data-mcount]"), function (el) { el.textContent = done + " из " + total; });
  }
  function set(id, v) { marks[id] = [v ? 1 : 0, Date.now()]; save(); render(); later(); }
  function merge(other) {
    Object.keys(other || {}).forEach(function (id) { if (!marks[id] || other[id][1] > marks[id][1]) marks[id] = other[id]; });
    save(); render();
  }
  function send(body) {
    return fetch(API + "/marks", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (j) { j.status = r.status; return j; }); })
      .catch(function () { return { status: 0 }; });
  }
  function say(t) { status = t; var el = document.getElementById("mk-st"); if (el) el.textContent = t; }
  function sync() {
    if (!code) return;
    send({ code: code, marks: marks }).then(function (r) {
      if (r.status === 200) { merge(r.marks); say("Сохранено на сервере."); }
      else say(r.status === 404 ? "Такого кода нет." : "Нет связи. Отметки остались в этом браузере.");
    });
  }
  function later() { clearTimeout(timer); if (code) timer = setTimeout(sync, 1200); }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("button[data-mark]"); if (!b) return;
    e.preventDefault(); e.stopPropagation();
    set(b.getAttribute("data-mark"), !on(b.getAttribute("data-mark")));
  }, true);
  document.addEventListener("change", function (e) {
    var t = e.target;
    if (t.matches && t.matches("input[data-mark]")) set(t.getAttribute("data-mark"), t.checked);
    if (t.matches && t.matches("input[data-mhide]")) { root.classList.toggle("hidedone", t.checked); ls("marks-hide", t.checked ? "1" : null); }
  });
  var hide = ls("marks-hide") === "1";
  root.classList.toggle("hidedone", hide);
  Array.prototype.forEach.call(document.querySelectorAll("input[data-mhide]"), function (c) { c.checked = hide; });

  var dlg = document.createElement("div"); dlg.id = "mk"; document.body.appendChild(dlg);
  function panel() {
    var h = '<div class="mkbox" role="dialog" aria-label="Мои отметки"><b class="mkt">Мои отметки</b><p>Найдено: <span data-mcount></span></p>';
    if (code) h += '<p>Твой код листка:</p><p class="mkcode">' + code + '</p><p>Запиши его. Введи на другом устройстве, и отметки появятся там.</p>'
      + '<button type="button" data-act="copy">Скопировать</button> <button type="button" data-act="off">Отвязать это устройство</button>';
    else h += '<p>Отметки лежат в этом браузере. Чтобы не потерять их и видеть на телефоне и компьютере, получи код. Почта и пароль не нужны.</p>'
      + '<button type="button" data-act="new">Получить код</button><p>Уже есть код:</p>'
      + '<input id="mk-in" maxlength="12" autocomplete="off" autocapitalize="characters" placeholder="10 букв и цифр"> <button type="button" data-act="join">Подключить</button>';
    h += '<p id="mk-st"></p><button type="button" data-act="close">Закрыть</button></div>';
    dlg.innerHTML = h; render(); say(status);
  }
  dlg.addEventListener("click", function (e) {
    var act = e.target.getAttribute("data-act");
    if (e.target === dlg || act === "close") { dlg.className = ""; return; }
    if (act === "new") {
      say("Создаю код...");
      send({ create: true, marks: marks }).then(function (r) {
        if (r.status !== 200) { say(r.status === 429 ? "Сегодня кодов с этого адреса уже много. Попробуй завтра." : "Не вышло, попробуй позже."); return; }
        code = r.code; ls("marks-code", code); status = "Сохранено на сервере."; panel();
      });
    }
    if (act === "join") {
      var v = document.getElementById("mk-in").value.toUpperCase().replace(/[^A-Z0-9]/g, "");
      if (v.length !== 10) { say("В коде 10 знаков."); return; }
      say("Проверяю...");
      send({ code: v, marks: marks }).then(function (r) {
        if (r.status !== 200) { say(r.status === 404 ? "Такого кода нет." : "Не вышло, попробуй позже."); return; }
        code = v; ls("marks-code", code); merge(r.marks); status = "Подключено."; panel();
      });
    }
    if (act === "off") { code = ""; ls("marks-code", null); status = "Отвязано. Отметки в этом браузере остались."; panel(); }
    if (act === "copy") {
      if (navigator.clipboard) navigator.clipboard.writeText(code).then(function () { say("Скопировано."); }, function () { say("Перепиши вручную."); });
      else say("Перепиши вручную.");
    }
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-mopen]"), function (a) {
    a.addEventListener("click", function (e) { e.preventDefault(); status = ""; panel(); dlg.className = "on"; });
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") dlg.className = ""; });
  document.addEventListener("visibilitychange", function () { if (!document.hidden) sync(); });
  save(); render(); sync();
})();
</script>
"""
THEME_JS = """<script>
(function () {
  // выбор вида сайта запоминается: старый (2005) или современный
  var want = null; try { want = localStorage.getItem("theme"); } catch (e) {}
  var here = document.documentElement.getAttribute("data-theme");
  // старый вид всегда по умолчанию, современный открывается только по ссылке
})();
function setTheme(t) { try { localStorage.setItem("theme", t); } catch (e) {} }
</script>
"""

GFONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
          '<link href="https://fonts.googleapis.com/css2?family=PT+Sans+Narrow:wght@400;700&family=PT+Sans:ital,wght@0,400;0,700;1,400'
          '&display=swap&subset=cyrillic" rel="stylesheet">\n')

MODERN_CSS = """
  details.news { margin: 0; padding: 6px 14px; background: rgba(0,0,0,.25); color: #fff; font: 14px/1.4 var(--ui); } details.news summary { cursor: pointer; font-weight: 700; } details.news ul { margin: 6px 0 2px 18px; padding: 0; }
  /* меню паузы: карта-вода фоном, тёмные панели, выбранная строка инвертируется, подсказки кнопок внизу */
  :root { --water: #1d5674; --water2: #153f57; --panel: rgba(11, 17, 32, .9); --panel2: rgba(22, 30, 52, .92); --line: rgba(255,255,255,.12);
          --text: #f2f4f8; --mute: #9aa6b8; --sel: #ffffff; --seltext: #0d1220; --pink: #ff4f9a; --ok: #46c27a; --warn: #f0b23a;
          --ui: "PT Sans Narrow", "Arial Narrow", Arial, sans-serif; --body: "PT Sans", Arial, sans-serif; color-scheme: dark; }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body { margin: 0; color: var(--text); font: 16px/1.5 var(--body); -webkit-font-smoothing: antialiased; overflow: hidden;
         background: radial-gradient(1200px 700px at 70% 30%, #2a7194 0%, var(--water) 45%, var(--water2) 100%); }
  a { color: var(--pink); }
  .app { height: 100%; display: grid; grid-template-rows: auto auto 1fr auto; max-width: 1400px; margin: 0 auto;
         padding: 14px max(16px, env(safe-area-inset-right, 0px)) 10px max(16px, env(safe-area-inset-left, 0px)); gap: 10px; }
  .hud { display: flex; justify-content: space-between; align-items: center; font: 700 15px var(--ui); letter-spacing: .03em; }
  .hud .l { color: var(--text); text-transform: uppercase; } .hud .l small { color: var(--mute); font-weight: 400; margin-left: 10px; }
  .hud .r { display: flex; gap: 16px; align-items: center; }
  .hud .r a { color: var(--text); text-decoration: none; text-transform: uppercase; font-weight: 700; }
  .hud .r a:hover { color: var(--pink); }
  .hud .cnt { color: var(--ok); font-variant-numeric: tabular-nums; }
  .tabs { display: flex; gap: 2px; background: var(--panel); padding: 4px; overflow-x: auto; scrollbar-width: none; }
  .tab { flex: 0 0 auto; border: 0; background: none; color: var(--mute); font: 700 16px var(--ui); text-transform: uppercase; letter-spacing: .04em;
         padding: 8px 14px; cursor: pointer; }
  .tab:hover { color: var(--text); }
  .tab[aria-selected="true"] { background: var(--pink); color: #fff; }
  .tab b { font-weight: 400; opacity: .75; margin-left: 6px; font-variant-numeric: tabular-nums; }
  .main { min-height: 0; display: grid; grid-template-columns: minmax(280px, 400px) minmax(0, 1fr); gap: 10px; }
  .list { background: var(--panel); min-height: 0; display: flex; flex-direction: column; }
  .search { display: flex; align-items: center; gap: 8px; padding: 10px 12px; border-bottom: 1px solid var(--line); }
  .search input { flex: 1; min-width: 0; background: rgba(255,255,255,.06); border: 1px solid var(--line); color: var(--text);
                  font: 16px var(--body); padding: 6px 10px; outline: none; }
  .search input:focus { border-color: var(--pink); }
  ul.items { list-style: none; margin: 0; padding: 4px 0; overflow-y: auto; flex: 1; scrollbar-color: #3a4560 transparent; }
  .grp { padding: 12px 14px 4px; font: 700 13px var(--ui); text-transform: uppercase; letter-spacing: .08em; color: var(--mute); }
  .it { display: grid; grid-template-columns: 12px minmax(0, 1fr) auto; gap: 8px; align-items: baseline; padding: 7px 14px;
        cursor: pointer; font: 700 17px/1.25 var(--ui); letter-spacing: .01em; }
  .it:hover { background: rgba(255,255,255,.07); }
  .it.on { background: var(--sel); color: var(--seltext); }
  .it.on .dot { box-shadow: 0 0 0 2px var(--sel); }
  .it .k { min-width: 0; }
  .it .ch { font: 400 13px var(--ui); color: var(--mute); white-space: nowrap; }
  .it.on .ch { color: #4a5262; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #888; align-self: center; }
  .dot.confirmed { background: var(--ok); } .dot.single { background: var(--warn); }
  .it[hidden], .grp[hidden] { display: none; }
  .new { font: 700 12px var(--ui); color: var(--pink); margin-left: 6px; letter-spacing: .04em; }
  .detail { background: var(--panel2); min-height: 0; overflow-y: auto; padding: 22px 26px 30px; }
  .det h2 { font: 700 34px/1.05 var(--ui); text-transform: uppercase; margin: 0 0 6px; letter-spacing: .01em; text-wrap: balance; }
  .det .where { font: 700 14px var(--ui); text-transform: uppercase; letter-spacing: .06em; color: var(--pink); margin-bottom: 14px; }
  .det .h { font-size: 18px; line-height: 1.6; max-width: 62ch; }
  .det .meta { margin-top: 16px; font-size: 14px; color: var(--mute); }
  .det .meta a { color: var(--mute); }
  .det .shot { margin-top: 18px; max-width: 720px; }
  .det .shot img { display: block; width: 100%; cursor: zoom-in; }
  .det .shot .cap { font-size: 13px; color: var(--mute); margin-top: 4px; }
  .det .back { display: none; }
  .det ul.links { list-style: none; padding: 0; margin: 0; }
  .det ul.links li { padding: 8px 0; border-bottom: 1px solid var(--line); }
  .det ul.links a { color: var(--text); text-decoration: none; font-weight: 700; } .det ul.links a:hover { color: var(--pink); }
  .det ul.links span { color: var(--mute); }
  .det .map { display: block; width: 100%; max-width: 900px; cursor: zoom-in; }
  .chk label { display: flex; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--line); cursor: pointer; font-size: 17px; }
  .chk input { accent-color: var(--pink); width: 18px; height: 18px; margin-top: 3px; }
  .chk input:checked + span { color: var(--mute); text-decoration: line-through; }
  .code { font-weight: 700; }
  .prompts { display: flex; justify-content: flex-end; gap: 22px; font: 700 15px var(--ui); text-transform: uppercase; letter-spacing: .03em; }
  .prompts span { display: inline-flex; align-items: center; gap: 7px; }
  .det .th { margin-top: 16px; } .det .th img { display: block; max-width: 100%; height: auto; }
  .poll { padding: 4px 0 18px; border-bottom: 1px solid var(--line); margin-bottom: 18px; }
  .poll .bt { font: 700 13px var(--ui); text-transform: uppercase; letter-spacing: .08em; color: var(--mute); }
  .poll > b { display: block; font: 700 24px var(--ui); text-transform: uppercase; margin: 4px 0 8px; }
  .po { display: block; margin: 8px 0 0; font-size: 17px; } .po b { float: right; font-variant-numeric: tabular-nums; }
  .po input { accent-color: var(--pink); margin-right: 10px; }
  .poll .bar { height: 4px; background: rgba(255,255,255,.12); margin-top: 4px; } .poll .bar i { display: block; height: 100%; background: var(--pink); }
  .pt { margin-top: 10px; font-size: 14px; color: var(--mute); }
  .btnv { margin-top: 12px; border: 0; background: var(--sel); color: var(--seltext); font: 700 16px var(--ui); text-transform: uppercase;
          letter-spacing: .04em; padding: 8px 18px; cursor: pointer; transition-property: scale; transition-duration: .1s; }
  .btnv:active { scale: .96; }
  .res { margin-left: 12px; color: var(--mute); }
  #lb { display: none; position: fixed; inset: 0; background: rgba(5,8,16,.92); z-index: 99; overflow: auto; text-align: center; }
  #lb.on { display: block; }
  #lb .fr { display: inline-block; margin: 5vh auto 20px; max-width: 94%; text-align: left; }
  #lb img { display: block; max-width: 100%; max-height: 82vh; }
  #lb .lc { font: 700 14px var(--ui); padding-top: 8px; color: var(--mute); text-transform: uppercase; }
  #lb .lc a, #lb .lx { color: #fff; } #lb .lx { float: right; text-decoration: none; }
  :focus-visible { outline: 2px solid var(--pink); outline-offset: 2px; }
  .mnav { display: none; }
  .it { grid-template-columns: 12px minmax(0, 1fr) auto auto; }
  .it .mk { width: 22px; height: 22px; padding: 0; align-self: center; background: none; border: 2px solid var(--mute); color: var(--ok);
            font: 700 17px/16px var(--body); cursor: pointer; }
  .mk[aria-checked="true"] { border-color: var(--ok); } .mk[aria-checked="true"]:before { content: "\\2713"; }
  .it.done .k { color: var(--mute); text-decoration: line-through; }
  .hidedone .it.done { display: none; }
  .det .mkbig { display: block; margin-top: 18px; min-height: 48px; padding: 8px 20px; border: 2px solid var(--ok); background: none;
                color: var(--text); font: 700 17px var(--ui); text-transform: uppercase; cursor: pointer; }
  .det .mkbig:before { content: "Отметить найденным"; }
  .det .mkbig[aria-checked="true"] { background: var(--ok); color: #0b1120; } .det .mkbig[aria-checked="true"]:before { content: "\\2713  Найдено"; }
  .hideline { display: flex; align-items: center; gap: 8px; white-space: nowrap; font: 700 14px var(--ui); text-transform: uppercase; color: var(--mute); cursor: pointer; }
  .search .hideline input { flex: none; width: 18px; height: 18px; accent-color: var(--pink); padding: 0; }
  #mk { display: none; position: fixed; inset: 0; z-index: 100; background: rgba(5, 8, 16, .85); overflow: auto; padding: 32px 14px; }
  #mk.on { display: block; }
  .mkbox { max-width: 420px; margin: 0 auto; background: #161e34; padding: 20px; }
  .mkt { display: block; font: 700 24px var(--ui); text-transform: uppercase; }
  .mkcode { font: 700 28px var(--ui); letter-spacing: .12em; text-align: center; color: var(--ok); user-select: all; }
  .mkbox input { height: 44px; width: 200px; font: 700 18px var(--ui); text-transform: uppercase; background: #0b1120; color: var(--text); border: 1px solid var(--line); padding: 0 10px; }
  .mkbox button { min-height: 44px; margin: 4px 0; padding: 0 16px; border: 0; background: var(--sel); color: var(--seltext); font: 700 15px var(--ui); text-transform: uppercase; cursor: pointer; }
  @media (max-width: 820px) {
    html, body { height: auto; }
    body { overflow: visible; -webkit-text-size-adjust: 100%; background: #0f1729; }
    body.lock { overflow: hidden; }
    .app { display: block; height: auto; padding: 0 0 env(safe-area-inset-bottom, 0px); }
    .hud { background: var(--water); padding: calc(6px + env(safe-area-inset-top, 0px)) 14px 6px; }
    .hud .r a { padding: 10px 0; }
    .hud .r a.opt, .hud .l small, .hud .cnt, .prompts { display: none; }
    .tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2px; overflow: visible; padding: 4px; }
    .tab { min-height: 44px; font-size: 14px; line-height: 1.15; padding: 4px; text-align: center; letter-spacing: .02em; }
    .tab b { display: none; }
    .main { display: block; }
    .list { display: block; background: none; max-height: none; }
    .search { position: sticky; top: 0; z-index: 3; background: #0f1729; }
    .search input { height: 44px; font-size: 17px; border-radius: 8px; }
    ul.items { overflow: visible; padding: 0 0 24px; }
    .grp { position: sticky; top: 65px; z-index: 2; background: #1a2440; padding: 8px 16px; color: var(--text); }
    .it { font: 400 17px/1.35 var(--body); min-height: 52px; align-items: center; padding: 10px 16px; border-bottom: 1px solid var(--line); letter-spacing: 0; }
    .it .dot { width: 7px; height: 7px; }
    .it .mk { width: 30px; height: 30px; font-size: 22px; line-height: 22px; margin-left: 4px; }
    .det .mkbig { width: 100%; }
    .it.on { background: rgba(255,255,255,.08); color: var(--text); } .it.on .dot { box-shadow: none; } .it.on .ch { color: var(--mute); }
    .detail { display: none; position: fixed; inset: 0; z-index: 50; overflow-y: auto; overscroll-behavior: contain; background: #0f1729;
              padding: calc(20px + env(safe-area-inset-top, 0px)) 18px calc(96px + env(safe-area-inset-bottom, 0px)); }
    .detail.open { display: block; }
    .det .back { display: none; }
    .det h2 { font-size: 28px; }
    .det .h { font-size: 19px; line-height: 1.65; }
    .det .meta { font-size: 15px; }
    .det ul.links li { padding: 0; } .det ul.links a { display: inline-block; padding: 12px 0; }
    .chk label { padding: 12px 0; } .chk input { width: 24px; height: 24px; flex: none; }
    .po { padding: 8px 0; } .po input { width: 20px; height: 20px; vertical-align: -4px; }
    .mnav { display: grid; grid-template-columns: 1fr 1.3fr 1fr; gap: 2px; position: fixed; left: 0; right: 0; bottom: 0; z-index: 60;
            background: #0b1120; padding: 6px 6px calc(6px + env(safe-area-inset-bottom, 0px)); }
    .mnav button { min-height: 52px; border: 0; background: #1a2440; color: var(--text); font: 700 16px var(--ui); text-transform: uppercase; cursor: pointer; }
    .mnav button.close { background: var(--pink); color: #fff; }
    .mnav button:disabled { opacity: .35; }
  }
"""

MODERN_PRINT_CSS = """
  /* распечатка в стиле меню паузы: тёмная полоса-шапка с вкладками, синие плашки разделов, белый лист */
  @page { size: A4 portrait; margin: 11mm 11mm 13mm;
    @bottom-left { content: "__FOOT__"; font: 7.5pt "PT Sans", Arial, sans-serif; color: #667; }
    @bottom-right { content: counter(page) " / " counter(pages); font: 700 8pt "PT Sans Narrow", Arial, sans-serif; color: #141a2e; } }
  html { background: #fff; color-scheme: light; }
  * { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  body { margin: 0; font: 8.7pt/1.38 "PT Sans", Arial, sans-serif; color: #141a2e; }
  .hud { background: #141a2e; color: #fff; padding: 3mm 4mm 0; margin-bottom: 3mm; }
  .hud .r1 { display: flex; justify-content: space-between; align-items: baseline; }
  .hud h1 { margin: 0; font: 700 20pt/1 "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; letter-spacing: .02em; }
  .hud .meta { font: 700 8pt "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; color: #9aa6b8; letter-spacing: .04em; }
  .hud .meta b { color: #46c27a; }
  .hud .tabs { display: flex; flex-wrap: wrap; gap: 0; margin-top: 2.4mm; }
  .hud .tabs span { font: 700 8pt "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; letter-spacing: .04em; color: #c5cddb;
                    padding: 1.2mm 2.6mm; }
  .hud .tabs span:first-child { background: #ff4f9a; color: #fff; }
  .lead { margin: 0 0 1.6mm; }
  .news { margin: 0 0 2mm; } .news ul { margin: .5mm 0 0 4mm; padding: 0; }
  .legend { font: 700 7.5pt "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; color: #556; margin-bottom: 3mm; letter-spacing: .03em; }
  .cols { column-count: 2; column-gap: 7mm; }
  h2 { font: 700 11pt/1 "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; letter-spacing: .04em; margin: 3mm 0 1.4mm;
       padding: 1.6mm 2.6mm; background: #141a2e; color: #fff; border-left: 2mm solid #ff4f9a; break-after: avoid; }
  h3 { font: 700 7.8pt "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; letter-spacing: .06em; color: #8a93a6;
       margin: 2.4mm 0 .6mm; break-after: avoid; }
  .e { break-inside: avoid; padding: 1.2mm 0 1.4mm; border-bottom: .4pt solid #dde1ea; }
  .e .k { font: 700 9.6pt/1.2 "PT Sans Narrow", Arial, sans-serif; }
  .e .dot { display: inline-block; width: 2.2mm; height: 2.2mm; border-radius: 50%; background: #9a9a9a; margin-right: 1.4mm; vertical-align: .1mm; }
  .e .dot.confirmed { background: #2f9e5f; } .e .dot.single { background: #e3a21a; }
  .e .ch { font: 700 7pt "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; color: #fff; background: #ff4f9a; padding: 0 1.2mm;
           margin-left: 1.4mm; vertical-align: .3mm; }
  .e img { display: block; max-width: 100%; max-height: 38mm; margin-top: 1.2mm; }
  .e .cap { font-size: 6.5pt; color: #889; }
  .chap { break-inside: avoid; padding: 1.2mm 0; border-bottom: .4pt solid #dde1ea; }
  .chap b { font: 700 8pt "PT Sans Narrow", Arial, sans-serif; text-transform: uppercase; color: #fff; background: #141a2e; padding: .3mm 1.6mm; margin-right: 1.4mm; }
  .ci { padding: .7mm 0; border-bottom: .4pt solid #dde1ea; }
  .ci i { display: inline-block; width: 2.8mm; height: 2.8mm; border: .8pt solid #141a2e; margin-right: 1.6mm; vertical-align: -.5mm; }
  .map { width: 100%; margin-top: 2mm; break-inside: avoid; }
  .code { font-weight: 700; }
"""


def render_modern(data: dict, links: dict | None = None, img_prefix: str = "../", need_credit: bool = False,
                  print_mode: bool = False, footer_url: str = "") -> str:
    """Современный вид: полевой справочник. print_mode=False — сайт, True — листок A4 в две колонки."""
    links = links or {}
    meta = data["meta"]
    numbered = numbered_entries(data)
    by_section: dict[str, list[tuple[int, dict]]] = {}
    for num, e in numbered:
        by_section.setdefault(e["section"], []).append((num, e))
    fresh: set[str] = set()  # «новое» ставит скрипт: только то, что появилось с прошлого визита
    y, m, d = str(meta["date"]).split("-")
    conf = {"confirmed": "подтверждено", "single": "одно сообщение", "rumor": "слух"}

    def has_pic(item: dict) -> bool:
        rel = item.get("image", "")
        return bool(rel) and (ROOT / rel).is_file() and (bool(item.get("image_source")) or not need_credit)

    def pic(item: dict) -> str:
        if not has_pic(item):
            return ""
        url = f"{img_prefix}{esc(item['image'])}"
        src = item.get("image_source")
        cap = f'скрин: <a href="{esc(src["url"])}">{esc(src["name"])}</a>' if src else ""
        if print_mode:
            return f'<img src="{url}" alt=""><div class="cap">{cap}</div>'
        return (f'<div class="th"><a class="zoom" href="{url}" target="_blank"><img src="{url}" alt="" loading="lazy"></a>'
                f'<div class="cap">{cap}</div></div>')

    def nsrc(e: dict) -> str:
        n = len(e.get("sources", []))
        return f'<span class="{e["confidence"]}">{conf[e["confidence"]]}</span> · источников: {n}'

    secs = [s_ for s_ in data["sections"]
            if (len(data["checklists"].get(s_["id"], [])) if s_.get("type") == "checklist" else len(by_section.get(s_["id"], [])))]
    roman = {s_["id"]: (s_["title"].split(".", 1)[0] if "." in s_["title"][:5] else "") for s_ in secs}
    name = {s_["id"]: (s_["title"].split(".", 1)[1].strip() if "." in s_["title"][:5] else s_["title"]) for s_ in secs}

    P: list[str] = []
    add = P.append
    title = f"{game_of(data)['brand']}: пасхалки, коды и секреты {meta['game']}"
    add('<!DOCTYPE html>\n<html lang="ru" data-theme="modern">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n')

    fonts = skin5.FONTS if game_of(data)["skin"][1] else GFONTS
    if print_mode:
        css = MODERN_PRINT_CSS.replace('"__FOOT__"', css_string(footer_url or f"{game_of(data)['brand']} · {meta['game']}"))
        add(f"<title>{esc(title)}</title>\n{fonts}<style>{css}{BTN_CSS}{game_of(data)["skin"][2]}</style>\n</head>\n<body>\n")
        add(f'<div class="hud"><div class="r1"><h1>Пасхалки {game_of(data)["short"]}</h1>'
            f'<span class="meta">Выпуск №{meta["issue"]} · {d}.{m}.{y} · <b>{len(numbered)} записей</b></span></div>'
            '<div class="tabs">' + "".join(f"<span>{esc(name[s_['id']])}</span>" for s_ in secs) + "</div></div>\n")
        add(f'<p class="lead">{esc(meta["intro"])}</p>\n')
        add(news_html(meta))
        add('<div class="legend">● зелёная точка: подтверждено двумя источниками и больше · ● жёлтая: пока один источник</div>\n<div class="cols">\n')
        groups = chapter_groups(data)
        if groups:
            add("<h2>По главам</h2>\n")
            for cname, items in groups:
                names = ", ".join(iconize(esc(e["title"])) + (f" ({esc(e['chapter_note'])})" if e.get("chapter_note") else "")
                                  for e in items)
                add(f'<div class="chap"><b>{esc(cname)}</b>{names}</div>\n')
        for s_ in secs:
            add(f'<h2>{esc(name[s_["id"]])}</h2>\n')
            if s_.get("type") == "checklist":
                if s_.get("hint"):
                    add(f'<div class="e">{esc(s_["hint"])}</div>\n')
                for i, it in enumerate(data["checklists"][s_["id"]], 1):
                    add(f'<div class="ci"><i></i>{i}. {esc(it)}</div>\n')
                if has_pic(s_):
                    add(f'<img class="map" src="{img_prefix}{esc(s_["image"])}" alt="">\n')
                continue
            poi = False
            for num, e in by_section[s_["id"]]:
                if e.get("kind") == "poi" and not poi:
                    poi = True
                    add(f"<h3>{esc(POI_TITLE)}</h3>\n")
                ch = f'<span class="ch">глава {e["chapter"]}</span>' if e.get("chapter") else ""
                add(f'<div class="e"><span class="dot {e["confidence"]}"></span><span class="k">{iconize(esc(e["title"]))}</span>{ch}'
                    f'<br>{render_hint(e["hint"])}{pic(e)}</div>\n')
        add("</div>\n</body>\n</html>\n")
        return "".join(P)

    add(f'<meta name="theme-color" content="{game_of(data)["color"][1]}">\n')
    add(f"<title>{esc(title)}</title>\n{fonts}{THEME_JS}<style>{MODERN_CSS}{BTN_CSS}{game_of(data)["skin"][1]}</style>\n</head>\n<body>\n")

    def kind_of(e: dict) -> str:
        if e["section"] in ("cheats", "controls", "cars", "ultimate", "weapons", "events"):
            return e["section"]
        return "poi" if e.get("kind") == "poi" else "egg"

    counts = {"egg": 0, "poi": 0, "cheats": 0, "controls": 0, "cars": 0, "ultimate": 0, "weapons": 0, "events": 0}
    for _n, e in numbered:
        counts[kind_of(e)] += 1
    groups = chapter_groups(data)
    polls = load_polls(data)
    waink = [s_ for s_ in secs if s_.get("type") == "checklist"]
    tabs = [("egg", "Пасхалки", counts["egg"]), ("poi", "Отсылки", counts["poi"]), ("cars", "Машины", counts["cars"]), ("ultimate", "Бонусы Ultimate", counts["ultimate"]),
            ("weapons", "Оружие и деньги", counts["weapons"]), ("events", "Встречи", counts["events"]), ("cheats", "Читы", counts["cheats"]),
            ("controls", "Управление", counts["controls"]), ("waink", game_of(data)["lists"], sum(len(data["checklists"][w["id"]]) for w in waink)),
            ("chapters", "По главам", len(groups)), ("polls", "Опросы", len(polls))]
    tabs = [t for t in tabs if t[2]]

    items: list[str] = []
    dets: list[str] = []
    seen_group: set[tuple[str, str]] = set()
    for s_ in secs:
        if s_.get("type") == "checklist":
            continue
        for _num, e in by_section[s_["id"]]:
            k = kind_of(e)
            if k in ("egg", "poi") and (k, s_["id"]) not in seen_group:
                seen_group.add((k, s_["id"]))
                items.append(f'<li class="grp" data-tab="{k}">{esc(name[s_["id"]])}</li>')
            ch = f'<span class="ch">гл. {e["chapter"]}</span>' if e.get("chapter") else '<span></span>'
            items.append(f'<li class="it" data-mrow="{esc(e["id"])}" data-tab="{k}" data-t="e-{esc(e["id"])}" data-added="{esc(e.get("added", ""))}" tabindex="-1">'
                         f'<span class="dot {e["confidence"]}"></span><span class="k">{iconize(esc(e["title"]))}</span>{ch}'
                         f'{"<span></span>" if e["section"] in NO_MARK else mk_btn(e["id"])}</li>')
            where = esc(s_["title"]) + (f" · глава {e['chapter']}" if e.get("chapter") else "")
            if e.get("chapter_note"):
                where += " · " + esc(e["chapter_note"])
            srcs = ", ".join(f'<a href="{esc(x["url"])}">{esc(x["name"])}</a>' for x in e.get("sources", []))
            dets.append(f'<article class="det" id="e-{esc(e["id"])}" hidden><button class="back" type="button">'
                        f'<span class="btn cir">○</span> Назад</button>'
                        f'<h2>{iconize(esc(e["title"]))}</h2><div class="where">{where}</div>'
                        f'<div class="h">{render_hint(e["hint"])}</div>'
                        f'{"" if e["section"] in NO_MARK else f"<button type=\"button\" class=\"mkbig\" role=\"checkbox\" data-mark=\"{esc(e['id'])}\"></button>"}{pic(e)}'
                        f'<div class="meta">{conf[e["confidence"]].capitalize()}. Источники: {srcs}</div></article>')
    for w in waink:
        if len(waink) > 1:
            items.append(f'<li class="grp" data-tab="waink">{esc(name[w["id"]])}</li>')
        for i2, it in enumerate(data["checklists"][w["id"]]):
            items.append(f'<li class="it" data-mrow="{esc(w["id"])}-{i2}" data-tab="waink" data-t="wk-{esc(w["id"])}" tabindex="-1"><span class="dot"></span>'
                         f'<span class="k">{i2 + 1}. {esc(it)}</span><span></span>'
                         f'<button type="button" class="mk" role="checkbox" aria-label="Найдено" data-mark="{esc(w["id"])}-{i2}"></button></li>')
        boxes = "".join(f'<label><input type="checkbox" data-mark="{esc(w["id"])}-{i2}"><span>{i2 + 1}. {esc(it)}</span></label>'
                        for i2, it in enumerate(data["checklists"][w["id"]]))
        mp = ""
        if has_pic(w):
            url = f"{img_prefix}{esc(w['image'])}"
            src = w.get("image_source")
            mp = (f'<div class="shot"><a class="zoom" href="{url}" target="_blank"><img class="map" src="{url}" alt=""></a>'
                  + (f'<div class="cap">Скрин: <a href="{esc(src["url"])}">{esc(src["name"])}</a></div>' if src else "") + "</div>")
        dets.append(f'<article class="det" id="wk-{esc(w["id"])}" hidden><button class="back" type="button"><span class="btn cir">○</span> Назад</button>'
                    f'<h2>{esc(w["title"])}</h2><div class="where">{list_hint(w)}</div>'
                    f'<div class="chk">{boxes}</div>{mp}</article>')
    for gi, (cname, gitems) in enumerate(groups):
        items.append(f'<li class="it" data-tab="chapters" data-t="ch-{gi}" tabindex="-1"><span class="dot"></span>'
                     f'<span class="k">{esc(cname)}</span><span class="ch">{len(gitems)}</span></li>')
        lis = "".join(f'<li>{chapter_item(e)}</li>' for e in gitems)
        dets.append(f'<article class="det" id="ch-{gi}" hidden><button class="back" type="button"><span class="btn cir">○</span> Назад</button>'
                    f'<h2>{esc(cname)}</h2><div class="where">Что можно найти, начиная с этого момента</div><ul class="links">{lis}</ul></article>')
    for pi, poll in enumerate(polls):
        pid = esc(poll["id"])
        items.append(f'<li class="it" data-tab="polls" data-t="pl-{pid}" tabindex="-1"><span class="dot"></span>'
                     f'<span class="k">{esc(poll["question"])}</span><span></span></li>')
        opts = "".join(f'<label class="po"><input type="radio" name="p-{pid}" value="{n}">{esc(o)}</label>'
                       for n, o in enumerate(poll["options"]))
        dets.append(f'<article class="det" id="pl-{pid}" hidden><button class="back" type="button"><span class="btn cir">○</span> Назад</button>'
                    f'<div class="poll" data-poll="{pid}" data-n="{len(poll["options"])}"><div class="bt">Опрос</div>'
                    f'<b>{esc(poll["question"])}</b><div class="pr">{opts}</div>'
                    '<div class="pa"><button type="button" class="btnv vote">Голосовать</button>'
                    '<a href="#" class="res">Результаты</a></div></div>'
                    + ('<div class="poll rnd"><div class="bt">Случайная пасхалка</div><b id="rnd"></b></div>' if pi == 0 else "")
                    + '</article>')

    other = ""
    if links.get("Другая игра"):
        other = f'<a class="game" href="{esc(links["Другая игра"][1])}">{esc(links["Другая игра"][0])}</a>'
    map_btn = f'<a href="{esc(links["Карта"])}">Карта</a>' if links.get("Карта") else ""
    add('<div class="app">')
    add(f'<header class="hud"><div class="l">Пасхалки {game_of(data)["short"]}<small>выпуск №{meta["issue"]}, {d}.{m}.{y}</small></div>'
        f'<div class="r"><span class="cnt">{len(numbered)} записей</span>{other}{map_btn}'
        f'<a class="opt" href="{esc(links.get("Печать", "#"))}">Печать</a><a class="opt" href="{esc(links.get("PDF", "#"))}">PDF</a>'
        f'<a class="opt" href="{esc(links.get("Прислать пасхалку", "#"))}">Прислать свою</a>'
        '<a href="#" data-mopen>Отметки</a><a href="index.html">Старый вид</a></div></header>\n')
    if meta.get("news"):
        add('<details class="news"><summary>' + esc(meta.get("news_title", "Что нового")) + '</summary><ul>'
            + "".join(f"<li>{esc(x)}</li>" for x in meta["news"]) + '</ul></details>\n')
    add('<nav class="tabs" role="tablist">' + "".join(
        f'<button class="tab" role="tab" data-f="{k}" aria-selected="{"true" if k == "egg" else "false"}">{t}<b>{n}</b></button>'
        for k, t, n in tabs) + "</nav>\n")
    add('<div class="main"><div class="list"><div class="search"><input id="q" type="search" placeholder="Поиск" aria-label="Поиск" autocomplete="off"><label class="hideline"><input type="checkbox" data-mhide>Скрыть найденное</label></div>'
        '<ul class="items" id="items">' + "".join(items) + "</ul></div>\n")
    add('<div class="detail" id="detail">' + "".join(dets) + "</div></div>\n")
    add('<footer class="prompts"><span><span class="key dp">↑</span><span class="key dp">↓</span> Выбрать</span>'
        '<span><span class="key">/</span> Поиск</span><span><span class="key">Esc</span> Сбросить</span></footer>\n</div>\n')

    pool = [[e["id"], e["title"]] for _n, e in numbered if e["section"] not in ("controls", "cheats")]
    pool_js = json.dumps(pool, ensure_ascii=False).replace("</", "<\\/")
    add("<script>var POOL=" + pool_js + ";</script>\n")
    add("""<script>
(function () {
  var q = document.getElementById("q"), items = Array.prototype.slice.call(document.querySelectorAll("#items .it")),
      grps = document.querySelectorAll("#items .grp"), detail = document.getElementById("detail"), tab = "egg", cur = null;
  var mobile = function () { return window.matchMedia("(max-width: 820px)").matches; };
  function visible() { return items.filter(function (li) { return !li.hidden; }); }
  function show(li, open) {
    if (!li) return;
    items.forEach(function (x) { x.classList.toggle("on", x === li); });
    Array.prototype.forEach.call(detail.querySelectorAll(".det"), function (d) { d.hidden = d.id !== li.getAttribute("data-t"); });
    cur = li; li.scrollIntoView({ block: "nearest" }); detail.scrollTop = 0;
    if (open && mobile()) openDetail(li.getAttribute("data-t"));
    var vis = visible(), i = vis.indexOf(li);
    prev.disabled = i <= 0; next.disabled = i < 0 || i >= vis.length - 1;
  }
  // телефон: карточка поверх списка; кнопка «назад» самого телефона закрывает её, а не уводит с сайта
  var nav = document.createElement("div");
  nav.className = "mnav";
  nav.innerHTML = '<button type="button">&larr; Пред.</button><button type="button" class="close">К списку</button><button type="button">След. &rarr;</button>';
  detail.appendChild(nav);
  var prev = nav.children[0], next = nav.children[2];
  function openDetail(id) {
    var was = detail.classList.contains("open");
    detail.classList.add("open"); document.body.classList.add("lock");
    try { history[was ? "replaceState" : "pushState"]({ det: 1 }, "", "#" + id); } catch (e) {}
  }
  function hideDetail() { detail.classList.remove("open"); document.body.classList.remove("lock"); }
  function closeDetail() {
    if (history.state && history.state.det) history.back();
    else { hideDetail(); try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {} }
  }
  window.addEventListener("popstate", function () { if (!(history.state && history.state.det)) hideDetail(); });
  nav.children[1].addEventListener("click", closeDetail);
  function step(d) { var vis = visible(), i = vis.indexOf(cur) + d; if (i >= 0 && i < vis.length) show(vis[i], true); }
  prev.addEventListener("click", function () { step(-1); });
  next.addEventListener("click", function () { step(1); });
  function apply() {
    var v = q.value.trim().toLowerCase();
    items.forEach(function (li) {
      var hit = v ? (li.textContent + " " + (document.getElementById(li.getAttribute("data-t")) || {}).textContent).toLowerCase().indexOf(v) >= 0
                  : li.getAttribute("data-tab") === tab;
      li.hidden = !hit;
    });
    Array.prototype.forEach.call(grps, function (g) { g.hidden = !!v || g.getAttribute("data-tab") !== tab; });
    var vis = visible();
    if (!mobile() && vis.length && (!cur || cur.hidden)) show(vis[0]);
  }
  function setTab(t) {
    tab = t; q.value = "";
    Array.prototype.forEach.call(document.querySelectorAll(".tab"), function (x) { x.setAttribute("aria-selected", x.getAttribute("data-f") === t ? "true" : "false"); });
    cur = null; apply();
  }
  Array.prototype.forEach.call(document.querySelectorAll(".tab"), function (b) { b.addEventListener("click", function () { setTab(b.getAttribute("data-f")); }); });
  items.forEach(function (li) { li.addEventListener("click", function () { show(li, true); }); });
  q.addEventListener("input", function () { cur = null; apply(); });
  Array.prototype.forEach.call(detail.querySelectorAll(".back"), function (b) { b.addEventListener("click", closeDetail); });
  function go(hash) {
    var id = (hash || "").replace("#", ""); if (!id) return false;
    var li = items.filter(function (x) { return x.getAttribute("data-t") === id; })[0]; if (!li) return false;
    setTab(li.getAttribute("data-tab")); show(li, true); return true;
  }
  window.addEventListener("hashchange", function () { go(location.hash); });
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#e-"]'); if (!a) return;
    e.preventDefault(); go(a.getAttribute("href"));
  });
  document.addEventListener("keydown", function (e) {
    if (document.getElementById("lb") && document.getElementById("lb").className === "on") return;
    var inField = e.target.tagName === "INPUT" && e.target.type !== "checkbox" && e.target.type !== "radio";
    if (e.key === "/" && !inField) { e.preventDefault(); q.focus(); return; }
    if (e.key === "Escape") { if (detail.classList.contains("open")) closeDetail(); else { q.value = ""; q.blur(); apply(); } return; }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      var vis = visible(); if (!vis.length) return; e.preventDefault();
      var i = vis.indexOf(cur); i = e.key === "ArrowDown" ? Math.min(vis.length - 1, i + 1) : Math.max(0, i - 1);
      show(vis[i]);
    }
  });
  if (!go(location.hash)) apply();
})();
</script>
""")
    add(POLL_JS.replace("__POLLS_API__", POLLS_API) + MARKS_JS.replace("__POLLS_API__", POLLS_API) + "</body>\n</html>\n")
    return "".join(P)


PRINT_CSS = """
  @page {
    size: A4 portrait; margin: 16mm 13mm 16mm;
    @top-left { content: "__TITLE__"; font: 10pt "Times New Roman", Times, serif; color: #000; vertical-align: bottom; padding-bottom: 3mm; }
    @top-right { content: "Стр. " counter(page) " из " counter(pages); font: 10pt "Times New Roman", Times, serif; color: #000; vertical-align: bottom; padding-bottom: 3mm; }
    @bottom-left { content: "__FILE__"; font: 10pt "Times New Roman", Times, serif; color: #000; vertical-align: top; padding-top: 3mm; }
    @bottom-right { content: "__DATE__"; font: 10pt "Times New Roman", Times, serif; color: #000; vertical-align: top; padding-top: 3mm; }
  }
  html, body { margin: 0; padding: 0; background: #fff; }
  body { font-family: Verdana, Tahoma, sans-serif; color: #000; font-size: 9.6pt; line-height: 1.32; }
  h1 { font: bold 13pt Verdana, Tahoma, sans-serif; margin: 0 0 2mm; }
  .intro { margin: 0 0 1mm; }
  .news { margin: 0 0 1mm; } .news ul { margin: 0 0 0 4mm; padding: 0; }
  .legend { margin: 0 0 3mm; }
  h3 { font: bold 9.6pt Verdana, Tahoma, sans-serif; margin: 2mm 0 1mm; break-after: avoid; }
  h2 { font: bold 10.5pt Verdana, Tahoma, sans-serif; text-decoration: underline; margin: 3.6mm 0 1.4mm; break-after: avoid; }
  .e { margin: 0 0 .6mm 6mm; text-indent: -6mm; break-inside: avoid; }
  .k { font-weight: bold; text-transform: uppercase; }
  .code { font-weight: bold; letter-spacing: 1pt; }
  .ci { margin: 0 0 .5mm; }
  .e.pic { display: flow-root; margin-bottom: 1.4mm; }
  .fig { float: right; margin: .4mm 0 1.2mm 3mm; text-indent: 0; text-align: right; }
  .fig img { display: block; max-width: 80mm; max-height: 55mm; border: 1px solid #000; margin-left: auto; }
  .cap { font-size: 7pt; margin-top: .4mm; }
  .fig a, .mapfig a { display: block; }
  @media screen { .fig img, .map { cursor: zoom-in; } }
  .mapfig { break-inside: avoid; margin: 2mm 0 0; }
  .clr { clear: both; }
  .map { display: block; max-width: 120mm; max-height: 90mm; border: 1px solid #000; }
  .a { color: #0000cc; text-decoration: underline; }
  .site { width: 100%; border-collapse: collapse; border-bottom: 2px solid #000; margin: 0 0 1mm; }
  .site td { padding: 0 0 1mm; vertical-align: bottom; }
  .logo { font: bold 20pt Arial, Helvetica, sans-serif; letter-spacing: -.5pt; }
  .logo i { font-style: normal; font-weight: normal; }
  .logo small { font-size: 9pt; font-weight: normal; letter-spacing: 0; }
  .slogan { text-align: right; font: italic 8.5pt Verdana, Tahoma, sans-serif; }
  .nav { font-size: 8.5pt; margin: 0 0 1.5mm; }
  .crumbs { font-size: 8pt; margin: 0 0 3mm; }
  .info { font-size: 8pt; margin: 0 0 2.5mm; }
  hr { border: 0; border-top: 1px solid #000; margin: 3mm 0 2mm; }
  .bottom { font-size: 8pt; }
  .bottom p { margin: 0 0 1mm; }
  a { color: #0000cc; }
  @media screen { body { max-width: 184mm; margin: 6mm auto 10mm; padding: 0 5mm; } }
"""

BUTTON_TOKEN = r"(?:Треугольник|Круг|Квадрат|Крест|[LR][123]|[↑↓←→])"
BUTTON_SEQ_RE = re.compile(r"^((?:" + BUTTON_TOKEN + r",?\s+){3,}" + BUTTON_TOKEN + r")(.*)$", re.S)

BTN_ICONS = {"Треугольник": ("tri", "△"), "Круг": ("cir", "○"), "Квадрат": ("sq", "□"), "Крест": ("crs", "✕")}
BTN_RE = re.compile(r"(?<![\w-])(Треугольник|Круг|Квадрат|Крест)(?![\w-])")
DPAD_RE = re.compile(r"[↑↓←→]")
KEY_RE = re.compile(r"(?<![\w-])([LR][123]|Options)(?![\w-])")
BTN_CSS = """
  .btn { display: inline-block; width: 1.3em; height: 1.3em; line-height: 1.25em; border-radius: 50%;
         color: #fff; text-align: center; font-weight: bold; font-size: 1em; vertical-align: -.2em;
         font-family: "Segoe UI Symbol", "Arial Unicode MS", sans-serif; text-transform: none; letter-spacing: 0; text-indent: 0; }
  .btn.tri { background: #17914a; } .btn.cir { background: #d0312d; } .btn.sq { background: #c2489c; } .btn.crs { background: #2f62c9; }
  .key.dp { min-width: 1.05em; text-align: center; font-family: "Segoe UI Symbol", Arial, sans-serif; margin: 0 .06em; }
  .xb { display: inline-block; width: 1.3em; height: 1.3em; line-height: 1.3em; border-radius: 50%; text-align: center;
        font: bold .82em/1.58em Arial, sans-serif; color: #fff; vertical-align: -.2em; text-indent: 0; text-transform: none; letter-spacing: 0; }
  .xb.a { background: #3c9b3a; } .xb.b { background: #d0312d; } .xb.x { background: #2f62c9; } .xb.y { background: #e0a800; color: #1b1b1b; }
  .key.xbk { border-radius: .55em; }
  .key { display: inline-block; padding: 0 .28em; border: 1px solid #222; border-bottom-width: 2px; border-radius: 3px;
         background: #f2f2f2; color: #000; font-weight: bold; font-size: .92em; line-height: 1.2em; text-transform: none; letter-spacing: 0; text-indent: 0; }
"""


XB_SEG_RE = re.compile(r"(Xbox:)([^.]*)")
XB_LET_RE = re.compile(r"(?<![\w-])([ABXY])(?![\w-])")
XB_SH_RE = re.compile(r"(?<![\w-])(LB|RB|LT|RT)(?![\w-])")
XB_AFTER_SLASH_RE = re.compile(r"/(\s*)([ABXY])(?![\w-])")


def _xb_mark(text: str) -> str:
    """Помечает кнопки Xbox служебными символами, чтобы потом нарисовать их значками."""
    text = XB_SEG_RE.sub(lambda m: m.group(1) + XB_LET_RE.sub(lambda x: "\x01" + x.group(1) + "\x01", m.group(2)), text)
    text = XB_AFTER_SLASH_RE.sub(lambda m: "/" + m.group(1) + "\x01" + m.group(2) + "\x01", text)
    return XB_SH_RE.sub(lambda m: "\x02" + m.group(1) + "\x02", text)


def _xb_draw(text: str) -> str:
    text = re.sub("\x01([ABXY])\x01", lambda m: f'<span class="xb {m.group(1).lower()}">{m.group(1)}</span>', text)
    return re.sub("\x02(LB|RB|LT|RT)\x02", lambda m: f'<span class="key xbk">{m.group(1)}</span>', text)


def iconize(escaped: str) -> str:
    """Кнопки геймпада в уже экранированном тексте -> значки. В данных и txt они остаются словами."""
    escaped = escaped.replace(". Xbox:", ".<br>Xbox:").replace(". На каждой подстанции", ".<br>На каждой подстанции")
    escaped = escaped.replace(". ПК:", ".<br>ПК:").replace(". Телефон:", ".<br>Телефон:")
    escaped = _xb_mark(escaped)
    escaped = BTN_RE.sub(lambda m: f'<span class="btn {BTN_ICONS[m.group(1)][0]}" title="{m.group(1)}">'
                                   f'{BTN_ICONS[m.group(1)][1]}</span>', escaped)
    escaped = KEY_RE.sub(lambda m: f'<span class="key">{m.group(1)}</span>', escaped)
    escaped = DPAD_RE.sub(lambda m: f'<span class="key dp">{m.group(0)}</span>', escaped)
    return _xb_draw(escaped)


def css_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_hint(text: str) -> str:
    """Комбинацию кнопок пишет как код, остальное как пояснение в скобках."""
    seq = BUTTON_SEQ_RE.match(text)
    if seq:
        rest = seq.group(2).lstrip(" —-.").strip()
        tail = f" ({esc(rest)})" if rest else ""
        return f'<span class="code">{iconize(esc(seq.group(1)))}</span>{iconize(tail)}'
    return iconize(esc(text))


def render_print_html(data: dict, images: bool = True, links: dict | None = None,
                      img_prefix: str = "../", need_credit: bool = False, footer_url: str = "") -> str:
    """Версия под печать: A4, сколько нужно листов; вид распечатки сайта с кодами из середины 2000-х.

    images=False — без картинок (публичная версия). links — {подпись: url} для пунктов меню.
    """
    links = links or {}

    def lnk(name: str) -> str:
        if name in links:
            return f'<a href="{esc(links[name])}">{esc(name)}</a>'
        return f'<span class="a">{esc(name)}</span>'

    def pic(item: dict) -> bool:
        rel = item.get("image", "")
        if not (images and rel and (ROOT / rel).is_file()):
            return False
        return bool(item.get("image_source")) or not need_credit

    def cap(item: dict) -> str:
        src = item.get("image_source")
        if not src:
            return ""
        return (f'<div class="cap">Скрин: <a href="{esc(src["url"])}">{esc(src["name"])}</a></div>')

    meta = data["meta"]
    numbered = numbered_entries(data)
    by_section: dict[str, list[tuple[int, dict]]] = {}
    for num, e in numbered:
        by_section.setdefault(e["section"], []).append((num, e))

    page_title = f"Коды к игре {meta['game']} :: {game_of(data)['brand']}-CHEATS{game_of(data)['host']}"
    file_name = f"{game_of(data)['file']}%20-%20kody%20{meta['issue']}.htm"
    y, m, d = str(meta["date"]).split("-")
    css = (
        PRINT_CSS.replace('"__TITLE__"', css_string(page_title))
        .replace('"__FILE__"', css_string(footer_url or
                 "file://C:\\Documents%20and%20Settings\\User\\Мои%20документы\\" + file_name))
        .replace('"__DATE__"', css_string(f"{d}.{m}.{y}"))
    )

    parts: list[str] = []
    add = parts.append
    add('<!DOCTYPE html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n')
    add(f"<title>{esc(page_title)}</title>\n")
    add("<style>" + css + BTN_CSS + "</style>\n</head>\n<body>\n")
    nav = ["Главная", "Пасхалки"] + [n for n, sid in (("Машины", "cars"), ("Читы", "cheats"), ("Кнопки", "controls"), ("WAiNK", "waink"))
                                     if has_section(data, sid)] + ["Файлы", "Форум", "Гостевая книга"]
    add(f'<table class="site"><tr><td class="logo">{game_of(data)["brand"]}<i>-CHEATS</i><small>{game_of(data)["host"]}</small></td>'
        '<td class="slogan">коды, секреты, пасхалки, прохождения</td></tr></table>\n')
    add('<div class="nav">' + " | ".join(lnk(n) for n in nav) + "</div>\n")
    add(f'<div class="crumbs">{lnk("Главная")} &raquo; {lnk("Пасхалки")} &raquo; {game_of(data)["platforms"]} &raquo; '
        f'<b>{esc(meta["game"])}</b></div>\n')
    add(f"<h1>Коды и пасхалки к игре {esc(meta['game'])}</h1>\n")
    add(f'<div class="info">Добавлено: {d}.{m}.{y} | Выпуск №{meta["issue"]} | Записей: {len(numbered)}</div>\n')
    add(f'<p class="intro">{esc(meta["intro"])}</p>\n')
    add(news_html(meta))
    add(
        '<p class="legend">'
        + " &nbsp; ".join(f"{CONFIDENCE_TAGS[k]} {esc(CONFIDENCE_NAMES[k])}" for k in CONFIDENCE_TAGS)
        + "</p>\n"
    )

    groups = chapter_groups(data)
    if groups:
        add("<h2>По главам: что когда открывается</h2>\n")
        for name, items in groups:
            names = ", ".join(iconize(esc(e["title"])) + (f" ({esc(e['chapter_note'])})" if e.get("chapter_note") else "")
                              for e in items)
            add(f'<div class="e"><span class="k">{esc(name)}</span> = {names}</div>\n')

    for sec in data["sections"]:
        if sec.get("type") == "checklist":
            items = data["checklists"].get(sec["id"], [])
            if not items:
                continue
            add(f"<h2>{esc(sec['title'])}</h2>\n")
            if sec.get("hint"):
                add(f'<p class="legend">{esc(sec["hint"])}</p>\n')
            if sec.get("hint"):
                add('<div style="columns:2;column-gap:6mm">')
            for item in items:
                add(f'<div class="ci">[&nbsp;&nbsp;] {esc(item)}</div>\n')
            if sec.get("hint"):
                add("</div>")
            if pic(sec):
                src = f'{img_prefix}{esc(sec["image"])}'
                add(f'<div class="mapfig"><a href="{src}" target="_blank"><img class="map" src="{src}" alt=""></a>'
                    f'{cap(sec)}</div>\n')
            continue

        rows = by_section.get(sec["id"], [])
        if not rows:
            continue
        add(f"<h2>{esc(sec['title'])}</h2>\n")
        poi_started = False
        for _num, e in rows:
            if e.get("kind") == "poi" and not poi_started:
                poi_started = True
                add(f'<h3>{esc(POI_TITLE)}</h3>\n')
            line = (
                f'{CONFIDENCE_TAGS[e["confidence"]]} '
                f'<span class="k">{iconize(esc(e["title"]))}</span> = {render_hint(e["hint"])}'
            )
            if pic(e):
                src = f'{img_prefix}{esc(e["image"])}'
                add(f'<div class="e pic"><div class="fig"><a href="{src}" target="_blank" title="Открыть в полном размере">'
                    f'<img src="{src}" alt=""></a>'
                    f'{cap(e)}</div>{line}</div>\n')
            else:
                add(f'<div class="e">{line}</div>\n')

    add('<div class="clr"></div><hr>\n<div class="bottom">')
    add(f'<p>[ {lnk("Наверх")} ] &nbsp; [ {lnk("Обсудить на форуме")} ] &nbsp; '
        f'[ {lnk("Версия для печати")} ] &nbsp; [ {lnk("Прислать пасхалку")} ]</p>')
    add(f"<p>&copy; 2026 {game_of(data)['brand']}-CHEATS. Последнее обновление: {d}.{m}.{y}</p></div>\n")
    add("</body>\n</html>\n")
    return "".join(parts)


def render_txt(data: dict) -> str:
    meta = data["meta"]
    numbered = numbered_entries(data)
    by_section: dict[str, list[tuple[int, dict]]] = {}
    for num, e in numbered:
        by_section.setdefault(e["section"], []).append((num, e))

    lines: list[str] = []
    lines.append(f"{meta['title']} - {meta['subtitle']} №{meta['issue']}")
    lines.append(f"{meta['date']} · {meta['game']}")
    lines.append("")
    lines.append(meta["intro"])
    if meta.get("news"):
        lines.append("")
        lines.append(meta.get("news_title", "Что нового"))
        lines.extend("- " + x for x in meta["news"])
    lines.append("● подтверждено, ○ одно сообщение, ◇ слух")
    lines.append("=" * 62)

    for sec in data["sections"]:
        if sec.get("type") == "checklist":
            items = data["checklists"].get(sec["id"], [])
            lines.append("")
            lines.append(sec["title"].upper())
            if sec.get("hint"):
                lines.append(f"  {sec['hint']}")
            for i, item in enumerate(items, 1):
                lines.append(f"  [ ] {i}. {item}")
            continue
        rows = by_section.get(sec["id"], [])
        if not rows:
            continue
        lines.append("")
        lines.append(sec["title"].upper())
        poi_started = False
        for num, e in rows:
            if e.get("kind") == "poi" and not poi_started:
                poi_started = True
                lines.append(f"  -- {POI_TITLE} --")
            tag = CONFIDENCE_TAGS[e["confidence"]]
            lines.append(f"  {num:>2}. [{tag}] {e['title']}. {e['hint']}")

    lines.append("")
    lines.append("=" * 62)
    lines.append(f"Записей: {len(numbered)}. Полного списка не существует.")
    return "\n".join(lines) + "\n"


def load_games() -> list[dict] | None:
    out = []
    for g in GAMES.values():
        try:
            out.append(load_data(g["data"]))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"НЕ ПРОЧИТАТЬ {g['data']}: {exc}", file=sys.stderr)
            return None
    return out


def shared_ids(games: list[dict]) -> list[str]:
    """Одинаковые id в разных играх: отметка в одной поставилась бы и в другой."""
    seen: set[str] = set()
    dup = []
    for data in games:
        ids = {e.get("id") for e in data.get("entries", [])} | set(data.get("checklists", {}))
        dup += sorted(str(x) for x in ids & seen)
        seen |= ids
    return [f"id {x} есть в двух играх, нужен свой" for x in dup]


def cmd_check(args: argparse.Namespace) -> int:
    games = load_games()
    if games is None:
        return 2
    import i18n
    failed = 0
    for data in games:
        errors, warnings = validate(data, strict=args.strict)
        if data is games[0]:
            (errors if args.strict else warnings).extend(i18n.problems(data))
        else:
            errors += shared_ids(games)
        for w in warnings:
            print(f"ПРЕДУПРЕЖДЕНИЕ: {w}")
        for e in errors:
            print(f"ОШИБКА: {e}", file=sys.stderr)
        failed += len(errors)
        print(f"{data['meta'].get('game', '?')}. Записей: {len(numbered_entries(data))}. Ошибок: {len(errors)}. Предупреждений: {len(warnings)}.")
    return 1 if failed else 0


def cmd_build(args: argparse.Namespace) -> int:
    games = load_games()
    if games is None:
        return 2
    for data in games:
        errors, warnings = validate(data, strict=args.strict)
        for w in warnings:
            print(f"ПРЕДУПРЕЖДЕНИЕ: {w}")
        if errors:
            for e in errors:
                print(f"ОШИБКА: {e}", file=sys.stderr)
            print("Сборка остановлена: сначала исправь данные.", file=sys.stderr)
            return 1

    out_dir = Path(args.out) if args.out else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    for data in games:
        name = f"{game_of(data)['out']}_{data['meta']['issue']}"
        html_path, txt_path = out_dir / f"{name}.html", out_dir / f"{name}.txt"
        print_path = out_dir / f"{name}_print.html"
        html_path.write_text(render_html(data), encoding="utf-8")
        txt_path.write_text(render_txt(data), encoding="utf-8")
        print_path.write_text(render_print_html(data), encoding="utf-8")
        for p in (html_path, txt_path, print_path):
            print(f"Готово: {p}")
        pdf_path = print_path.with_suffix(".pdf")
        if make_pdf(print_path, pdf_path):
            print(f"Готово: {pdf_path}")
        else:
            print("PDF не собран. HTML для печати готов.")
        print(f"{data['meta']['game']}. Записей: {len(numbered_entries(data))}.")
    if any(e.get("coords") for e in games[0]["entries"]):
        import map_page
        mp = out_dir / "map.html"
        mp.write_text(map_page.render_map(games[0], lang="ru", map_img="../assets/leonida-map.webp",
                                          img_prefix="../", modern_href=f"{game_of(games[0])['out']}_{games[0]['meta']['issue']}.html",
                                          old_href=f"{game_of(games[0])['out']}_{games[0]['meta']['issue']}.html",
                                          alt_href="#", entry_href_prefix=f"{game_of(games[0])['out']}_{games[0]['meta']['issue']}.html#",
                                          need_credit=False), encoding="utf-8")
        print(f"Готово: {mp}")
    return 0


SITE = ROOT / "docs"
REPO_URL = "https://github.com/Dee0n/leonida-eggs"
SITE_URL = "https://dee0n.github.io/leonida-eggs/"
POLLS_API = "https://leonida-polls.leonida-eggs.workers.dev"


def write_seo(data: dict) -> None:
    """Описания для поиска, страницы по темам, карта сайта и файлы из assets/."""
    import seo

    index, modern = SITE / "index.html", SITE / "modern.html"
    title = "LEONIDA: пасхалки и секреты GTA 6, современный вид"
    index.write_text(seo.switch(seo.main_page(index.read_text(encoding="utf-8"), data, SITE_URL), "English", "en/"), encoding="utf-8")
    modern.write_text(seo.with_head(seo.switch(modern.read_text(encoding="utf-8"), "EN", "en/"), title, seo.head(
        SITE_URL, title, "Пасхалки, машины, читы и точки WAiNK в GTA 6. Без спойлеров.", SITE_URL)), encoding="utf-8")
    for name in ("print.html", "print-modern.html"):
        f = SITE / name
        f.write_text(seo.with_head(f.read_text(encoding="utf-8"), "Версия для печати - LEONIDA",
                                   '<meta name="robots" content="noindex, follow">'), encoding="utf-8")
    for topic in seo.TOPICS:
        (SITE / f"{topic[0]}.html").write_text(seo.topic_page(topic, data, SITE_URL, render_hint), encoding="utf-8")
    (SITE / "sitemap.xml").write_text(seo.sitemap(data, SITE_URL), encoding="utf-8")
    for f in (ROOT / "assets").iterdir():
        shutil.copy2(f, SITE / f.name)
    write_en(data)


def write_en(data: dict) -> None:
    """Английская версия в docs/en: index.html - современный вид, old.html - старый."""
    import i18n
    import map_page
    import seo

    out = SITE / "en"
    out.mkdir(exist_ok=True)
    d = i18n.localize(data)
    issues = f"{REPO_URL}/issues"
    links = {"Главная": "./", "Наверх": "#", "Коды": "#cheats", "Пасхалки": "#keys", "Читы": "#cheats", "Машины": "#cars",
             "Ultimate": "#ultimate", "Кнопки": "#controls", "WAiNK": "#waink", "Карта": "map.html", "Версия для печати": "print.html", "Файлы": "print.html",
             "Форум": issues, "Гостевая книга": issues, "Обсудить на форуме": issues, "Прислать пасхалку": f"{issues}/new", "GitHub": REPO_URL}
    desc = (f"{len(d['entries'])} GTA 6 tips: easter eggs, rare cars, cheat codes, WAiNK scans. Where to go and what to press, no spoilers.")
    url = SITE_URL + "en/"
    tags = seo.head(url, seo.EN_TITLE, desc, SITE_URL, "en_US") + seo.alt(SITE_URL, url)
    modern = i18n.ui(render_modern(d, links=dict(links, **{"Печать": "print.html", "PDF": "leonida_easter_eggs_en.pdf"}), img_prefix="../", need_credit=True))
    modern = seo.once(modern, 'href="index.html">Old-school view', 'href="old.html">Old-school view')
    (out / "index.html").write_text(seo.with_head(seo.switch(modern, "RU", "../modern.html"), seo.EN_TITLE, tags), encoding="utf-8")
    old = i18n.ui(render_html(d, links=dict(links, **{"Главная": "old.html", "Современная версия": "./"}), img_prefix="../", need_credit=True))
    foot = '<tr><td colspan="2" class="foot">'
    old = seo.once(old, foot, f"{foot}Separate pages: {seo.topic_links(True)}<br><br>")
    (out / "old.html").write_text(seo.with_head(seo.switch(old, "RU", "../index.html"), seo.EN_TITLE,
                                                seo.head(url, seo.EN_TITLE, desc, SITE_URL, "en_US")), encoding="utf-8")
    pm = out / "print.html"
    pm.write_text(seo.with_head(i18n.ui(render_modern(for_paper(d), img_prefix="../", need_credit=True, print_mode=True, footer_url=url)),
                                "Print version - LEONIDA", '<meta name="robots" content="noindex, follow">'), encoding="utf-8")
    make_pdf(pm, out / "leonida_easter_eggs_en.pdf")
    for topic in seo.TOPICS:
        page = i18n.ui(seo.topic_page_en(topic, data, d, SITE_URL, render_hint))
        (out / f"{seo.EN[topic[0]][0]}.html").write_text(page, encoding="utf-8")
    (out / "map.html").write_text(
        map_page.render_map(d, lang="en", map_img="../leonida-map.webp", img_prefix="../",
                            modern_href="./", old_href="old.html", alt_href="../map.html",
                            entry_href_prefix="./#e-", need_credit=True),
        encoding="utf-8",
    )


def for_paper(data: dict) -> dict:
    """Печать: без фото машин и бонусов, чтобы не раздувать листок."""
    return dict(data, entries=[{k: v for k, v in e.items() if k != "image" or e["section"] not in ("cars", "ultimate")} for e in data["entries"]])


def write_game(data: dict) -> None:
    """Страницы второй игры: своя папка в docs/, оба вида, печать, PDF и txt."""
    import seo

    g = game_of(data)
    out = SITE / g["dir"]
    out.mkdir(exist_ok=True)
    url, base = f"{SITE_URL}{g['dir']}/", game_of(load_data())
    first = data["sections"][0]["id"]
    issues = f"{REPO_URL}/issues"
    links = {"Главная": "./", "Наверх": "#", "Коды": "#cheats", "Пасхалки": f"#{first}", "Читы": "#cheats", "Машины": "#cars", "Кнопки": "#controls", "Версия для печати": "print.html",
             "Файлы": f"{g['out']}.pdf", "Форум": issues, "Гостевая книга": issues, "Обсудить на форуме": issues,
             "Прислать пасхалку": f"{issues}/new", "GitHub": REPO_URL}
    n = len(data["entries"])
    title = f"Пасхалки {g['ru']} ({g['short']}) и чит-коды: где найти, что нажать - {g['brand']}"
    desc = f"{n} подсказок по {g['ru']} ({g['short']}) на русском: пасхалки, машины, чек-листы, чит-коды для PlayStation, Xbox и ПК. Без спойлеров."
    noindex = '<meta name="robots" content="noindex, follow">'

    def save(name: str, page: str, head_title: str, tags: str) -> Path:
        path = out / name
        path.write_text(seo.with_head(page, head_title, tags), encoding="utf-8")
        return path

    head = seo.head(url, title, desc, SITE_URL).replace("og.png", "og5.png").replace('content="LEONIDA"', f'content="{g["brand"]}"')
    save("index.html", render_html(data, links=dict(links, **{"Современная версия": "modern.html", "Другая игра": (base["short"], "../")}),
                                   img_prefix="../", need_credit=True), title, head)
    save("modern.html", render_modern(data, links=dict(links, **{"Печать": "print-modern.html", "PDF": f"{g['out']}_modern.pdf",
                                                               "Другая игра": (base["short"], "../modern.html")}),
                                      img_prefix="../", need_credit=True), title, head)
    # на бумагу фото второй игры не идут: их почти две сотни
    paper = dict(data, entries=[{k: v for k, v in e.items() if k != "image"} for e in data["entries"]])
    plinks = {k: ("index.html" + v if v.startswith("#") else "index.html" if v == "./" else v) for k, v in links.items()}
    plinks["Наверх"] = "#"
    pages = (("print.html", render_print_html(paper, links=plinks, img_prefix="../", need_credit=True, footer_url=url + "print.html"), f"{g['out']}.pdf"),
             ("print-modern.html", render_modern(paper, img_prefix="../", need_credit=True, print_mode=True, footer_url=url + "modern.html"), f"{g['out']}_modern.pdf"))
    for name, page, pdf in pages:
        path = save(name, page, f"{g['short']}: версия для печати - {g['brand']}", noindex)
        print(f"Готово: {out / pdf}" if make_pdf(path, out / pdf) else f"PDF не собран: {pdf}")
    (out / f"{g['out']}.txt").write_text(render_txt(data), encoding="utf-8")
    print(f"Готово: {out / 'index.html'}")


def cmd_site(args: argparse.Namespace) -> int:
    """Публичная версия для GitHub Pages: docs/index.html и PDF без картинок."""
    games = load_games()
    if games is None:
        return 2
    data, others = games[0], games[1:]
    errors = [e for g in games for e in validate(g)[0]] + shared_ids(games)
    if errors:
        for e in errors:
            print(f"ОШИБКА: {e}", file=sys.stderr)
        return 1
    SITE.mkdir(exist_ok=True)
    pdf_name = "leonida_easter_eggs.pdf"
    links = {
        "Главная": "./",
        "Наверх": "#",
        "Коды": "#cheats",
        "Пасхалки": "#keys",
        "Читы": "#cheats",
        "Машины": "#cars", "Ultimate": "#ultimate",
        "Кнопки": "#controls",
        "WAiNK": "#waink",
        "Карта": "map.html",
        "Версия для печати": pdf_name,
        "Файлы": pdf_name,
        "Форум": f"{REPO_URL}/issues",
        "Гостевая книга": f"{REPO_URL}/issues",
        "Обсудить на форуме": f"{REPO_URL}/issues",
        "Прислать пасхалку": f"{REPO_URL}/issues/new?template=egg.yml",
        "GitHub": REPO_URL,
    }
    index = SITE / "index.html"
    # картинки публикуются только с указанием источника (image_source)
    img_dir = SITE / "images"
    if img_dir.exists():
        shutil.rmtree(img_dir)
    img_dir.mkdir()
    published = 0
    for item in [x for game in load_games() for x in game["entries"] + game["sections"]]:
        rel = item.get("image")
        if rel and item.get("image_source") and (ROOT / rel).is_file():
            shutil.copy2(ROOT / rel, SITE / rel)
            published += 1
    print(f"Картинок на сайте: {published}")
    print_page = SITE / "print.html"
    print_links = {k: (("index.html" + v) if v.startswith("#") else ("index.html" if v == "./" else v)) for k, v in links.items()}
    print_links["Наверх"] = "#"
    print_page.write_text(render_print_html(for_paper(data), links=print_links, img_prefix="", need_credit=True,
                                            footer_url=SITE_URL + "print.html"), encoding="utf-8")
    site_links = dict(links, **{"Версия для печати": "print.html", "Современная версия": "modern.html", "Другая игра": (game_of(others[0])["short"], "gta5/")})
    modern_links = dict(links, **{"Другая игра": (game_of(others[0])["short"], "gta5/modern.html"), "Печать": "print-modern.html", "PDF": "leonida_easter_eggs_modern.pdf"})
    (SITE / "modern.html").write_text(render_modern(data, links=modern_links, img_prefix="", need_credit=True), encoding="utf-8")
    pm = SITE / "print-modern.html"
    pm.write_text(render_modern(for_paper(data), img_prefix="", need_credit=True, print_mode=True,
                                footer_url=SITE_URL + "modern.html"), encoding="utf-8")
    if make_pdf(pm, SITE / "leonida_easter_eggs_modern.pdf"):
        print(f"Готово: {SITE / 'leonida_easter_eggs_modern.pdf'}")
    index.write_text(render_html(data, links=site_links, img_prefix="", need_credit=True), encoding="utf-8")
    import map_page
    (SITE / "map.html").write_text(
        map_page.render_map(data, lang="ru", map_img="leonida-map.webp", img_prefix="",
                            modern_href="modern.html", old_href="index.html", alt_href="en/map.html",
                            entry_href_prefix="modern.html#e-", need_credit=True),
        encoding="utf-8",
    )
    print(f"Готово: {print_page}")
    write_seo(data)
    for other in others:
        write_game(other)
    (SITE / "leonida_easter_eggs.txt").write_text(render_txt(data), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Готово: {index}")
    if make_pdf(print_page, SITE / pdf_name):
        print(f"Готово: {SITE / pdf_name}")
    else:
        print("PDF для сайта не собран.")
    return 0


BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def make_pdf(html_path: Path, pdf_path: Path) -> bool:
    """Печатает HTML в PDF через headless Chrome/Edge. Колонтитулы рисует сам листок (@page)."""
    import subprocess

    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if not browser:
        return False
    try:
        pdf_path.unlink(missing_ok=True)
    except PermissionError:
        print(f"PDF открыт в другой программе, закрой его и запусти build ещё раз: {pdf_path}")
        return False
    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
         f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()],
        capture_output=True, timeout=120,
    )
    return pdf_path.exists()


def cmd_new(args: argparse.Namespace) -> int:
    slug = re.sub(r"[^a-z0-9]+", "-", args.id.lower()).strip("-") or "new-entry"
    template = {
        "id": slug,
        "section": args.section,
        "title": args.title,
        "hint": "Куда идти и что нажать. Без описания того, что увидишь.",
        "confidence": "single",
        "sources": [{"name": "Название издания", "url": "https://example.com/..."}],
        "added": "2026-11-24",
        "added_by": "agent",
    }
    print(json.dumps(template, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Листок пасхалок ЛЕОНИДЫ")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--strict", action="store_true", help="предупреждения считать ошибками")
    common.add_argument("--out", default=None, help="куда писать результат (по умолчанию out/)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", parents=[common], help="проверить данные")
    p_check.set_defaults(func=cmd_check)

    p_build = sub.add_parser("build", parents=[common], help="собрать html и txt")
    p_build.set_defaults(func=cmd_build)

    p_site = sub.add_parser("site", help="собрать публичную версию в docs/ (без картинок)")
    p_site.set_defaults(func=cmd_site)

    p_new = sub.add_parser("new", help="напечатать заготовку записи")
    p_new.add_argument("title", help="название записи")
    p_new.add_argument("section", help="id секции, например city")
    p_new.add_argument("--id", default="", help="slug для id (по умолчанию из названия)")
    p_new.set_defaults(func=cmd_new)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
