#!/usr/bin/env python3
"""Announce published docs pages in Slack.

Runs after a push to the default branch has deployed. A page is published when
`docs.json` navigation lists it. The message lists the pages the push added to
the navigation, changed, or removed from it, links each to the live site, and
asks readers to reply in the thread with feedback.
"""

import argparse
import json
import os
import re
import subprocess
import urllib.request

SITE_URL = "https://docs.flowengineering.com"
MAX_PAGES = 15
SECTION_LIMIT = 2900
CONVENTIONAL_PREFIX = re.compile(r"^\w+(\([^)]*\))?!?:\s*")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def nav_pages(docs_json):
    """Map each page route in the navigation to the label of the group that lists it."""
    pages = {}

    def walk(node, label):
        if isinstance(node, dict):
            label = node.get("group") or node.get("tab") or label
            for value in node.values():
                walk(value, label)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, str):
                    pages.setdefault(item, label)
                else:
                    walk(item, label)

    walk(json.loads(docs_json).get("navigation", {}), "")
    return pages


def page_changes(before_nav, after_nav, changed_files):
    """Return (status, route) pairs: new and removed by navigation, updated by edited source."""
    changes = [("new", route) for route in after_nav if route not in before_nav]
    changes += [("updated", route) for route in after_nav if route in before_nav and f"{route}.mdx" in changed_files]
    changes += [("removed", route) for route in before_nav if route not in after_nav]
    return changes


def frontmatter(text):
    """Read top-level scalar keys from MDX frontmatter."""
    match = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    values = {}
    for line in (match.group(1) if match else "").splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            values[key.strip()] = value.strip().strip("\"'")
    return values


def page_label(group, meta, route):
    title = meta.get("sidebarTitle") or meta.get("title") or route.rsplit("/", 1)[-1].replace("-", " ").capitalize()
    return title if not group or group.lower() == title.lower() else f"{group} › {title}"


def headline(title):
    """Turn a conventional-commit PR title into a readable sentence."""
    text = CONVENTIONAL_PREFIX.sub("", title.strip()).rstrip(".")
    text = re.sub(r"\s*\(#\d+\)$", "", text)
    return text[:1].upper() + text[1:] if text else "Docs updated"


def escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_message(changes, groups, read_page, change_title, change_url):
    """Build a Slack incoming-webhook payload, or None when no published page changed.

    `groups` maps routes to nav group labels; `read_page(status, route)` returns the page source.
    """
    if not changes:
        return None
    lines = {"new": [], "updated": [], "removed": []}
    for status, route in changes:
        meta = frontmatter(read_page(status, route))
        label = escape(page_label(groups.get(route, ""), meta, route))
        if status == "removed":
            lines[status].append(f"• {label}")
            continue
        description = meta.get("description", "") if status == "new" else ""
        lines[status].append(f"• <{SITE_URL}/{route}|{label}>" + (f" — {escape(description)}" if description else ""))

    summary = headline(change_title)
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": f"*Docs published:* {escape(summary)}"}}]
    for status, heading in (("new", "New"), ("updated", "Updated"), ("removed", "Removed")):
        entries = lines[status]
        if not entries:
            continue
        # Slack caps a section at 3,000 characters; keep whole entries so no link is cut.
        text = f"*{heading}*"
        for count, entry in enumerate(entries):
            if count == MAX_PAGES or len(text) + len(entry) > SECTION_LIMIT:
                text += f"\n• and {len(entries) - count} more"
                break
            text += f"\n{entry}"
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": text}})
    footer = f"<{change_url}|View the change>  ·  Reply in this thread with feedback on these pages."
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": footer}]})
    return {"text": f"Docs published: {summary}", "unfurl_links": False, "unfurl_media": False, "blocks": blocks}


def resolve_base(before, after):
    """Use the push's `before` commit when git has it; otherwise the merged commit's parent."""
    try:
        git("cat-file", "-e", f"{before}^{{commit}}")
        return before
    except subprocess.CalledProcessError:
        return f"{after}^"


def post(webhook_url, payload):
    request = urllib.request.Request(webhook_url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read().decode()
    if body.strip() != "ok":
        raise RuntimeError(f"Slack rejected the message: {body}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--after", required=True, help="merged commit")
    parser.add_argument("--before", default="", help="commit before the push; defaults to the merged commit's parent")
    parser.add_argument("--title", required=True, help="PR title, or the commit subject when there is no PR")
    parser.add_argument("--url", required=True, help="PR or commit URL")
    args = parser.parse_args()

    base = resolve_base(args.before, args.after) if args.before else f"{args.after}^"
    before_nav = nav_pages(git("show", f"{base}:docs.json"))
    after_nav = nav_pages(git("show", f"{args.after}:docs.json"))
    changed_files = set(git("diff", "--name-only", base, args.after).splitlines())
    changes = page_changes(before_nav, after_nav, changed_files)

    def read_page(status, route):
        try:
            return git("show", f"{base if status == 'removed' else args.after}:{route}.mdx")
        except subprocess.CalledProcessError:
            return ""  # e.g. a generated OpenAPI page with no source file

    payload = build_message(changes, {**before_nav, **after_nav}, read_page, args.title, args.url)
    if payload is None:
        print("No published pages changed; nothing to announce.")
        return
    webhook_url = os.environ.get("SLACK_DOCS_WEBHOOK_URL", "")
    if not webhook_url:
        print("SLACK_DOCS_WEBHOOK_URL is not set; printing the message instead of posting it.")
        print(json.dumps(payload, indent=2))
        return
    post(webhook_url, payload)
    print(f"Announced {len(changes)} page(s) in Slack.")


if __name__ == "__main__":
    main()
