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

"""The "Show labels on card buttons" setting: settings round-trip and the
dashboard markup it switches between.

Off (the default) keeps the icon-only actions pinned by
test_browser_card_actions.py; on adds the "Edit"/"Delete" text next to the
icons and drops the then-redundant title tooltips.
"""

import re


def actions_html(html):
    match = re.search(r'<div class="service-card__actions[^"]*">(.*?)</div>', html, re.S)
    assert match, "no service-card__actions block on the page"
    return match.group(1)


def test_labels_are_off_by_default(app):
    from app.healthchecks import get_app_settings

    with app.app_context():
        assert get_app_settings().show_card_button_labels is False


def test_settings_post_persists_the_toggle(client, app):
    from app.healthchecks import get_app_settings

    response = client.post(
        "/settings",
        data={"healthcheck_interval_minutes": "5",
              "show_card_button_labels": "1"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        assert get_app_settings().show_card_button_labels is True

    # Saving again without the checkbox turns it back off.
    client.post("/settings",
                data={"healthcheck_interval_minutes": "5"},
                follow_redirects=True)
    with app.app_context():
        assert get_app_settings().show_card_button_labels is False


def test_settings_page_renders_the_toggle_state(client, set_settings):
    set_settings(show_card_button_labels=True)
    html = client.get("/settings").text
    assert re.search(r'id="show_card_button_labels"[^>]*\bchecked\b', html)


def test_off_renders_icon_only_buttons_with_tooltips(client, seed):
    seed("Plex", "https://plex.lan", host="nas")
    actions = actions_html(client.get("/dashboard").text)
    assert 'title="Edit"' in actions and 'title="Delete"' in actions
    assert "<span>Edit</span>" not in actions
    assert "<span>Delete</span>" not in actions


def test_on_renders_text_labels_without_tooltips(client, seed, set_settings):
    seed("Plex", "https://plex.lan", host="nas")
    set_settings(show_card_button_labels=True)
    actions = actions_html(client.get("/dashboard").text)
    assert 'fa-pen-to-square"></i><span>Edit</span>' in actions
    assert 'fa-trash"></i><span>Delete</span>' in actions
    # The visible text replaces the tooltip; the accessible name stays.
    assert "title=" not in actions
    assert 'aria-label="Edit Plex"' in actions
    assert 'aria-label="Delete Plex"' in actions
