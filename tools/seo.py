"""Для поиска: описания страниц, карта сайта и страницы по темам. Всё собирается из data/entries.json."""
from __future__ import annotations

import html
import re

esc = html.escape
CONF = {"confirmed": "подтверждено", "single": "один источник", "rumor": "слух"}
MAIN_TITLE = "Пасхалки ГТА 6 (GTA 6): где найти, читы, машины, секреты - LEONIDA"


def _sec(*ids):
    return lambda e: e["section"] in ids


def _randy(e):
    return e["id"].startswith("car-randy") or e["title"].startswith("Список Рэнди")


def _donk(e):
    return e["section"] == "cars" and "донк" in e["title"].lower()


PLACES = ("keys", "city", "north", "water", "phone")
# файл, заголовок, описание, отбор записей (None - чек-лист WAiNK)
TOPICS = [
    ("pashalki", "Пасхалки ГТА 6 (GTA 6) без спойлеров: где найти", "Где искать пасхалки ГТА 6 и что нажать: место, условия, коды. Без спойлеров.",
     lambda e: e["section"] in PLACES and e.get("kind") != "poi" and not e["id"].startswith(("tyrone-", "tommy-"))),
    ("otsylki", "Отсылки в GTA 6: куда прийти и посмотреть", "Отсылки ГТА 6 к фильмам, сериалам и прошлым играм: точные места.",
     lambda e: e["section"] in PLACES and e.get("kind") == "poi"),
    ("spisok-rendi", "Список Рэнди в GTA 6: где найти все машины", "Randy's Wish List в GTA 6: места машин в ГТА 6, Key Cloner, код, запасные точки.", _randy),
    ("mashiny", "Редкие машины GTA 6: где взять", "Спрятанные и редкие машины ГТА 6: место, трекер, Key Cloner и как оставить себе.",
     lambda e: e["section"] == "cars" and not _randy(e) and not _donk(e)),
    ("donki", "Донки в GTA 6: где найти", "Где стоят донки в ГТА 6: машины на огромных дисках, районы и условия.", _donk),
    ("laboratorii-tayrona", "Лаборатории Тайрона в GTA 6 (Kitty Litter): где все", "Все лаборатории Kitty Litter для Тайрона в ГТА 6: районы, входы, код. Без спойлеров.",
     lambda e: e["id"].startswith("tyrone-")),
    ("podstantsii", "Подстанции LPL и радиовышка в GTA 6: порядок и кнопки", "Радиовышка в Ки-Ленто и подстанции LPL в ГТА 6: порядок действий и кнопки PS5 и Xbox. Без спойлеров.",
     lambda e: e["id"].startswith("tommy-")),
    ("waink", "WAiNK в GTA 6: все точки для сканирования", "Список диковин WAiNK в ГТА 6: что и где сканировать телефоном.", None),
    ("chity", "Читы ГТА 6 (GTA 6): коды для PS5 и Xbox", "Чит-коды ГТА 6 стрелками и как открыть каждый.", _sec("cheats")),
    ("bonusy-ultimate", "Бонусы GTA 6 Ultimate Edition: где что лежит", "Где забрать вещи из ГТА 6 Ultimate Edition: магазины, машины, катер.", _sec("ultimate")),
    ("upravlenie", "Управление GTA 6: неочевидные кнопки", "Неочевидные кнопки и приёмы управления в ГТА 6.", _sec("controls")),
]

CSS = """body{margin:0;background:#6d8fb5;font:16px/1.5 Verdana,Tahoma,Arial,sans-serif;color:#111}
main{max-width:760px;margin:0 auto;background:#fff;padding:16px;overflow-wrap:anywhere}
a{color:#00a}h1{font-size:24px;line-height:1.25;color:#036;margin:12px 0}
h2{font-size:17px;line-height:1.35;color:#036;margin:22px 0 4px;border-top:1px solid #c5d3e2;padding-top:14px}
p{margin:4px 0}.s{font-size:13px;color:#555}.n a{display:inline-block;padding:8px 12px 8px 0}li{margin:6px 0}"""


