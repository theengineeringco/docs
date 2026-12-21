import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("notify_docs_slack", Path(__file__).with_name("notify-docs-slack.py"))
notify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notify)

PAGES = {
    "integrations/jira.mdx": '---\ntitle: "Jira"\ndescription: "Connect Jira & sync issues."\n---\n\nBody',
    "release-notes/2026-12-18.mdx": '---\ntitle: "December 18, 2026"\nsidebarTitle: "December 18, 2026"\n---\n',
    "get-started/what-is-flow.mdx": "---\ntitle: What is Flow?\n---\n",
}


class NotifyDocsSlackTests(unittest.TestCase):
    def test_parses_pages_and_ignores_non_pages(self):
        output = "\n".join([
            "A\tintegrations/jira.mdx",
            "M\tget-started/what-is-flow.mdx",
            "D\tcollaboration/old.mdx",
            "R087\tbranching/a.mdx\tbranching/b.mdx",
            "M\tdocs.json",
            "A\tsnippets/note.mdx",
            "A\tguides/wip.draft.mdx",
            "M\topenapi/customer-api.json",
        ])
        self.assertEqual(notify.parse_name_status(output), [
            ("new", "integrations/jira.mdx"),
            ("updated", "get-started/what-is-flow.mdx"),
            ("removed", "collaboration/old.mdx"),
            ("updated", "branching/b.mdx"),
        ])

    def test_urls_drop_extension_and_index(self):
        self.assertEqual(notify.page_url("integrations/jira.mdx"), "https://docs.flowengineering.com/integrations/jira")
        self.assertEqual(notify.page_url("api/index.mdx"), "https://docs.flowengineering.com/api")
        self.assertEqual(notify.page_url("index.mdx"), "https://docs.flowengineering.com/")

    def test_headline_strips_conventional_prefix(self):
        self.assertEqual(notify.headline("docs(integrations): connect Jira by URL (#82)"), "Connect Jira by URL")
        self.assertEqual(notify.headline("docs: add December 18, 2026 weekly release notes"), "Add December 18, 2026 weekly release notes")
        self.assertEqual(notify.headline("Plain title"), "Plain title")

    def test_message_lists_pages_with_links_and_feedback_prompt(self):
        pages = [("new", "integrations/jira.mdx"), ("updated", "release-notes/2026-12-18.mdx"), ("updated", "get-started/what-is-flow.mdx"), ("removed", "collaboration/old.mdx")]
        payload = notify.build_message(pages, PAGES.__getitem__, "docs(integrations): add Jira", "https://github.com/o/r/pull/1")
        text = "\n".join(block["text"]["text"] if "text" in block else block["elements"][0]["text"] for block in payload["blocks"])
        self.assertIn("*Docs published:* Add Jira", text)
        self.assertIn("*New*\n• <https://docs.flowengineering.com/integrations/jira|Jira> — Connect Jira &amp; sync issues.", text)
        self.assertIn("<https://docs.flowengineering.com/release-notes/2026-12-18|Release notes: December 18, 2026>", text)
        self.assertIn("<https://docs.flowengineering.com/get-started/what-is-flow|What is Flow?>", text)
        self.assertIn("*Removed*\n• https://docs.flowengineering.com/collaboration/old", text)
        self.assertIn("Reply in this thread with feedback", text)
        self.assertFalse(payload["unfurl_links"])

    def test_caps_long_lists(self):
        pages = [("updated", "get-started/what-is-flow.mdx")] * (notify.MAX_PAGES + 3)
        payload = notify.build_message(pages, PAGES.__getitem__, "docs: bulk edit", "https://x")
        self.assertIn("• and 3 more", payload["blocks"][1]["text"]["text"])

    def test_no_message_without_pages(self):
        self.assertIsNone(notify.build_message([], PAGES.__getitem__, "chore: ci", "https://x"))


if __name__ == "__main__":
    unittest.main()
