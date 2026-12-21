# Copyright 2026 nullata/webui-manager
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The running version's section of RELEASE-NOTES.md, as HTML.

VERSION and RELEASE-NOTES.md ship in the Docker image (see .dockerignore),
so the in-app "what's new" modal works offline. The renderer covers only
what the notes actually use: ### subheadings, "- " bullets (including the
indented sub-bullets and wrapped continuation lines the file contains),
paragraphs, **bold** and `code`. Stdlib only, so the release workflow can
load this file without installing the app's dependencies.
"""

import html
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

NOTES_PATH = BASE_DIR / "RELEASE-NOTES.md"


def _read_version() -> str:
    # Read at import: the version never changes while the process runs, and
    # every caller (context processor, route, workflow) needs it. A missing
    # VERSION yields "" and the feature stays inert instead of exploding.
    try:
        return (BASE_DIR / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


APP_VERSION = _read_version()


def raw_section(version: str, text: str) -> str | None:
    """The markdown under "## [version]" up to the next "## ", or None.

    The rest of the heading line (the " - 2026-12-20" date) is skipped, and
    matching is exact so "1.3" never matches "1.3.1".
    """
    if not version:
        return None
    match = re.search(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else None


def _inline(text: str) -> str:
    # HTML-escape first, so anything not converted below renders as literal
    # text and the |safe template filter stays honest. Odd parts are code
    # spans; bold is not applied inside them.
    parts = html.escape(text).split("`")
    for i, part in enumerate(parts):
        parts[i] = (f"<code>{part}</code>" if i % 2
                    else re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part))
    return "".join(parts)


def render(markdown: str) -> str:
    """The section's markdown as HTML, covering the subset the notes use."""
    # Pass 1: classify lines. Wrapped continuation lines (the notes wrap
    # long bullets at ~79 columns) are glued onto the bullet they belong to,
    # so a bullet never splits into paragraphs. Indented "- " lines are
    # sub-bullets (used by the 1.3.0 "Mobile pass").
    items: list[list] = []  # [kind, text, indent]; indent 0 = top level
    for raw in markdown.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("### "):
            items.append(["h4", stripped[4:], 0])
        elif stripped.startswith("- "):
            items.append(["li", stripped[2:], 1 if raw[:1].isspace() else 0])
        elif items and items[-1][0] == "li":
            items[-1][1] += " " + stripped
        else:
            items.append(["p", stripped, 0])

    # Pass 2: emit nested <ul>/<li>. The open <li> stays open while a nested
    # list is inside it, which is the only nesting depth the notes use.
    out: list[str] = []
    depth = 0  # number of open <ul> levels
    li_open = False

    def close_lists() -> None:
        # Unwind every level: each <ul> closes, then the parent <li> it sits
        # in (still open at any depth above zero) closes before its own <ul>.
        nonlocal depth, li_open
        while depth > 0:
            if li_open:
                out.append("</li>")
            out.append("</ul>")
            depth -= 1
            li_open = depth > 0

    for kind, text, indent in items:
        if kind != "li":
            close_lists()
            tag = "h4" if kind == "h4" else "p"
            out.append(f"<{tag}>{_inline(text)}</{tag}>")
            continue

        level = indent + 1
        while depth > level:
            # A sub-list ends; close its open <li> and the <ul>, which sits
            # inside the parent <li> that stays open.
            out.append("</li></ul>")
            depth -= 1
            li_open = depth > 0
        if depth < level:
            out.append("<ul>")
            depth += 1
        elif li_open:
            out.append("</li>")
        out.append(f"<li>{_inline(text)}")
        li_open = True

    close_lists()
    return "".join(out)


def section(version: str, text: str | None = None) -> str | None:
    """The version's notes rendered to HTML, or None if there is no section.

    `text` lets callers (and tests) supply the file content; by default the
    repo-root RELEASE-NOTES.md is read fresh, so editing it needs no restart.
    """
    if text is None:
        try:
            text = NOTES_PATH.read_text(encoding="utf-8")
        except OSError:
            return None
    body = raw_section(version, text)
    if body is None:
        return None
    return render(body) or None
