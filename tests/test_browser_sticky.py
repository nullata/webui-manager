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

"""Sticky pinned stack (header -> search bar -> env tabs) at phone width.

The pin offset used to be a hardcoded 4.5rem that only applied at >=640px:
on phones the header wraps to two rows, so search panels scrolled away
entirely (dashboard) or the sidebar tabs pinned mid-air at a stale offset
(environments). app.js now measures the header and publishes --pin-top;
these tests pin that behaviour at 390x844.
"""

import pytest

from tests.conftest import ADMIN_PASSWORD, ADMIN_USERNAME

pytest.importorskip("playwright.sync_api")

pytestmark = pytest.mark.browser


@pytest.fixture
def mobile_page(browser, live_server, admin):
    """Logged-in page in a phone-sized context (390x844)."""
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.goto(f"{live_server.base_url}/login")
    page.fill('input[name="username"]', ADMIN_USERNAME)
    page.fill('input[name="password"]', ADMIN_PASSWORD)
    page.click('button[type="submit"]')
    page.wait_for_url("**/dashboard")
    yield page
    context.close()


STACK_GEOMETRY_JS = """() => {
    const header = document.querySelector('header').getBoundingClientRect();
    const panel = document.querySelector('TARGET').getBoundingClientRect();
    const nav = document.querySelector('.env-nav');
    return {headerBottom: header.bottom, panelTop: panel.top, panelBottom: panel.bottom,
            navTop: nav ? nav.getBoundingClientRect().top : null};
}"""


def _make_it_scroll(seed, count=14, one_host_per_service=False):
    """Seed enough services that a phone page is *taller than viewport +
    400px*. Without this the scroll clamps to 0 and the sticky assertions
    measure an unscrolled page (what CI showed first time: scroll 0, panel
    at its natural offset).

    The environments page lists hosts, not cards, so it needs rows: one
    host per service keeps row count == service count there.
    """
    for i in range(count):
        host = f"box{i}" if one_host_per_service else f"box{i % 4}"
        seed(f"Svc {i:02d}", url=f"https://svc{i:02d}.lan", host=host)


def test_dashboard_search_panel_pins_under_header_on_mobile(mobile_page, live_server, seed):
    _make_it_scroll(seed)
    page = mobile_page
    page.goto(f"{live_server.base_url}/dashboard")
    page.evaluate("window.scrollTo(0, 400)")
    page.wait_for_timeout(250)
    assert page.evaluate("window.scrollY") >= 390, "page must actually scroll"
    geo = page.evaluate(STACK_GEOMETRY_JS.replace("TARGET", "#search-form"))
    # Parked directly under the header (within a few px), not scrolled away.
    assert geo["panelTop"] >= geo["headerBottom"] - 4
    assert geo["panelTop"] <= geo["headerBottom"] + 12


def test_environments_stack_pins_without_gaps_on_mobile(mobile_page, live_server, seed):
    _make_it_scroll(seed, one_host_per_service=True)  # 14 host rows on this page
    page = mobile_page
    page.goto(f"{live_server.base_url}/environments")
    page.evaluate("window.scrollTo(0, 400)")
    page.wait_for_timeout(250)
    assert page.evaluate("window.scrollY") >= 390, "page must actually scroll"
    geo = page.evaluate(STACK_GEOMETRY_JS.replace("TARGET", "#env-search-panel"))
    assert geo["panelTop"] >= geo["headerBottom"] - 4  # bar under the header
    assert geo["panelTop"] <= geo["headerBottom"] + 12
    gap = geo["navTop"] - geo["panelBottom"]
    assert 0 <= gap <= 24  # tabs sit right under the bar, no mid-air float
