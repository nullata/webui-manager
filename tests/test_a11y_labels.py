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

"""Form fields are announced by screen readers, icon-only buttons are named.

Every form page is rendered through the test client and parsed with the stdlib
html.parser: each non-hidden input/select/textarea must resolve to a label
(an ancestor <label>, a <label for> matching its id, or one of the aria
fallbacks), and every button without text content must carry an accessible
name. Pages are also checked for duplicate ids, which would silently break the
label[for] wiring this suite asserts.
"""

from html.parser import HTMLParser

import pytest

from tests.conftest import ADMIN_USERNAME

FIELD_TAGS = {"input", "select", "textarea"}


class PageAudit(HTMLParser):
    """Collect fields, buttons and label wiring in one pass.

    Field/button labelling is resolved after the parse (a <label for> may
    legitimately follow its field in the document), so this only gathers
    facts: field attrs + whether an ancestor is a label, button attrs +
    accumulated text, every id, and every label[for] value.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, attrs) of open elements
        self.button_stack = []   # [attrs, text chunks] of open buttons
        self.fields = []         # (tag, attrs, inside_label)
        self.buttons = []        # (attrs, text)
        self.label_ids = set()   # values of every <label for=...>
        self.ids = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag in FIELD_TAGS:
            inside_label = any(open_tag == "label" for open_tag, _ in self.stack)
            self.fields.append((tag, attrs, inside_label))
        elif tag == "button":
            self.button_stack.append([attrs, []])
        elif tag == "label" and attrs.get("for"):
            self.label_ids.add(attrs["for"])
        # never push void/inline-icon elements: they are written both paired
        # and self-closing, and nothing below needs them as an ancestor
        if tag not in ("input", "img", "br", "hr", "meta", "link", "kbd", "i"):
            self.stack.append((tag, attrs))

    def handle_data(self, data):
        if self.button_stack:
            self.button_stack[-1][1].append(data)

    def handle_endtag(self, tag):
        # XHTML-style self-closing <input/> routes through here via
        # handle_startendtag; nothing void is ever pushed, so the scan below
        # is a no-op for it.
        if tag == "button" and self.button_stack:
            attrs, chunks = self.button_stack.pop()
            self.buttons.append((attrs, "".join(chunks)))
        for depth in range(len(self.stack) - 1, -1, -1):
            if self.stack[depth][0] == tag:
                del self.stack[depth:]
                break


def audit(response):
    parser = PageAudit()
    parser.feed(response.get_data(as_text=True))
    return parser


def unlabelled_fields(parser):
    """Fields with no label[for] match, no ancestor label, no aria/title."""
    problems = []
    for tag, attrs, inside_label in parser.fields:
        if attrs.get("type") == "hidden":
            continue
        named = attrs.get("aria-label") or attrs.get("aria-labelledby") or attrs.get("title")
        if named or inside_label or attrs.get("id") in parser.label_ids:
            continue
        problems.append(f'<{tag} name="{attrs.get("name")}">')
    return problems


def unnamed_buttons(parser):
    """Buttons whose accessible name is empty text plus no aria/title."""
    problems = []
    for attrs, text in parser.buttons:
        if text.strip() or attrs.get("aria-label") or attrs.get("aria-labelledby") or attrs.get("title"):
            continue
        problems.append(f'<button id="{attrs.get("id")}" class="{attrs.get("class")}">')
    return problems


def duplicate_ids(parser):
    seen, dupes = set(), set()
    for element_id in parser.ids:
        if element_id in seen:
            dupes.add(element_id)
        seen.add(element_id)
    return sorted(dupes)


def assert_page_is_accessible(response):
    parser = audit(response)
    problems = unlabelled_fields(parser) + unnamed_buttons(parser) + [
        f"duplicate id {element_id!r}" for element_id in duplicate_ids(parser)]
    assert not problems, f"{response.request.path}: {problems}"


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

@pytest.fixture
def form_pages(client, seed):
    """(label, response) for the logged-in form pages.

    The environments edit forms live inside a macro repeated per host and per
    category, so the host/category pair is what actually exercises their ids.
    """
    seed("Grafana", "https://grafana.lan", host="pi", categories=["Ops"])
    return {
        "new-service": client.get("/webuis/new"),
        "settings": client.get("/settings"),
        "environments": client.get("/environments"),
        "dashboard": client.get("/dashboard"),
    }


@pytest.mark.parametrize("page", ["new-service", "settings", "environments", "dashboard"])
def test_logged_in_form_pages_are_accessible(form_pages, page):
    assert_page_is_accessible(form_pages[page])


def test_login_page_is_accessible(anon_client, admin):
    assert_page_is_accessible(anon_client.get("/login"))


def test_setup_admin_page_is_accessible(app):
    # no `admin` fixture: the setup form only renders while no user exists
    assert_page_is_accessible(app.test_client().get("/setup-admin"))


def test_edit_service_page_is_accessible(client, seed):
    webui_id = seed("Grafana", "https://grafana.lan")
    assert_page_is_accessible(client.get(f"/webuis/{webui_id}/edit"))


def test_flashed_toast_close_button_is_accessible(anon_client, admin):
    # a failed login renders the toast (and its icon-only close button) inline
    response = anon_client.post("/login", data={"username": ADMIN_USERNAME,
                                                "password": "wrong"})
    assert_page_is_accessible(response)
