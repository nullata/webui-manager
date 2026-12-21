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

"""Release notes: parsing/rendering of RELEASE-NOTES.md sections, and the
in-app "what's new" modal (auto-show once per version, seen-tracking route,
logged-out guard).

The unit tests feed the parser text directly; the modal tests point
NOTES_PATH at a temp file so they don't depend on what the repo's notes
happen to contain today.
"""

import textwrap

import pytest

from app.release_notes import APP_VERSION, raw_section, render, section

NOTES = textwrap.dedent("""\
    ## [9.9.9] - Unreleased

    ### Added
    - **Background blur toggle.** The image renders as a `.bg-layer` so it
      can be blurred without touching content.

    ### Changed
    - **Mobile pass.**
      - Bigger tap targets.
      - One-row search bar.
    - Other change.

    ## [9.9.8] - 2026-01-01

    ### Fixed
    - Old fix.
    """)


# --------------------------------------------------------------------------
# Parser / renderer
# --------------------------------------------------------------------------

def test_raw_section_stops_at_next_heading():
    body = raw_section("9.9.9", NOTES)
    assert "Background blur toggle" in body
    assert "Old fix" not in body
    assert not body.startswith("## ")


def test_raw_section_missing_version_returns_none():
    assert raw_section("9.9.7", NOTES) is None
    # Prefixes must not match: "9.9.9" is not "9.9".
    assert raw_section("9.9", NOTES) is None


def test_render_escapes_html_first():
    html_out = render("- Danger: <script>alert('x')</script>")
    assert "<script>" not in html_out
    assert "&lt;script&gt;" in html_out
    # html.escape writes the quote as &#x27;, not &#39;.
    assert "<li>Danger: &lt;script&gt;alert(&#x27;x&#x27;)&lt;/script&gt;</li>" in html_out


def test_render_subheadings_and_bullets():
    html_out = render(raw_section("9.9.9", NOTES))
    assert "<h4>Added</h4>" in html_out
    assert "<strong>Background blur toggle.</strong>" in html_out
    # Wrapped continuation line glued onto its bullet, not a new <p>.
    assert "blurred without touching content.</li>" in html_out
    assert "<p>can be blurred" not in html_out


def test_render_nested_bullets():
    html_out = render(raw_section("9.9.9", NOTES))
    assert "<li><strong>Mobile pass.</strong><ul>" in html_out
    assert "<li>Bigger tap targets.</li><li>One-row search bar.</li></ul></li>" in html_out
    # Every list closes; the sibling top-level bullet follows.
    assert html_out.count("<ul>") == html_out.count("</ul>")
    assert "<li>Other change.</li>" in html_out


@pytest.mark.parametrize("markdown, expected", [
    # A sub-list ending the section must close its parent <li> too.
    ("- A\n  - B", "<ul><li>A<ul><li>B</li></ul></li></ul>"),
    # Same when a heading follows instead.
    ("- A\n  - B\n### Next", "<ul><li>A<ul><li>B</li></ul></li></ul><h4>Next</h4>"),
])
def test_render_closes_parent_li_after_trailing_sub_list(markdown, expected):
    assert render(markdown) == expected


def test_render_bold_and_code():
    html_out = render("- Use `AUTO_MIGRATE=false` to skip the **legacy** path.")
    assert "<code>AUTO_MIGRATE=false</code>" in html_out
    assert "<strong>legacy</strong>" in html_out
    # Bold inside a code span is left literal.
    assert "<code>**bold**</code>" in render("literal `**bold**` here")


def test_section_returns_none_for_missing_or_unreadable_file(tmp_path):
    assert section("9.9.9", NOTES) is not None
    assert section("9.9.7", NOTES) is None
    assert section("", NOTES) is None

    from app import release_notes

    old = release_notes.NOTES_PATH
    release_notes.NOTES_PATH = tmp_path / "nope.md"
    try:
        assert section("9.9.9") is None
    finally:
        release_notes.NOTES_PATH = old


def test_real_release_notes_cover_the_running_version():
    # The shipped RELEASE-NOTES.md must have a section for the shipped
    # VERSION, or the in-app modal and the GitHub release job are both
    # silently dead.
    html_out = section(APP_VERSION)
    assert html_out is not None and "<li>" in html_out


# --------------------------------------------------------------------------
# Modal rendering + seen-tracking
# --------------------------------------------------------------------------

@pytest.fixture
def fake_notes(monkeypatch, tmp_path):
    """Point NOTES_PATH at notes for the running VERSION, so the modal
    renders deterministically no matter what the repo file says."""
    path = tmp_path / "RELEASE-NOTES.md"
    path.write_text(
        f"## [{APP_VERSION}] - Unreleased\n\n### Added\n- **Test note.** Uses `code`.\n",
        encoding="utf-8")
    monkeypatch.setattr("app.release_notes.NOTES_PATH", path)
    return path


def test_dashboard_auto_shows_unseen_and_links_whats_new(client, fake_notes):
    html = client.get("/dashboard").text
    assert 'id="release-notes-modal"' in html
    assert 'data-release-notes-unseen="1"' in html
    assert "Test note." in html
    assert "<code>code</code>" in html
    assert 'id="whats-new-btn"' in html


def test_seen_route_records_version_and_suppresses_auto_show(client, app, fake_notes):
    response = client.post("/release-notes/seen")
    assert response.status_code == 200
    assert response.get_json() == {"ok": True}

    from app.healthchecks import get_app_settings

    with app.app_context():
        assert get_app_settings().release_notes_seen_version == APP_VERSION

    # The modal stays available (footer link) but no longer auto-opens.
    html = client.get("/dashboard").text
    assert 'id="release-notes-modal"' in html
    assert "data-release-notes-unseen" not in html


def test_seen_route_requires_login(app, admin):
    # admin exists, so login_required redirects to /login rather than the
    # first-run setup page.
    anon = app.test_client()
    response = anon.post("/release-notes/seen")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_no_modal_when_no_section_for_version(client, monkeypatch, tmp_path):
    path = tmp_path / "RELEASE-NOTES.md"
    path.write_text("## [0.0.1] - 2020-01-01\n\n- Ancient.\n", encoding="utf-8")
    monkeypatch.setattr("app.release_notes.NOTES_PATH", path)
    html = client.get("/dashboard").text
    assert "release-notes-modal" not in html
    assert "whats-new-btn" not in html


def test_logged_out_pages_never_render_the_modal(anon_client, app, admin, fake_notes):
    # Log in credentials exist, but this client is anonymous: /login renders
    # base.html and must not leak notes or the modal.
    response = anon_client.get("/login")
    assert response.status_code == 200
    assert "release-notes-modal" not in response.text
