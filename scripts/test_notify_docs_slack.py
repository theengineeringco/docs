import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("notify_docs_slack", Path(__file__).with_name("notify-docs-slack.py"))
notify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notify)

PAGES = {
    "integrations/jira": '---\ntitle: "Jira"\ndescription: "Connect Jira & sync issues."\n---\n\nBody',
    "release-notes/2026-12-18": '---\ntitle: "December 18, 2026"\nsidebarTitle: "December 18, 2026"\n---\n',
    "dashboards/dashboards": "---\ntitle: Dashboards\n---\n",
    "collaboration/old": "---\ntitle: Old page\n---\n",
}


def docs_json(*groups):
    return json.dumps({"navigation": {"tabs": [{"tab": "Docs", "groups": [{"group": name, "pages": pages} for name, pages in groups]}]}})


class NotifyDocsSlackTests(unittest.TestCase):
    def test_nav_pages_maps_routes_to_nearest_group(self):
        nav = json.dumps({"navigation": {"tabs": [
            {"tab": "Docs", "groups": [{"group": "Integrations", "pages": ["integrations/jira", {"group": "Nested", "pages": ["integrations/sub"]}]}]},
            {"tab": "API", "pages": ["api"], "openapi": "openapi/customer-api.json"},
        ]}})
        self.assertEqual(notify.nav_pages(nav), {"integrations/jira": "Integrations", "integrations/sub": "Nested", "api": "API"})

    def test_changes_come_from_navigation_and_edited_sources(self):
        before = notify.nav_pages(docs_json(("Integrations", ["integrations/github"]), ("Collaboration", ["collaboration/old"])))
        after = notify.nav_pages(docs_json(("Integrations", ["integrations/github", "integrations/jira"]), ("Branching", ["branching/merging"])))
        changed = {"integrations/github.mdx", "snippets/note.mdx", "drafts/wip.mdx", "docs.json"}
        self.assertEqual(notify.page_changes(before, after, changed), [
            ("new", "integrations/jira"),
            ("new", "branching/merging"),
            ("updated", "integrations/github"),
            ("removed", "collaboration/old"),
        ])

    def test_headline_strips_conventional_prefix(self):
        self.assertEqual(notify.headline("docs(integrations): connect Jira by URL (#82)"), "Connect Jira by URL")
        self.assertEqual(notify.headline("docs: add December 18, 2026 weekly release notes"), "Add December 18, 2026 weekly release notes")
        self.assertEqual(notify.headline("Plain title"), "Plain title")

    def test_message_lists_pages_with_links_groups_and_feedback_prompt(self):
        changes = [("new", "integrations/jira"), ("updated", "release-notes/2026-12-18"), ("updated", "dashboards/dashboards"), ("removed", "collaboration/old")]
        groups = {"integrations/jira": "Integrations", "release-notes/2026-12-18": "Release Notes", "dashboards/dashboards": "Dashboards", "collaboration/old": "Collaboration"}
        payload = notify.build_message(changes, groups, lambda status, route: PAGES[route], "docs(integrations): add Jira", "https://github.com/o/r/pull/1")
        text = "\n".join(block["text"]["text"] if "text" in block else block["elements"][0]["text"] for block in payload["blocks"])
        self.assertIn("*Docs published:* Add Jira", text)
        self.assertIn("*New*\n• <https://docs.flowengineering.com/integrations/jira|Integrations › Jira> — Connect Jira &amp; sync issues.", text)
        self.assertIn("<https://docs.flowengineering.com/release-notes/2026-12-18|Release Notes › December 18, 2026>", text)
        self.assertIn("<https://docs.flowengineering.com/dashboards/dashboards|Dashboards>", text)
        self.assertIn("*Removed*\n• Collaboration › Old page", text)
        self.assertIn("Reply in this thread with feedback", text)
        self.assertFalse(payload["unfurl_links"])

    def test_caps_long_lists(self):
        changes = [("updated", "dashboards/dashboards")] * (notify.MAX_PAGES + 3)
        payload = notify.build_message(changes, {}, lambda status, route: PAGES[route], "docs: bulk edit", "https://x")
        self.assertIn("• and 3 more", payload["blocks"][1]["text"]["text"])

    def test_long_sections_keep_whole_entries(self):
        long_page = '---\ntitle: Long\ndescription: "' + "x" * 400 + '"\n---\n'
        changes = [("new", f"guides/page-{i}") for i in range(10)]
        payload = notify.build_message(changes, {}, lambda status, route: long_page, "docs: bulk add", "https://x")
        text = payload["blocks"][1]["text"]["text"]
        self.assertLessEqual(len(text), 3000)
        self.assertEqual(text.count("<https://"), text.count("|Long>"))
        self.assertTrue(text.endswith("more"))

    def test_no_message_without_changes(self):
        self.assertIsNone(notify.build_message([], {}, lambda status, route: "", "chore: ci", "https://x"))


if __name__ == "__main__":
    unittest.main()