def head(url: str, title: str, desc: str, base: str, loc: str = "ru_RU") -> str:
    """Теги для поиска и для превью ссылки."""
    t, d, u, img = esc(title), esc(desc), esc(url), esc(base + ("og.png" if loc == "ru_RU" else "og-en.png"))
    return (f'<meta name="description" content="{d}"><link rel="canonical" href="{u}">'
            f'<meta property="og:type" content="website"><meta property="og:locale" content="{loc}">'
            f'<meta property="og:site_name" content="LEONIDA"><meta property="og:title" content="{t}">'
            f'<meta property="og:description" content="{d}"><meta property="og:url" content="{u}">'
            f'<meta property="og:image" content="{img}"><meta name="twitter:card" content="summary_large_image">')


def with_head(page: str, title: str, tags: str) -> str:
    """Ставит заголовок и теги в готовую страницу."""
    out, n = re.subn(r"<title>[^<]*</title>", lambda _m: f"<title>{esc(title)}</title>{tags}", page, count=1)
    if n != 1:
        raise ValueError("на странице нет <title>")
    return out


EN = {
    "pashalki": ("easter-eggs", "GTA 6 easter eggs: locations", "Where to find GTA 6 easter eggs and what to press: place, conditions, codes. No spoilers."),
    "otsylki": ("references", "GTA 6 references: where to go and see them", "GTA 6 references to movies, shows and older games: exact places."),
    "spisok-rendi": ("randys-wish-list", "Randy's Wish List in GTA 6: all car locations", "Randy's Wish List car locations, Key Cloner, code and spare spots."),
    "mashiny": ("rare-cars", "GTA 6 rare cars: locations", "Hidden and rare cars in GTA 6: place, tracker, Key Cloner and how to keep them."),
    "donki": ("donks", "GTA 6 donks: where to find them", "Donk locations in GTA 6: districts and conditions."),
    "laboratorii-tayrona": ("kitty-litter-labs", "Kitty Litter labs in GTA 6: all locations", "All of Tyrone's Kitty Litter labs in GTA 6: districts, entrances, code."),
    "podstantsii": ("substations", "LPL substations and radio tower in GTA 6: order and buttons", "Key Lento radio tower and LPL substations: steps and buttons for PS5 and Xbox."),
    "waink": ("waink", "WAiNK in GTA 6: all scan locations", "WAiNK curiosities in GTA 6: what to scan and where."),
    "chity": ("cheats", "GTA 6 cheat codes for PS5 and Xbox", "GTA 6 cheat codes in arrows and how to unlock each one."),
    "bonusy-ultimate": ("ultimate-bonuses", "GTA 6 Ultimate Edition bonuses: where everything is", "Where to get GTA 6 Ultimate Edition items: shops, cars, boat."),
    "upravlenie": ("controls", "GTA 6 controls: hidden buttons", "Hidden buttons and control tricks in GTA 6."),
}
EN_TITLE = "GTA 6 easter eggs, cheats, cars and secrets - LEONIDA sheet"
EN_CONF = {"confirmed": "Confirmed", "single": "One source", "rumor": "Rumor"}


def topic_links(en: bool = False) -> str:
    return " | ".join(f'<a href="{EN[s][0]}.html">{esc(EN[s][1])}</a>' if en else f'<a href="{s}.html">{esc(t)}</a>' for s, t, _d, _f in TOPICS)


def alt(ru_url: str, en_url: str) -> str:
    """Связь русской и английской страниц для поисковиков."""
    return (f'<link rel="alternate" hreflang="ru" href="{esc(ru_url)}"><link rel="alternate" hreflang="en" href="{esc(en_url)}">'
            f'<link rel="alternate" hreflang="x-default" href="{esc(en_url)}">')


def once(page: str, mark: str, new: str) -> str:
    if page.count(mark) != 1:
        raise ValueError(f"на странице не найдено место: {mark}")
    return page.replace(mark, new)


def switch(page: str, label: str, href: str) -> str:
    """Ссылка на другой язык: в меню старого вида или в шапке современного."""
    nav, hud = '<tr><td colspan="2" class="navbar">', '<a href="#" data-mopen>'
    a = f'<a class="lang" href="{href}">{label}</a>'
    if nav in page:
        return once(page, nav, f"{nav}{a}<span>|</span>")
    i = page.index(hud)
    return page[:i] + a + page[i:]


def main_page(page: str, data: dict, base: str) -> str:
    desc = (f"{len(data['entries'])} подсказок по ГТА 6 (GTA 6) на русском: пасхалки, редкие машины, чит-коды, WAiNK. "
            "Куда идти и что нажать, без спойлеров.")
    page = with_head(page, MAIN_TITLE, head(base, MAIN_TITLE, desc, base) + alt(base, base + "en/"))
    mark = '<tr><td colspan="2" class="foot">'
    if page.count(mark) != 1:
        raise ValueError("не нашёл подвал главной страницы")
    return page.replace(mark, f'{mark}Отдельными страницами: {topic_links()}<br><br>')


