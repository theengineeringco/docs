#!/usr/bin/env python3
"""Announce published docs pages in Slack.

Runs after a push to the default branch has deployed. Lists the pages the push
added, changed, or removed, links each to the live site, and asks readers to
reply in the message's thread with feedback.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import PurePosixPath

SITE_URL = "https://docs.flowengineering.com"
MAX_PAGES = 15
ZERO_SHA = "0" * 40
IGNORED_PREFIXES = ("snippets/", "drafts/", "scripts/", ".github/", ".claude/")
CONVENTIONAL_PREFIX = re.compile(r"^\w+(\([^)]*\))?!?:\s*")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def is_page(path):
    return path.endswith(".mdx") and not path.endswith(".draft.mdx") and not path.startswith(IGNORED_PREFIXES)


def changed_pages(before, after):
    """Return (status, path) for each page the push touched; status is new, updated, or removed."""
    base = before if before and before != ZERO_SHA else f"{after}^"
    try:
        output = git("diff", "--name-status", "-M", base, after)
    except subprocess.CalledProcessError:
        # A force push can leave `before` outside the history; fall back to the last commit.
        output = git("diff", "--name-status", "-M", f"{after}^", after)
    return parse_name_status(output)


def parse_name_status(output):
    pages = []
    for line in output.splitlines():
        fields = line.split("\t")
        code = fields[0][:1]
        if code == "A" and is_page(fields[1]):
            pages.append(("new", fields[1]))
        elif code == "M" and is_page(fields[1]):
            pages.append(("updated", fields[1]))
        elif code == "D" and is_page(fields[1]):
            pages.append(("removed", fields[1]))
        elif code in ("R", "C") and is_page(fields[2]):
            pages.append(("new" if code == "C" else "updated", fields[2]))
    return pages


def frontmatter(text):
    """Read top-level scalar keys from MDX frontmatter."""
    match = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    values = {}
    for line in (match.group(1) if match else "").splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            values[key.strip()] = value.strip().strip("\"'")
    return values


def page_title(path, meta):
    title = meta.get("sidebarTitle") or meta.get("title") or PurePosixPath(path).stem.replace("-", " ").capitalize()
    return f"Release notes: {title}" if path.startswith("release-notes/") else title


def page_url(path, site_url=SITE_URL):
    route = path[: -len(".mdx")]
    if route == "index":
        route = ""
    elif route.endswith("/index"):
        route = route[: -len("/index")]
    return f"{site_url.rstrip('/')}/{route}"


def headline(title):
    """Turn a conventional-commit PR title into a readable sentence."""
    text = CONVENTIONAL_PREFIX.sub("", title.strip()).rstrip(".")
    text = re.sub(r"\s*\(#\d+\)$", "", text)
    return text[:1].upper() + text[1:] if text else "Docs updated"


def escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_message(pages, read_page, change_title, change_url, site_url=SITE_URL):
    """Build a Slack incoming-webhook payload, or None when nothing readers see changed."""
    if not pages:
        return None
    lines = {"new": [], "updated": [], "removed": []}
    for status, path in pages:
        if status == "removed":
            lines["removed"].append(f"• {escape(page_url(path, site_url))}")
            continue
        meta = frontmatter(read_page(path))
        link = f"<{page_url(path, site_url)}|{escape(page_title(path, meta))}>"
        description = meta.get("description", "") if status == "new" else ""
        lines[status].append(f"• {link}" + (f" — {escape(description)}" if description else ""))

    sections = []
    for status, label in (("new", "New"), ("updated", "Updated"), ("removed", "Removed")):
        entries = lines[status]
        if not entries:
            continue
        shown = entries[:MAX_PAGES]
        if len(entries) > MAX_PAGES:
            shown.append(f"• and {len(entries) - MAX_PAGES} more")
        sections.append(f"*{label}*\n" + "\n".join(shown))

    summary = escape(headline(change_title))
    footer = f"<{change_url}|View the change>  ·  Reply in this thread with feedback on these pages."
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": f"*Docs published:* {summary}"}}]
    blocks += [{"type": "section", "text": {"type": "mrkdwn", "text": section[:2900]}} for section in sections]
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": footer}]})
    return {"text": f"Docs published: {headline(change_title)}", "unfurl_links": False, "unfurl_media": False, "blocks": blocks}


def post(webhook_url, payload):
    request = urllib.request.Request(webhook_url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read().decode()
    if body.strip() != "ok":
        raise RuntimeError(f"Slack rejected the message: {body}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--title", required=True, help="PR title, or the commit subject when there is no PR")
    parser.add_argument("--url", required=True, help="PR or commit URL")
    parser.add_argument("--site-url", default=SITE_URL)
    parser.add_argument("--dry-run", action="store_true", default=os.environ.get("DRY_RUN") == "true", help="print the payload instead of posting it (or set DRY_RUN=true)")
    args = parser.parse_args()

    pages = changed_pages(args.before, args.after)
    payload = build_message(pages, lambda path: git("show", f"{args.after}:{path}"), args.title, args.url, args.site_url)
    if payload is None:
        print("No published pages changed; nothing to announce.")
        return
    webhook_url = os.environ.get("SLACK_DOCS_WEBHOOK_URL", "")
    if args.dry_run or not webhook_url:
        if not webhook_url and not args.dry_run:
            print("::warning::SLACK_DOCS_WEBHOOK_URL is not set; printing the message instead of posting it.")
        print(json.dumps(payload, indent=2))
        return
    post(webhook_url, payload)
    print(f"Announced {len(pages)} page(s) in Slack.")


if __name__ == "__main__":
    sys.exit(main())
