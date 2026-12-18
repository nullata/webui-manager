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

"""The history modal renders stored status_text as text, never as HTML.

status_text comes from str(exc)[:255] in the healthcheck worker - stored data
that can carry markup (an exception message echoing the healthcheck URL).
This seeds a log row with an img-onerror payload and asserts the modal shows
the literal string and creates no elements.
"""

from datetime import datetime, timezone

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

pytestmark = pytest.mark.browser

PAYLOAD = '<img src=x onerror="window.pwned=1"><b>not bold</b>'


def test_history_modal_renders_status_text_as_text(app, seed, dashboard):
    from app.models import HealthCheckLog, db

    webui_id = seed("Grafana", "https://grafana.lan")
    with app.app_context():
        db.session.add(HealthCheckLog(
            webui_id=webui_id,
            checked_at=datetime.now(timezone.utc),
            is_ok=False,
            status_text=PAYLOAD))
        db.session.commit()

    page = dashboard()
    # the History button sits in the card's hover-reveal section
    page.hover(".service-card")
    page.click("button.history-btn")
    expect(page.locator("#history-tbody tr")).to_have_count(1)

    status_text = page.locator("#history-tbody .history-text-fail").inner_text()
    assert PAYLOAD in status_text
    # the payload parsed as HTML would create both elements and run the
    # onerror handler
    assert page.locator("#history-tbody img").count() == 0
    assert page.locator("#history-tbody b").count() == 0
    assert page.evaluate("() => window.pwned") is None