def topic_page(topic: tuple, data: dict, base: str, render_hint) -> str:
    slug, title, desc, pick = topic
    body = []
    if pick is None:
        body.append("<ol>" + "".join(f"<li>{esc(i)}</li>" for i in data["checklists"]["waink"]) + "</ol>")
        n = len(data["checklists"]["waink"])
    else:
        rows = [e for e in data["entries"] if pick(e)]
        n = len(rows)
        for e in rows:
            src = ", ".join(f'<a href="{esc(s["url"])}">{esc(s["name"])}</a>' for s in e["sources"])
            ch = f"Глава {e['chapter']}. " if e.get("chapter") else ""
            body.append(f'<h2 id="{esc(e["id"])}">{esc(e["title"])}</h2><p>{render_hint(e["hint"])}</p>'
                        f'<p class="s">{ch}{CONF[e["confidence"]].capitalize()}. {src}</p>')
    if not n:
        raise ValueError(f"тема {slug}: нет записей")
    return ('<!DOCTYPE html>\n<html lang="ru"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title>{head(f"{base}{slug}.html", title, desc, base)}{alt(f"{base}{slug}.html", f"{base}en/{EN[slug][0]}.html")}<style>{CSS}</style></head>\n<body><main>'
            f'<p class="n"><a href="./">Весь листок</a> <a href="modern.html">Современный вид</a> <a href="en/{EN[slug][0]}.html">English</a></p><h1>{esc(title)}</h1>'
            f'<p>{esc(desc)}</p><p class="s">Записей: {n}. Обновлено: {esc(str(data["meta"]["date"]))}. Собрано по открытым гайдам, '
            f'источники под каждой записью{" указаны в листке" if pick is None else ""}.</p>\n'
            + "\n".join(body) + f'\n<h2>Ещё по GTA 6</h2><p class="n">{topic_links()}</p></main></body></html>\n')


def topic_page_en(topic: tuple, data_ru: dict, data: dict, base: str, render_hint) -> str:
    """Английская страница темы. Записи отбираются по русским данным: отбор смотрит на русские названия."""
    slug, _t, _d, pick = topic
    name, title, desc = EN[slug]
    url = f"{base}en/{name}.html"
    if pick is None:
        items = data["checklists"]["waink"]
        n, body = len(items), ["<ol>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ol>"]
    else:
        ids = {e["id"] for e in data_ru["entries"] if pick(e)}
        rows = [e for e in data["entries"] if e["id"] in ids]
        n, body = len(rows), []
        for e in rows:
            src = ", ".join(f'<a href="{esc(s["url"])}">{esc(s["name"])}</a>' for s in e["sources"])
            ch = f"Chapter {e['chapter']}. " if e.get("chapter") else ""
            body.append(f'<h2 id="{esc(e["id"])}">{esc(e["title"])}</h2><p>{render_hint(e["hint"])}</p>'
                        f'<p class="s">{ch}{EN_CONF[e["confidence"]]}. {src}</p>')
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title>{head(url, title, desc, base, "en_US")}{alt(f"{base}{slug}.html", url)}<style>{CSS}</style></head>\n<body><main>'
            f'<p class="n"><a href="./">Full sheet</a> <a href="old.html">Old-school view</a> <a href="../{slug}.html" lang="ru">RU</a></p>'
            f'<h1>{esc(title)}</h1><p>{esc(desc)}</p><p class="s">Entries: {n}. Updated: {esc(str(data["meta"]["date"]))}. '
            'Collected from public guides.</p>\n'
            + "\n".join(body) + f'\n<h2>More GTA 6</h2><p class="n">{topic_links(True)}</p></main></body></html>\n')


def sitemap(data: dict, base: str) -> str:
    urls = ([base, base + "modern.html", base + "map.html"]
            + [f"{base}{t[0]}.html" for t in TOPICS]
            + [base + "gta5/", base + "en/", base + "en/map.html"]
            + [f"{base}en/{EN[t[0]][0]}.html" for t in TOPICS])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{esc(u)}</loc><lastmod>{data['meta']['date']}</lastmod></url>\n" for u in urls) + "</urlset>\n")
