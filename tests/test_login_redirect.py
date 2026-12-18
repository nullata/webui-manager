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

"""The ?next= param after login must only ever point back at this app.

"//evil.com" and "/\\evil.com" both start with "/" yet browsers treat them as
protocol-relative URLs, so the old startswith("/") guard was an open redirect.
These tests pin the accepted shapes (single-slash relative paths) and the
rejected ones.
"""

from urllib.parse import quote

import pytest

from tests.conftest import ADMIN_PASSWORD, ADMIN_USERNAME


def login(anon_client, next_value=None):
    """POST valid credentials; return the redirect response."""
    url = "/login" + (f"?next={quote(next_value, safe='')}" if next_value is not None else "")
    return anon_client.post(url, data={"username": ADMIN_USERNAME,
                                       "password": ADMIN_PASSWORD})


@pytest.mark.parametrize("next_value, expected", [
    ("/dashboard", "/dashboard"),
    ("/webuis/new", "/webuis/new"),
    ("/settings?q=plex", "/settings?q=plex"),
    # protocol-relative and backslash tricks: "/" prefix, but off-site
    ("//evil.com", "/dashboard"),
    ("/\\evil.com", "/dashboard"),
    # browsers strip ASCII tab/newline before parsing, so "/\t/example.com"
    # reads as "//example.com" to them (urlparse drops the characters too,
    # which is what makes the netloc check catch it) - pin that here
    ("/\t/example.com", "/dashboard"),
    ("/\n/example.com", "/dashboard"),
    ("https://evil.com", "/dashboard"),
    ("", "/dashboard"),
])
def test_next_redirect_is_same_site_only(anon_client, admin, next_value, expected):
    response = login(anon_client, next_value)
    assert response.status_code == 302
    assert response.headers["Location"] == expected


def test_missing_next_falls_back_to_the_dashboard(anon_client, admin):
    response = login(anon_client)
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"
