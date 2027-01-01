#!/usr/bin/env python3
"""Tests for where `chrome-tab open` puts a page (0.2.0 home window, 0.4.0 tab groups).

Background: sessions pass `--window "<topic>"`, and until 0.2.0 a topic no window had got
a brand-new window (76 of them, 14 Aug–17 Sep 2026). Since 0.2.0 such pages go to the home
window. Since 0.4.0 (the user's ideal, 17 Sep 2026) every page lands in a tab group: the matching
group if one exists, in whichever window it lives, else a new group named after the topic
in the home window. These tests pin that rule with the user's real group names as cases (personal ones renamed):

  * the loose matcher: "mail archive" → "Mail archive", "Furniture" → "Furnitures",
    "UChicago mail archive" → "Mail archive"; "Berkeley seminars" ≠ "Berkeley funding";
    "FE" only matches "FE"; Claude-in-Chrome's groups never match;
  * the topic name's sources, in order: --group, the --window name given on this call, the
    session's earlier group, the file's project folder, the current folder;
  * placement: follow a matching group into its window; else the home window, new group;
    an explicit --window keeps the page in that window; --new-window still works;
  * without the helper (no groups): the 0.2.0 behaviour, window only;
  * the user's grouping comes first (0.7.0): a grouped page stays in its group, and a new
    version of it, or another page of its set, joins that group.

Pure logic: nothing here talks to Chrome.
Run:  python3 scripts/test-target.py
"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "chrome-tab"


def load():
    loader = importlib.machinery.SourceFileLoader("chrome_tab_under_test", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


ct = load()


def win(i, name, title=None, minimized=False):
    return {"index": i, "id": str(940000000 + i), "given_name": name, "tabs": 1,
            "minimized": minimized, "title": title if title is not None else name}


# The user's windows and groups as `chrome-tab list` showed them on 2026-09-17 21:12 (personal
# names swapped for neutral ones with the same shape), plus an
# unnamed window whose active-tab title carries a topic word.
WINDOWS = [
    win(1, "bottom-up app", minimized=True),
    win(2, "LLM and Culture", minimized=True),
    win(3, "FE"),
    win(4, "Happiness Study"),
    win(5, "miscellaneous"),
    win(7, "", title="Furniture deals - Google Search"),
]
GROUPS = {
    "bottom-up app": ["Application", "Method", "August's"],
    "LLM and Culture": ["LLM", "Age"],
    "FE": ["pre-reg", "FE4", "FE4 prescreen", "✅Claude"],
    "Happiness Study": [],
    "miscellaneous": ["Tax", "Furnitures", "Urgent", "lease renewal", "Choir", "Dentist", "orientation",
                      "backup", "Mail archive", "music", "talks", "air", "chrome-tab"],
    "": [],
}
EXT = [{"id": int(w["id"]), "groups": [{"id": 1000 + i, "title": t, "color": "blue", "tabs": 1}
                                        for i, t in enumerate(GROUPS[w["given_name"]])]} for w in WINDOWS]
HOME = "miscellaneous"


class Matcher(unittest.TestCase):
    def test_same_name_any_case_or_punctuation(self):
        self.assertEqual(ct.group_score("mail archive", "Mail archive"), 2)
        self.assertEqual(ct.group_score("chrome tab", "chrome-tab"), 2)
        self.assertEqual(ct.group_score("FE", "FE"), 2)

    def test_loose_matches_the_user_wanted(self):
        self.assertEqual(ct.group_score("Furniture", "Furnitures"), 1)
        self.assertEqual(ct.group_score("UChicago mail archive", "Mail archive"), 1)
        self.assertEqual(ct.group_score("lease", "lease renewal"), 1)

    def test_no_false_friends(self):
        self.assertEqual(ct.group_score("Berkeley seminars", "Berkeley funding"), 0)
        self.assertEqual(ct.group_score("FE", "FE4"), 0)              # short names: exact only
        self.assertEqual(ct.group_score("air", "Mail archive"), 0)
        self.assertEqual(ct.group_score("to do", "todo"), 0)
        self.assertEqual(ct.group_score("Home Office", "Furnitures"), 0)

    def test_initials(self):
        self.assertEqual(ct.group_score("FE", "Free Expression"), 1)
        self.assertEqual(ct.group_score("fe", "Free Expression"), 0)    # lower case is a word
        self.assertEqual(ct.group_score("FE", "Furnitures"), 0)

    def test_claude_in_chrome_groups_never_match(self):
        for title in ("Claude", "✅Claude", "⌛Claude", "Claude (MCP)"):
            self.assertEqual(ct.group_score("Claude", title), 0)
            self.assertEqual(ct.group_score("Claude sessions", title), 0)

    def test_find_group_prefers_exact_then_home(self):
        ext = [{"id": 1, "groups": [{"id": 11, "title": "Furnitures"}]},
               {"id": 2, "groups": [{"id": 22, "title": "Furniture"}]}]
        self.assertEqual(ct.find_group("furniture", ext)[:2], ("2", "Furniture"))
        ext = [{"id": 1, "groups": [{"id": 11, "title": "music"}]},
               {"id": 2, "groups": [{"id": 22, "title": "Music"}]}]
        self.assertEqual(ct.find_group("music", ext, prefer=["2"])[0], "2")
        self.assertEqual(ct.find_group("music", ext)[0], "1")
        self.assertIsNone(ct.find_group("nothing like it", ext))


class Topic(unittest.TestCase):
    def test_project_folder_from_reports_folder(self):
        h = Path.home()
        self.assertEqual(ct.project_of(str(h / "Claude/Personal/Furniture/reports (claude)/s1.v1_x.html")), "Furniture")
        self.assertEqual(ct.project_of(str(h / "Claude/UChicago account backup/reports (claude)/plan.html")),
                         "UChicago account backup")
        self.assertEqual(ct.project_of(str(h / "Claude/reports/claude-code-ux/page.html")), "claude-code-ux")
        self.assertEqual(ct.project_of(str(h / "Claude/Relist (claude)/catalog.html")), "Relist")
        self.assertEqual(ct.project_of("file://" + str(h / "Claude/Personal/Audio/reports%20(claude)/x.html")), "Audio")

    def test_unhelpful_places_give_nothing(self):
        self.assertIsNone(ct.project_of("https://example.com/x"))
        self.assertIsNone(ct.project_of(str(Path.home() / "Claude/x.html")))
        self.assertIsNone(ct.project_of("/tmp/x.html"))

    def test_source_order(self):
        t = lambda **k: ct.topic_name(k.get("explicit"), k.get("remembered"), k.get("wanted"),
                                      k.get("fell_back", False), k.get("targets", []), cwd=k.get("cwd", "/x/Berkeley"))
        self.assertEqual(t(explicit="FE4", remembered="chrome-tab", wanted="Wispr Flow", fell_back=True)[0], "FE4")
        self.assertEqual(t(remembered="chrome-tab", wanted="Wispr Flow", fell_back=True)[0], "Wispr Flow")
        self.assertEqual(t(remembered="chrome-tab")[0], "chrome-tab")
        self.assertEqual(t(wanted="Wispr Flow", fell_back=True)[0], "Wispr Flow")
        self.assertEqual(t(targets=[str(Path.home() / "Claude/Personal/Audio/reports (claude)/x.html")])[0], "Audio")
        self.assertEqual(t()[0], "Berkeley")
        self.assertEqual(t(cwd=str(Path.home() / "Claude"))[0], "Claude pages")


class Placement(unittest.TestCase):
    def plan(self, wanted=None, group=None, binding=None, targets=(), ext=EXT, new_window=False,
             windows=WINDOWS, home=HOME):
        return ct.plan_placement(windows, ext, wanted, group, binding, list(targets), home, new_window,
                                 cwd="/x/somewhere")

    def test_topic_with_no_window_becomes_a_group_in_home(self):
        # The 17 Sep pattern: "Wispr Flow" made four windows in 80 minutes.
        p = self.plan(wanted="Wispr Flow")
        self.assertEqual((p["window"]["given_name"], p["group"], p["group_new"], p["fell_back"]),
                         ("miscellaneous", "Wispr Flow", True, True))
        self.assertIn("Mail archive", p["others"])

    def test_topic_matches_an_existing_group_loosely(self):
        p = self.plan(wanted="mail archive")
        self.assertEqual((p["window"]["given_name"], p["group"], p["group_new"]), ("miscellaneous", "Mail archive", False))
        p = self.plan(group="Furniture")
        self.assertEqual((p["group"], p["group_new"]), ("Furnitures", False))

    def test_group_in_another_window_wins(self):
        p = self.plan(group="FE4")
        self.assertEqual((p["window"]["given_name"], p["group"], p["followed"]), ("FE", "FE4", True))

    def test_explicit_window_keeps_the_page_there(self):
        p = self.plan(wanted="FE", group="mail archive")
        self.assertEqual((p["window"]["given_name"], p["group"], p["group_new"]), ("FE", "mail archive", True))

    def test_named_window_with_no_group_gets_a_group_named_after_it(self):
        p = self.plan(wanted="Happiness Study")
        self.assertEqual((p["window"]["given_name"], p["group"], p["group_new"]), ("Happiness Study", "Happiness Study", True))

    def test_new_group_goes_to_the_projects_window(self):
        h = Path.home()
        p = ct.plan_placement(WINDOWS, EXT, None, "rerun", None, [], HOME,
                              cwd=str(h / "Claude/Lab/Free Expression/.claude/worktrees/x/analysis"))
        self.assertEqual((p["window"]["given_name"], p["group"]), ("FE", "rerun"))
        # a parent folder never matches loosely
        wins = WINDOWS + [win(8, "Berkeley funding")]
        p = ct.plan_placement(wins, EXT, None, "talks2", None, [], HOME, cwd=str(h / "Claude/Berkeley/seminars"))
        self.assertEqual(p["window"]["given_name"], HOME)

    def test_session_memory_reuses_the_group(self):
        b = {"window_name": "miscellaneous", "group": "chrome-tab"}
        p = self.plan(binding=b, targets=[str(Path.home() / "Claude/Personal/Audio/reports (claude)/x.html")])
        self.assertEqual((p["window"]["given_name"], p["group"], p["group_new"]), ("miscellaneous", "chrome-tab", False))
        # ...but an explicit --window elsewhere makes the earlier group irrelevant
        p = self.plan(binding=b, wanted="FE")
        self.assertEqual((p["window"]["given_name"], p["group"]), ("FE", "FE"))

    def test_folder_names_the_group_when_nothing_else_does(self):
        p = self.plan(targets=[str(Path.home() / "Claude/Personal/Audio/reports (claude)/x.html")])
        self.assertEqual((p["window"]["given_name"], p["group"], p["topic_source"]),
                         ("miscellaneous", "Audio", "the file's folder"))

    def test_claude_in_chrome_groups_are_never_used(self):
        p = self.plan(group="Claude")
        self.assertEqual((p["window"]["given_name"], p["group_new"]), ("miscellaneous", True))

    def test_topic_never_matches_an_unnamed_windows_tab_title(self):
        p = self.plan(wanted="Furniture deals")
        self.assertEqual(p["window"]["given_name"], "miscellaneous")

    def test_missing_home_is_created_by_name(self):
        wins = [w for w in WINDOWS if w["given_name"] != HOME]
        ext = [e for e in EXT if str(e["id"]) != "940000005"]
        p = self.plan(wanted="Wispr Flow", windows=wins, ext=ext)
        self.assertEqual((p["window"], p["create_name"], p["group"]), (None, HOME, "Wispr Flow"))

    def test_new_window_only_when_asked(self):
        p = self.plan(wanted="FE", new_window=True)
        self.assertEqual((p["window"], p["create_name"], p["group"]), (None, "FE", "FE"))

    def test_without_the_helper_it_is_windows_only(self):
        p = self.plan(wanted="Wispr Flow", ext=None)
        self.assertEqual((p["window"]["given_name"], p["group"], p["fell_back"]), ("miscellaneous", None, True))
        p = self.plan(wanted="FE", ext=None)
        self.assertEqual((p["window"]["given_name"], p["group"]), ("FE", None))
        p = self.plan(ext=None, windows=[], home=HOME)
        self.assertEqual((p["window"], p["create_name"]), (None, HOME))


# ---------------------------------------------------------------- the user's grouping (0.7.0)
#
# 1 Jan 2027: the user kept two comparison readers in groups of their own. Sessions that
# refreshed them with `--group "Code"` pulled the tabs out, and Chrome deletes a group whose
# last tab leaves. The pages of a reader link to each other, so the tab had also moved on to
# another page of the same set. Folder and file names below have the shape of the real ones.

LAB = Path.home() / "Claude/Lab/Paper"
TREE_A = LAB / ".claude/worktrees/streamline-2026-12-30"
TREE_B = LAB / ".claude/worktrees/all-studies-2026-12-31"
SET_1 = "reports (claude)/s1.v5_2026-12-31_side-by-side"
SET_23 = "reports (claude)/s1.v5_2026-12-31_side-by-side-studies-2-3"


def u(path, frag=""):
    return ct.to_url(str(path)) + frag


def chrome(*wins_):
    """ext-style windows from (id, {group title or None: [(tab id, url), ...]})."""
    out, gid = [], 100
    for wid, groups in wins_:
        w = {"id": wid, "incognito": False, "groups": [], "pages": []}
        for title, pages in groups.items():
            g = -1
            if title is not None:
                gid += 1
                g = gid
                w["groups"].append({"id": g, "title": title, "color": "blue", "tabs": len(pages)})
            for tid, url in pages:
                w["pages"].append({"id": tid, "url": url, "title": f"tab {tid}", "groupId": g, "active": False})
        out.append(w)
    return out


class Family(unittest.TestCase):
    """What counts as an earlier version of a page, or a page of the same set."""

    def same(self, a, b):
        return ct.page_family(u(a))[0] == ct.page_family(u(b))[0]

    def test_versions_of_one_file(self):
        r = LAB / "reports (claude)"
        self.assertTrue(self.same(r / "s1.v2_2026-09-22_pickup-guide.html", r / "s1.v3_2026-10-01_pickup-guide.html"))
        self.assertTrue(self.same(r / "s1.v2_2026-09-22_pickup-guide.html", r / "s2.v1_2026-10-01_pickup-guide.pdf"))
        self.assertTrue(self.same(LAB / "manuscript/draft_v5.pdf", LAB / "manuscript/draft_v6_PROPOSED.pdf"))
        self.assertTrue(self.same(r / "reply_chat-substitute.html", r / "reply_chat-substitute_ARCHIVE.html"))

    def test_a_worktree_is_the_same_project(self):
        self.assertTrue(self.same(TREE_A / "reports (claude)/s1.v5_2026-12-30_code-map.html",
                                  LAB / "reports (claude)/s1.v6_2027-01-02_code-map.html"))

    def test_different_files_stay_apart(self):
        r = LAB / "reports (claude)"
        self.assertFalse(self.same(r / "s1.v5_2026-12-30_code-map.html", r / "s1.v5_2026-12-30_code-map-notes.html"))
        self.assertFalse(self.same(r / "s1.v5_2026-12-30_code-map.html", r / "s1.v5_2026-12-30_figure.html"))
        # the same name in another project is another page
        self.assertFalse(self.same(LAB / "reports (claude)/literature-reading-guide.html",
                                   LAB.parent / "Other/reports (claude)/literature-reading-guide.html"))
        # names that are nothing but a version and a date don't all match each other
        self.assertFalse(self.same(r / "2026-12-30.html", r / "s1.v2_2026-12-31.html"))

    def test_names_that_are_not_english(self):
        r = LAB / "reports (claude)"
        self.assertFalse(self.same(r / "搬家清单.html", r / "读书笔记.html"))
        self.assertTrue(self.same(r / "s1.v1_2026-12-30_搬家清单.html", r / "s1.v2_2026-12-31_搬家清单.html"))

    def test_pages_of_one_set(self):
        self.assertTrue(self.same(TREE_A / SET_1 / "11_prepare-the-data.html", TREE_A / SET_1 / "12_table-1.html"))
        self.assertTrue(self.same(TREE_A / SET_1 / "11_prepare-the-data.html", TREE_B / SET_1 / "13_figure.html"))
        self.assertTrue(self.same(TREE_A / SET_1 / "12_table-1.html",
                                  LAB / "reports (claude)/s1.v6_2027-01-03_side-by-side/12_table-1.html"))

    def test_two_sets_with_the_same_page_names_stay_apart(self):
        self.assertFalse(self.same(TREE_A / SET_1 / "00_start-here.html", TREE_B / SET_23 / "00_start-here.html"))

    def test_the_reports_folder_itself_is_not_a_set(self):
        self.assertFalse(self.same(LAB / "reports (claude)/a.html", LAB / "reports (claude)/b.html"))
        self.assertFalse(self.same(LAB / "reports (Codex)/a.html", LAB / "reports (Codex)/b.html"))

    def test_web_pages_match_only_themselves(self):
        f = ct.page_family
        self.assertEqual(f("https://x.org/a.pdf#page=3")[0], f("https://x.org/a.pdf")[0])
        self.assertNotEqual(f("https://x.org/a?tab=1")[0], f("https://x.org/a?tab=2")[0])

    def test_newer_sorts_last(self):
        n = lambda name: ct.page_family(u(LAB / "reports (claude)" / name))[1]
        self.assertLess(n("s1.v2_2026-09-22_x.html"), n("s1.v3_2026-09-22_x.html"))
        self.assertLess(n("s1.v10_2026-09-22_x.html"), n("s2.v1_2026-09-22_x.html"))
        self.assertLess(n("s1.v9_2026-09-22_x.html"), n("s1.v10_2026-09-22_x.html"))
        self.assertLess(n("s1.v9_2026-09-22_x.html"), n("s1.v1_2026-10-22_x.html"))


class UsersGrouping(unittest.TestCase):
    """Rules 1 and 2: a grouped page stays; a related new page joins it."""

    READER = TREE_A / SET_1
    EXT = chrome(
        (1, {"Code": [(11, u(TREE_A / "reports (claude)/s1.v5_2026-12-30_code-map.html"))],
             "P1 Code": [(12, u(TREE_A / SET_1 / "12_table-1.html"))],
             "P2 Code": [(13, u(TREE_B / "reports (claude)/all-studies_chat-substitute.html")),
                         (14, u(TREE_B / SET_23 / "00_start-here.html"))],
             None: [(15, u(LAB / "reports (claude)/loose.html"))]}),
        (2, {"Claude": [(21, u(LAB / "reports (claude)/browsing.html"))],
             "Papers": [(22, "https://x.org/a.pdf#page=3")]}))

    def place(self, url, ext=None, **k):
        return ct.standing_place(url, ext or self.EXT, **k)

    def test_an_open_page_stays_in_its_group(self):
        p = self.place(u(TREE_B / SET_23 / "00_start-here.html"))
        self.assertEqual((p["kind"], p["group"], p["window_id"], p["tab_id"]), ("open", "P2 Code", "1", 14))

    def test_the_reader_was_clicked_through_to_another_page(self):
        # what happened: the tab showed 12_table-1, a session re-opened 11_prepare-the-data
        p = self.place(u(self.READER / "11_prepare-the-data.html"))
        self.assertEqual((p["kind"], p["group"], p["tab_id"]), ("related", "P1 Code", None))
        self.assertEqual(p["beside"], "12_table-1.html")
        self.assertEqual(p["why"], "a page of the same set")

    def test_a_new_version_joins_the_earlier_one(self):
        p = self.place(u(LAB / "reports (claude)/s1.v6_2027-01-02_code-map.html"))
        self.assertEqual((p["kind"], p["group"], p["why"]), ("related", "Code", "another version of this page"))

    def test_a_page_opened_by_hand_is_the_same_page(self):
        page = u(LAB / "reports (claude)/by-hand.html")
        by_hand = page.replace("%28", "(").replace("%29", ")")
        self.assertNotEqual(page, by_hand)
        p = self.place(page, chrome((1, {"Mine": [(7, by_hand + "#part-2")]})))
        self.assertEqual((p["kind"], p["tab_id"]), ("open", 7))
        self.assertTrue(ct.same_page("https://x.org/a#b", "https://x.org/a"))
        self.assertFalse(ct.same_page("https://x.org/a", "https://x.org/a#b"))
        self.assertFalse(ct.same_page("https://x.org/a%28", "https://x.org/a("))      # a server may care

    def test_an_unrelated_page_has_no_standing_place(self):
        self.assertIsNone(self.place(u(TREE_A / "reports (claude)/s1.v5_2026-12-31_figure-axis.html")))

    def test_an_ungrouped_page_has_no_standing_place(self):
        self.assertIsNone(self.place(u(LAB / "reports (claude)/loose.html")))

    def test_claude_in_chrome_groups_hold_nothing(self):
        self.assertIsNone(self.place(u(LAB / "reports (claude)/browsing.html")))

    def test_incognito_windows_are_left_out(self):
        ext = [dict(w, incognito=True) for w in self.EXT]
        self.assertIsNone(self.place(u(self.READER / "12_table-1.html"), ext))

    def test_a_second_copy_goes_beside_the_first(self):
        p = self.place(u(self.READER / "12_table-1.html"), reuse=False)      # --no-reuse
        self.assertEqual((p["kind"], p["group"], p["why"]), ("related", "P1 Code", "the same page"))

    def test_another_spot_on_an_open_page_goes_beside_it(self):
        p = self.place("https://x.org/a.pdf#page=9")
        self.assertEqual((p["kind"], p["group"], p["window_id"]), ("related", "Papers", "2"))

    def test_related_pages_in_two_groups_follow_the_newest(self):
        r = LAB / "reports (claude)"
        ext = chrome((1, {"New": [(1, u(r / "s1.v3_2026-10-01_guide.html"))],
                          "Old": [(9, u(r / "s1.v2_2026-09-22_guide.html"))]}))
        self.assertEqual(self.place(u(r / "s1.v4_2026-11-01_guide.html"), ext)["group"], "New")

    def test_the_same_page_in_two_groups_prefers_the_named_window(self):
        page = u(LAB / "reports (claude)/x.html")
        ext = chrome((1, {"A": [(1, page)]}), (2, {"B": [(2, page)]}))
        self.assertEqual(self.place(page, ext)["group"], "A")
        self.assertEqual(self.place(page, ext, prefer=["2"])["group"], "B")

    def test_a_group_without_a_name_counts(self):
        ext = chrome((1, {"": [(1, u(self.READER / "12_table-1.html"))]}))
        p = self.place(u(self.READER / "12_table-1.html"), ext)
        self.assertEqual((p["kind"], p["group"], p["group_id"]), ("open", "", 101))

    def test_a_helper_that_does_not_list_pages(self):
        ext = [{k: v for k, v in w.items() if k != "pages"} for w in self.EXT]
        self.assertIsNone(self.place(u(self.READER / "12_table-1.html"), ext))


class ResolveWindow(unittest.TestCase):
    def test_title_fallback_still_serves_the_name_command(self):
        self.assertEqual(ct.resolve_window("Furniture deals", WINDOWS)["index"], 7)

    def test_title_fallback_off_for_open(self):
        self.assertIsNone(ct.resolve_window("Furniture deals", WINDOWS, titles=False))

    def test_index_and_id_still_work(self):
        self.assertEqual(ct.resolve_window("#3", WINDOWS, titles=False)["given_name"], "FE")
        self.assertEqual(ct.resolve_window("940000004", WINDOWS, titles=False)["given_name"], "Happiness Study")


class HomeName(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = dict(os.environ, XDG_CONFIG_HOME=self.tmp.name)
        self.env.pop("CHROME_TAB_HOME_WINDOW", None)
        self._saved = {k: os.environ.get(k) for k in ("XDG_CONFIG_HOME", "CHROME_TAB_HOME_WINDOW")}
        os.environ["XDG_CONFIG_HOME"] = self.tmp.name
        os.environ.pop("CHROME_TAB_HOME_WINDOW", None)

    def tearDown(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def run_cli(self, *args, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              env=env or self.env)

    def test_default(self):
        self.assertEqual(ct.home_window_name(), "Claude sessions")

    def test_config_file_then_env(self):
        cfg = Path(self.tmp.name) / "chrome-tab" / "config.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps({"home_window": "miscellaneous"}))
        self.assertEqual(ct.home_window_name(), "miscellaneous")
        os.environ["CHROME_TAB_HOME_WINDOW"] = "FE"
        self.assertEqual(ct.home_window_name(), "FE")

    def test_unreadable_config_falls_back_to_default(self):
        cfg = Path(self.tmp.name) / "chrome-tab" / "config.json"
        cfg.parent.mkdir(parents=True)
        cfg.write_text("{not json")
        self.assertEqual(ct.home_window_name(), "Claude sessions")

    def test_home_command_shows_and_sets(self):
        out = self.run_cli("home")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Claude sessions", out.stdout)
        self.assertIn("default", out.stdout)
        out = self.run_cli("home", "miscellaneous")
        self.assertEqual(out.returncode, 0, out.stderr)
        cfg = json.loads((Path(self.tmp.name) / "chrome-tab" / "config.json").read_text())
        self.assertEqual(cfg, {"home_window": "miscellaneous"})
        self.assertIn("miscellaneous", self.run_cli("home").stdout)

    def test_new_window_needs_a_name(self):
        out = self.run_cli("open", "x.html", "--new-window")
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("--new-window needs --window", out.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
