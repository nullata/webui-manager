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

"""The Environments page as a taxonomy editor: usage counts and delete guards.

Rows carry data-name/data-usage attributes; the template must reflect what
the dashboard actually uses, and delete affordances must match the server
rules (hosts with services cannot be deleted; categories unlink silently).
"""

import re


ROW_ATTR = re.compile(
    r'class="[^"]*\benv-row\b[^"]*"[^>]*?data-name="([^"]*)"[^>]*?data-usage="(\d+)"',
    re.S)


def usage_by_name(response):
    """{name: usage} for every rendered row (hosts then categories)."""
    rows = ROW_ATTR.findall(response.get_data(as_text=True))
    return {name: int(usage) for name, usage in rows}


def row_block(page, name):
    """The markup of one row, from its data-name to the next row's (or the
    section end). Enough to scope delete-button/label assertions to a row."""
    start = page.rindex("<div", 0, page.index(f'data-name="{name}"'))
    rest = page[start:]
    nxt = re.search(r'class="[^"]*\benv-row(?=[" ])', rest[10:])
    return rest[:nxt.start() + 10] if nxt else rest


def test_usage_counts_render(client, sample_catalog, app):
    # Create the taxonomy rows the catalog references.
    for name in ("nas", "pi", "arrakis"):
        client.post("/hosts", data={"name": name})
    for name in ("Media", "Ops"):
        client.post("/categories", data={"name": name})

    page = client.get("/environments").get_data(as_text=True)
    usage = usage_by_name(client.get("/environments"))
    assert usage == {"nas": 2, "pi": 2, "arrakis": 1, "Media": 2, "Ops": 3}
    assert 'data-usage="2"' in page


def test_in_use_host_delete_is_disabled(client, sample_catalog, app):
    client.post("/hosts", data={"name": "nas"})
    client.post("/hosts", data={"name": "spare"})
    page = client.get("/environments").get_data(as_text=True)

    in_use = row_block(page, "nas")
    # Inert: no delete-btn class (JS hook), no data-url (nothing to POST),
    # and the disabled attribute. Server-side 409 remains the real guard.
    assert "delete-btn" not in in_use
    assert "data-url" not in in_use
    assert re.search(r"<button[^>]*disabled", in_use)
    assert "delete-btn" in row_block(page, "spare")


def test_sidebar_tabs_and_panels(client, sample_catalog, app):
    client.post("/hosts", data={"name": "nas"})
    client.post("/categories", data={"name": "Media"})
    page = client.get("/environments").get_data(as_text=True)

    # One tab button per section, one panel per section; hosts visible,
    # categories hidden until its tab is clicked (JS + hash pick the tab).
    assert re.search(r'data-env-tab="hosts"[^>]*>\s*<i', page)
    assert re.search(r'data-env-tab="categories"[^>]*>\s*<i', page)
    assert re.search(r'id="panel-hosts"', page)
    assert re.search(r'id="panel-categories" class="hidden"', page)
    # Tab labels carry the usage counts.
    assert "Hosts" in page and "Categories" in page


def test_search_bar_and_row_haystacks(client, sample_catalog, app):
    client.post("/hosts", data={"name": "File Server", "description": "smb shares"})
    client.post("/categories", data={"name": "media"})
    page = client.get("/environments").get_data(as_text=True)

    # Client-side filter input; JS matches against each row's data-search.
    assert 'id="env-search"' in page
    # Haystack carries name AND description, lowercased, per row.
    host_row = row_block(page, "File Server")
    assert 'data-search="file server smb shares"' in host_row
    assert 'data-search="media"' in row_block(page, "media")


def test_search_panel_holds_search_and_add_button(client, app):
    page = client.get("/environments").get_data(as_text=True)

    # Dashboard-style search-panel container holding both the filter input
    # and the Add trigger (which opens the modal), like the dashboard's
    # "Add Service" link sitting in the same bar.
    start = page.find('id="env-search-panel"')
    panel = page[start:page.find('aria-label="Environment sections"', start)]
    assert start != -1 and 'class="search-panel' in page[max(0, start - 200):start]
    assert 'id="env-search"' in panel
    assert 'id="env-add-btn"' in panel
    # Ctrl+K hotkey parity with the dashboard.
    assert 'id="search-hotkey-hint"' in panel


def test_add_form_lives_in_a_modal(client, app):
    page = client.get("/environments").get_data(as_text=True)

    # The single add form is now inside a hidden modal opened by the button.
    modal = re.search(r'<div id="env-add-modal"[^>]*class="hidden fixed[^"]*"(.*?)\Z', page, re.S)
    assert modal, "add modal not found (or not hidden by default)"
    assert 'id="env-add-form"' in modal.group(1)
    assert 'name="record_type"' in modal.group(1)
    assert 'value="host"' in modal.group(1) and 'value="category"' in modal.group(1)
    assert 'id="env-add-modal-close"' in modal.group(1)
    # One form only, wherever it renders.
    assert page.count('id="env-add-form"') == 1


def test_category_delete_confirm_states_unlink_count(client, sample_catalog, app):
    client.post("/categories", data={"name": "Ops"})
    client.post("/categories", data={"name": "unused-cat"})
    page = client.get("/environments").get_data(as_text=True)

    confirm = re.search(r'data-name="Ops".*?data-confirm="([^"]*)"',
                        row_block(page, "Ops"), re.S)
    assert confirm and "3 services" in confirm.group(1)
    assert "env-row-unused" in row_block(page, "unused-cat")
