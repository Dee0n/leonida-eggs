"""Английская версия: тексты записей в data/en.json, строки интерфейса здесь.

python tools/i18n.py stamp <id> [...]   - отметить, что перевод этих записей соответствует русскому тексту
python tools/i18n.py missing            - показать, что не переведено или устарело
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

PATH = Path(__file__).resolve().parent.parent / "data" / "en.json"
CYR = re.compile("[А-Яа-яЁё]")
BTN = {"{TRI}": "Треугольник", "{CIR}": "Круг", "{SQ}": "Квадрат", "{CRS}": "Крест"}

SECTIONS = {
    "keys": "I. Leonida Keys", "city": "II. Vice City", "north": "III. The north and backcountry", "water": "IV. The sea",
    "phone": "V. Phone, radio, magazines", "cars": "VI. Cars: where to get them",
    "ultimate": "VII. Ultimate Edition bonuses: where everything is", "controls": "VIII. Controls: hidden buttons",
    "cheats": "IX. Cheats (after the story only)", "waink": "X. WAiNK: what to scan with your phone",
}
INTRO = ("GTA 6 easter eggs: where each one is and what to do there. We don't say what you will see, so nothing is spoiled.")
NEWS_TITLE = "What's new in issue #2 (since Nov 24)"
NEWS = [
    "52 entries before, 315 now.",
    "New Vehicles section, 81 entries: the whole Randy's Wish List, donks, motorcycles, hidden cars and how to keep a car.",
    "New Cheats section, 62 lines: arrow codes and how to unlock each one.",
    "New Controls section, 20 lines: hidden buttons, shooting range gold, the stash bag glitch.",
    "New Ultimate bonuses section, 17 entries: where everything from the edition is.",
    "WAiNK: all 35 spots instead of 12.",
    "Easter eggs: +36 in the north, +27 in Vice City (Tyrone's labs included), +11 in the Keys, +7 on the water, +2 on the phone.",
    "By chapter: what opens up in which chapter.",
    "Found-it checkmarks synced across devices with a sheet code, and polls.",
    "Modern view, English version and the same sheet for GTA 5.",
]
SOURCES = {"Проверено в игре": "Checked in game", "Игромания": "Igromania"}
POLLS = {
    "best-gta": ("Which GTA is the best?", None), "site": ("How do you like our site?", ["Great!", "It's fine", "Could be better", "It sucks"]),
    "age": ("How old are you?", ["under 14", "14-18", "18-25", "25-35", "over 35"]),
    "platform": ("What do you play GTA 6 on?", ["PS5", "Xbox Series", "Waiting for PC"]),
}
# строки интерфейса, замена идёт от длинных к коротким
UI = {
    "Коды, секреты и пасхалки к ГТА 6. Без спойлеров.": "GTA VI cheats, secrets and easter eggs. No spoilers.",
    "Коды и пасхалки к игре": "Cheats and easter eggs for", "Коды к игре": "Cheats for",
    "LEONIDA: пасхалки, коды и секреты": "LEONIDA: easter eggs, cheats and secrets of",
    "Главная": "Home", "Пасхалки GTA 6": "GTA 6 Easter Eggs", "Пасхалки": "Easter eggs", "Машины": "Cars", "Бонусы Ultimate": "Ultimate bonuses",
    "Читы: как вводить": "Cheats: how to enter", "Читы": "Cheats", "Мои отметки": "My checkmarks", "Управление": "Controls",
    "Версия для печати": "Print version", "Скачать PDF": "For printing", "Форум": "Forum", "Гостевая книга": "Guestbook",
    "Современная версия": "Modern version", "Старый вид": "Old-school view", "Поиск: место, машина, чит": "Search: place, car, cheat",
    "Ничего не нашлось. Попробуй короче.": "Nothing found. Try something shorter.", "Ничего не нашлось": "Nothing found",
    "Новое на сайте:": "New on the site:",
    "Прислать пасхалку": "Submit an easter egg", "Прислать свою": "Submit yours", "Найдено: ": "Found: ", "Найдено:": "Found:", "Найдено": "Found",
    "Спрятать найденное": "Hide found", "Скрыть найденное": "Hide found", "Сохранить и перенести": "Save and transfer", "Разделы": "Sections",
    "По главам: что когда открывается": "By chapter: what unlocks when", "По главам": "By chapter", "Обозначения": "Legend",
    "подтверждено": "confirmed", "Подтверждено": "Confirmed", "одно сообщение": "one report", "Одно сообщение": "One report",
    "слух": "rumor", "Слух": "Rumor", "новое с вашего прошлого визита": "new since your last visit", "Статистика": "Stats",
    "Записей:": "Entries:", "Выпуск:": "Issue:", "Выпуск №": "Issue #", "выпуск №": "issue #", "Обновлено:": "Updated:",
    "Проект на GitHub": "Project on GitHub", "Исходники, данные и история правок:": "Source, data and change history:",
    "Адрес сайта:": "Site address:", "Наш опрос": "Our poll", "Опросы": "Polls", "Опрос": "Poll", "Голосовать": "Vote",
    "Результаты загружаются...": "Loading results...", "Результаты": "Results", "Случайная пасхалка": "Random easter egg",
    "Обнови страницу": "Refresh the page", "записей": "entries", "на GitHub": "on GitHub", "Коды": "Cheats", "Добавлено:": "Added:",
    "Что уже можно найти (ссылки ведут на запись)": "What you can already find (links go to the entry)",
    "Что можно найти, начиная с этого момента": "What you can find from this point on",
    "Глава": "Chapter", "глава": "chapter", "После финала": "After the story", "[наверх]": "[top]", "Где / комбинация": "Where / combo",
    "Что делать": "What to do", "Скрин:": "Screenshot:", "скрин:": "screenshot:", "(нажми для увеличения)": "(click to enlarge)",
    "Отсылки: прийти и посмотреть": "References: go and see", "Отсылки": "References", "Сканы WAiNK": "WAiNK scans",
    "Только пешком: рядом телефон завибрирует. Зажми крестовину вверх, открой WAiNK и наведи камеру. 100 сканов из 108 дают трофей.":
        "On foot only: your phone vibrates when one is near. Hold D-pad up, open WAiNK and point the camera. 100 scans out of 108 give a trophy.",
    "Источники (осторожно: в заголовках статей есть спойлеры)": "Sources (careful: article titles contain spoilers)", "Источники:": "Sources:",
    "При копировании материалов ссылка на сайт обязательна.": "If you copy our materials, please link to the site.",
    "Последнее обновление:": "Last update:", "Сайт лучше всего смотрится в Internet Explorer 6.0 при разрешении 1024x768":
        "Best viewed in Internet Explorer 6.0 at 1024x768", "Меню": "Menu", " из ": " of ", "Сохранено на сервере.": "Saved on the server.",
    "Такого кода нет.": "No such code.", "Нет связи. Отметки остались в этом браузере.": "No connection. Your checkmarks stay in this browser.",
    "Твой код листка:": "Your sheet code:", "Запиши его. Введи на другом устройстве, и отметки появятся там.":
        "Write it down. Enter it on another device and your checkmarks will appear there.",
    "Скопировать": "Copy", "Отвязать это устройство": "Unlink this device",
    "Отметки лежат в этом браузере. Чтобы не потерять их и видеть на телефоне и компьютере, получи код. Почта и пароль не нужны.":
        "Your checkmarks are stored in this browser. Get a code to keep them safe and see them on your phone and computer. No email or password needed.",
    "Получить код": "Get a code", "Уже есть код:": "Already have a code:", "10 букв и цифр": "10 letters and digits", "Подключить": "Connect",
    "Создаю код...": "Creating a code...", "Сегодня кодов с этого адреса уже много. Попробуй завтра.": "Too many codes from this address today. Try tomorrow.",
    "Не вышло, попробуй позже.": "That didn't work, try later.", "В коде 10 знаков.": "The code has 10 characters.", "Проверяю...": "Checking...",
    "Подключено.": "Connected.", "Отвязано. Отметки в этом браузере остались.": "Unlinked. The checkmarks in this browser remain.",
    "Скопировано.": "Copied.", "Перепиши вручную.": "Copy it by hand.", "Закрыть": "Close", '"новое"': '"new"', ">новое<": ">new<",
    "Всего ответов: ": "Total votes: ", "Всего ответов": "Total votes", "Спасибо, ваш голос учтён!": "Thanks, your vote is counted!",
    "Вы уже голосовали.": "You have already voted.", "Выберите вариант ответа!": "Pick an option!", "Загрузка...": "Loading...",
    "Отметить найденным": "Mark as found", "Печать": "Print", "Отметки": "Checkmarks", "Назад": "Back", "Выбрать": "Select", "Поиск": "Search", "Карта": "Map",
    "Сбросить": "Reset", "Пред.": "Prev", "К списку": "List", "След.": "Next", "[показать]": "[show]", "[скрыть]": "[hide]", "гл. ": "ch. ",
    "Треугольник": "Triangle", "Круг": "Circle", "Квадрат": "Square", "Крест": "Cross",
    "зелёная точка: подтверждено двумя источниками и больше": "green dot: confirmed by two or more sources",
    "жёлтая: пока один источник": "yellow: one source so far",
}


def load() -> dict:
    return json.loads(PATH.read_text(encoding="utf-8"))


def stamp(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def entry_ru(e: dict) -> str:
    return "\n".join((e["title"], e["hint"], e.get("chapter_note", "")))


def problems(data: dict, en: dict | None = None) -> list[str]:
    en = en or load()
    out = []
    for e in data["entries"]:
        t = en["entries"].get(e["id"])
        if not t:
            out.append(f"en.json: нет перевода {e['id']}")
        elif t["ru"] != stamp(entry_ru(e)):
            out.append(f"en.json: перевод {e['id']} устарел, русский текст изменился")
        elif CYR.search(t["title"] + t["hint"] + t.get("note", "")):
            out.append(f"en.json: в переводе {e['id']} русские буквы")
    out += [f"en.json: нет перевода раздела {s['id']}" for s in data["sections"] if s["id"] not in SECTIONS]
    for it in data["checklists"]["waink"]:
        if stamp(it) not in en["waink"]:
            out.append(f"en.json: нет перевода пункта WAiNK: {it[:40]}")
    return out


def _btn(text: str) -> str:
    for k, v in BTN.items():
        text = text.replace(k, v)
    return text


def localize(data: dict) -> dict:
    """Копия данных на английском. Записи без перевода пропускаются."""
    en, d = load(), copy.deepcopy(data)
    d["meta"]["intro"] = INTRO
    if d["meta"].get("news"):
        d["meta"]["news_title"], d["meta"]["news"] = NEWS_TITLE, NEWS
    d["entries"] = [e for e in d["entries"] if e["id"] in en["entries"]]
    for e in d["entries"]:
        t = en["entries"][e["id"]]
        e["title"], e["hint"] = _btn(t["title"]), _btn(t["hint"])
        e.pop("chapter_note", None)
        if t.get("note"):
            e["chapter_note"] = t["note"]
    for s in d["sections"]:
        s["title"] = SECTIONS.get(s["id"], s["id"])
    for item in d["entries"] + d["sections"]:
        for s in item.get("sources", []) + ([item["image_source"]] if item.get("image_source") else []):
            s["name"] = re.sub(r"\(по ([^)]*) и ([^)]*)\)", r"(via \1 and \2)", SOURCES.get(s["name"], s["name"]))
            if CYR.search(s["name"]):
                s["name"] = urlparse(s["url"]).netloc.removeprefix("www.")
    # номера отметок WAiNK считаются по месту в списке, поэтому непереведённый пункт остаётся на месте
    d["checklists"]["waink"] = [en["waink"].get(stamp(i), "Not translated yet") for i in d["checklists"]["waink"]]
    return d


def ui(page: str) -> str:
    """Переводит интерфейс готовой страницы."""
    page = re.sub(r"/\*(?:(?!\*/).)*[А-Яа-яЁё](?:(?!\*/).)*\*/", "", page, flags=re.S)
    page = re.sub(r"(?m)^\s*//[^\n]*[А-Яа-яЁё][^\n]*$", "", page)
    page = re.sub(r"(?m)\s+//[^\n\"'<]*[А-Яа-яЁё][^\n\"'<]*$", "", page)
    page = re.sub(r"\(?и все (\d+) известных кодов в разделе читов\)?", r"(and all \1 known codes in the cheats section)", page)
    page = page.replace('lang="ru"', 'lang="en"')
    polls = json.loads((PATH.parent / "polls.json").read_text(encoding="utf-8"))
    table = dict(UI)
    for p in polls:
        q, opts = POLLS.get(p["id"], (p["question"], None))
        table[p["question"]] = q
        table.update({o: t for o, t in zip(p["options"], opts or []) if CYR.search(o)})
    for k in sorted(table, key=len, reverse=True):
        page = page.replace(k, table[k])
    return page


def main(argv: list[str]) -> int:
    data = json.loads((PATH.parent / "entries.json").read_text(encoding="utf-8"))
    en = load()
    if argv[:1] == ["missing"]:
        print("\n".join(problems(data, en)) or "Всё переведено.")
        return 0
    if argv[:1] == ["stamp"] and argv[1:]:
        ru = {e["id"]: e for e in data["entries"]}
        for i in argv[1:]:
            en["entries"][i]["ru"] = stamp(entry_ru(ru[i]))
        PATH.write_text(json.dumps(en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
