#!/usr/bin/env python3
"""Тесты проекта. Запуск: python -m unittest discover -s tests -v"""

from __future__ import annotations

import copy
import sys
import json
import re
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import build  # noqa: E402


class DataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = build.load_data()

    def test_data_valid(self) -> None:
        errors, _warnings = build.validate(self.data)
        self.assertEqual(errors, [])

    def test_numbering_is_contiguous(self) -> None:
        numbers = [n for n, _e in build.numbered_entries(self.data)]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_ids_unique(self) -> None:
        ids = [e["id"] for e in self.data["entries"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_sections_known(self) -> None:
        known = {s["id"] for s in self.data["sections"]}
        for entry in self.data["entries"]:
            self.assertIn(entry["section"], known)


class RenderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = build.load_data()

    def test_html_has_all_entries(self) -> None:
        html = build.render_html(self.data)
        self.assertIn("<!DOCTYPE html>", html)
        for entry in self.data["entries"]:
            self.assertIn(build.iconize(build.esc(entry["title"])), html)

    def test_modern_has_all_entries(self) -> None:
        html = build.render_modern(self.data)
        printed = build.render_modern(self.data, print_mode=True)
        for entry in self.data["entries"]:
            self.assertIn(build.iconize(build.esc(entry["title"])), html)
            self.assertIn(build.iconize(build.esc(entry["title"])), printed)

    def test_txt_has_all_entries(self) -> None:
        txt = build.render_txt(self.data)
        for entry in self.data["entries"]:
            self.assertIn(entry["title"], txt)

    def test_html_escapes_markup(self) -> None:
        data = copy.deepcopy(self.data)
        data["entries"][0]["title"] = "<script>alert(1)</script>"
        html = build.render_html(data)
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)


class ExtendTests(unittest.TestCase):
    """Проверяет, что листок действительно дополняемый."""

    def setUp(self) -> None:
        self.data = build.load_data()

    def test_inserting_entry_renumbers(self) -> None:
        data = copy.deepcopy(self.data)
        before = len(build.numbered_entries(data))
        new_entry = {
            "id": "test-insert",
            "section": data["sections"][0]["id"],
            "title": "Тестовая вставка",
            "hint": "Проверка нумерации.",
            "confidence": "single",
            "sources": [{"name": "test", "url": "https://example.com"}],
            "added": "2026-11-24",
            "added_by": "test",
        }
        data["entries"].insert(0, new_entry)
        numbers = [n for n, _e in build.numbered_entries(data)]
        self.assertEqual(len(numbers), before + 1)
        self.assertEqual(numbers[0], 1)
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
        self.assertEqual(build.numbered_entries(data)[0][1]["id"], "test-insert")

    def test_confirmed_with_one_source_is_warned(self) -> None:
        data = copy.deepcopy(self.data)
        data["entries"][0]["confidence"] = "confirmed"
        data["entries"][0]["sources"] = [{"name": "one", "url": "https://example.com"}]
        errors, warnings = build.validate(data)
        self.assertTrue(any("2 источника" in w for w in warnings))
        errors_strict, _ = build.validate(data, strict=True)
        self.assertTrue(any("2 источника" in e for e in errors_strict))

    def test_spoiler_word_is_warned(self) -> None:
        data = copy.deepcopy(self.data)
        data["entries"][0]["hint"] = "Внутри тебя ждёт награда."
        _errors, warnings = build.validate(data)
        self.assertTrue(any("награда" in w for w in warnings))

    def test_unknown_section_is_error(self) -> None:
        data = copy.deepcopy(self.data)
        data["entries"][0]["section"] = "nowhere"
        errors, _ = build.validate(data)
        self.assertTrue(any("неизвестная секция" in e for e in errors))


class MarksTests(unittest.TestCase):
    def test_every_entry_can_be_marked(self) -> None:
        data = build.load_data()
        old, modern = build.render_html(data), build.render_modern(data)
        for e in data["entries"]:
            for page in (old, modern):
                if e["section"] in build.NO_MARK:
                    self.assertNotIn(f'data-mark="{e["id"]}"', page)
                else:
                    self.assertIn(f'data-mark="{e["id"]}"', page)


class PollsTests(unittest.TestCase):
    def test_both_views_show_every_poll(self) -> None:
        data = build.load_data()
        polls = json.loads((build.ROOT / "data" / "polls.json").read_text(encoding="utf-8"))
        for page in (build.render_html(data), build.render_modern(data)):
            for poll in polls:
                (self.assertIn if "gta6" in poll["games"] else self.assertNotIn)(f'data-poll="{poll["id"]}"', page)

    def test_second_game_polls(self) -> None:
        data = build.load_games()[1]
        polls = json.loads((build.ROOT / "data" / "polls.json").read_text(encoding="utf-8"))
        for page in (build.render_html(data), build.render_modern(data)):
            for poll in polls:
                (self.assertIn if "gta5" in poll["games"] else self.assertNotIn)(f'data-poll="{poll["id"]}"', page)

    def test_every_picture_is_on_the_site(self) -> None:
        for page in sorted((build.ROOT / "docs").rglob("*.html")):
            for src in re.findall(r'<img[^>]*src="([^"]*images/[^"]+)"', page.read_text(encoding="utf-8")):
                self.assertTrue((page.parent / src).is_file(), f"{page}: {src}")

    def test_site_has_no_dead_links(self) -> None:
        for page in sorted((build.ROOT / "docs").rglob("*.html")):
            text = page.read_text(encoding="utf-8")
            body = re.sub(r"<script.*?</script>", "", text, flags=re.S)
            ids = set(re.findall(r'(?:id|name)="([^"]+)"', text)) | {"top", ""}
            for m in re.finditer(r'<a\b[^>]*href="#([^"]*)"[^>]*>', body):
                self.assertIn(m[1], ids, page.name)
                if not m[1] and "print" not in page.name:
                    self.assertRegex(m[0], "data-mopen|class=", f"{page}: {m[0]}")


class SeoTests(unittest.TestCase):
    def test_every_entry_is_on_exactly_one_topic_page(self) -> None:
        import seo
        data = build.load_data()
        for e in data["entries"]:
            n = sum(1 for t in seo.TOPICS if t[3] and t[3](e))
            self.assertEqual(n, 1, e["id"])
        for t in seo.TOPICS:
            self.assertIn('rel="canonical"', seo.topic_page(t, data, build.SITE_URL, build.render_hint))


class GamesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.games = build.load_games()

    def test_every_game_is_valid_and_ids_do_not_clash(self) -> None:
        for data in self.games:
            self.assertEqual(build.validate(data, strict=True)[0], [])
        self.assertEqual(build.shared_ids(self.games), [])

    def test_second_game_renders_everywhere_without_gta6(self) -> None:
        data = self.games[1]
        pages = [build.render_html(data), build.render_modern(data), build.render_modern(data, print_mode=True), build.render_print_html(data)]
        for page in pages:
            for e in data["entries"]:
                self.assertIn(build.iconize(build.esc(e["title"])), page)
            for alien in ("ГТА 6", "data-poll=\"platform", "Бонусы Ultimate", "#chapters", "LEONIDA", "narod.ru"):
                self.assertNotIn(alien, page)

    def test_every_checklist_item_is_shown_and_markable(self) -> None:
        data = self.games[1]
        old, modern = build.render_html(data), build.render_modern(data)
        for sid, items in data["checklists"].items():
            for page in (old, modern):
                for i, item in enumerate(items):
                    self.assertIn(f'data-mark="{sid}-{i}"', page)
                    self.assertIn(build.esc(item), page)
            for item in items:
                self.assertIn(build.esc(item), build.render_print_html(data))

    def test_menu_links_between_games(self) -> None:
        for data in self.games:
            for render in (build.render_html, build.render_modern):
                self.assertIn('href="other/"', render(data, links={"Другая игра": ("Другая", "other/")}))

    def test_pad_codes_match_between_platforms(self) -> None:
        pad = {"Крест": "A", "Круг": "B", "Квадрат": "X", "Треугольник": "Y", "L1": "LB", "R1": "RB", "L2": "LT", "R2": "RT"}
        n = 0
        for e in self.games[1]["entries"]:
            if e["section"] == "cheats" and e["hint"].startswith("PS: "):
                ps, xbox = e["hint"][4:].split(". Xbox: ")
                self.assertEqual([pad.get(x, x) for x in ps.split()], xbox.split(". ПК")[0].split(), e["id"])
                n += 1
        self.assertEqual(n, 31)


class EnglishTests(unittest.TestCase):
    def test_everything_translated_and_no_cyrillic(self) -> None:
        import i18n
        import seo
        data = build.load_data()
        self.assertEqual(i18n.problems(data), [])
        d = i18n.localize(data)
        pages = [build.render_html(d), build.render_modern(d), build.render_modern(d, print_mode=True)]
        pages += [seo.topic_page_en(t, data, d, build.SITE_URL, build.render_hint) for t in seo.TOPICS]
        for page in map(i18n.ui, pages):
            self.assertNotRegex(page, "[А-Яа-яЁё]")

    def test_changed_russian_text_marks_translation_stale(self) -> None:
        import i18n
        data = build.load_data()
        data["entries"][0]["hint"] += " Новое."
        self.assertEqual(len(i18n.problems(data)), 1)


class MapTests(unittest.TestCase):
    def test_map_renders_all_coords(self) -> None:
        import map_page
        data = build.load_data()
        html = map_page.render_map(data, lang="ru")
        with_coords = [e for e in data["entries"] if e.get("coords")]
        self.assertGreater(len(with_coords), 50)
        for e in with_coords:
            self.assertIn(e["id"], html)

    def test_invalid_coords_is_error(self) -> None:
        data = copy.deepcopy(build.load_data())
        data["entries"][0]["coords"] = [9999, 9999]
        errors, _ = build.validate(data)
        self.assertTrue(any("coords" in err for err in errors))


if __name__ == "__main__":
    unittest.main()
