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

"""Service-card Edit/Delete actions are icon-only buttons with tooltips.

The buttons used to carry visible "Edit" / "Delete" text. They are now Font
Awesome icons (fa-pen-to-square / fa-trash, matching the Environments page),
with the old labels kept as native title tooltips and aria-labels naming the
service.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

pytestmark = pytest.mark.browser


@pytest.fixture
def catalog(seed):
    return {"Plex": seed("Plex", "https://plex.lan", host="nas")}


def card(page, name):
    return page.locator(".service-card", has=page.locator(f'.font-display:text-is("{name}")'))


def test_edit_and_delete_are_icons_with_title_tooltips(dashboard, catalog):
    page = dashboard()
    service = card(page, "Plex")
    service.hover()  # actions reveal on hover

    edit = service.locator(".service-card__actions a")
    delete = service.locator(".service-card__actions button.delete-btn")

    expect(edit).to_be_visible()
    expect(delete).to_be_visible()

    # icon-only: no text left in either control
    expect(edit).to_have_text("")
    expect(delete).to_have_text("")
    expect(edit.locator("i.fa-pen-to-square")).to_have_count(1)
    expect(delete.locator("i.fa-trash")).to_have_count(1)

    # the old labels survive as tooltips (native title) and accessible names
    expect(edit).to_have_attribute("title", "Edit")
    expect(delete).to_have_attribute("title", "Delete")
    expect(edit).to_have_attribute("aria-label", "Edit Plex")
    expect(delete).to_have_attribute("aria-label", "Delete Plex")

    # wiring unchanged: same href / delete endpoint + confirm text
    expect(edit).to_have_attribute("href", f"/webuis/{catalog['Plex']}/edit")
    expect(delete).to_have_attribute(
        "data-url", f"/webuis/{catalog['Plex']}/delete")
    expect(delete).to_have_attribute("data-confirm", "Delete this service?")


def test_icons_are_actually_rendered_by_font_awesome(dashboard, catalog):
    """A missing glyph would silently show a blank box, so check the font."""
    page = dashboard()
    service = card(page, "Plex")
    service.hover()
    for icon in service.locator(".service-card__actions i").all():
        family = icon.evaluate("el => getComputedStyle(el).fontFamily")
        assert "Font Awesome" in family, f"icon not rendered by FA: {family!r}"


URL_IS_TRUNCATED = "el => el.scrollWidth > el.clientWidth"
PAGE_SCROLLS_SIDEWAYS = (
    "() => document.documentElement.scrollWidth > document.documentElement.clientWidth")


@pytest.mark.parametrize("labels", [False, True])
@pytest.mark.parametrize("width", [1280, 390])
def test_hidden_actions_take_no_room(dashboard, seed, set_settings, labels, width):
    """Collapsed, the actions must not squeeze the name/URL beside them.

    visibility:hidden alone keeps their box, which with "Show labels on card
    buttons" (much wider buttons) truncated the URL on every resting card.
    Collapsing them must not leave them spilling past the card either: that
    made phones scroll sideways. The URL fits a resting card at both widths
    but not beside the revealed buttons.
    """
    seed("NSAdmin", "http://nullsca:5000/a/fairly/long/path", host="nas")
    set_settings(show_card_button_labels=labels)
    page = dashboard()
    page.set_viewport_size({"width": width, "height": 844})
    service = card(page, "NSAdmin")
    url = service.locator("a span.truncate")

    page.mouse.move(0, 0)  # nothing hovered
    assert url.evaluate(URL_IS_TRUNCATED) is False
    assert page.evaluate(PAGE_SCROLLS_SIDEWAYS) is False

    service.hover()
    expect(service.locator(".service-card__actions a")).to_be_visible()  # waits out the reveal delay
    assert url.evaluate(URL_IS_TRUNCATED) is True
    assert page.evaluate(PAGE_SCROLLS_SIDEWAYS) is False
