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

"""The background blur toggle: settings round-trip and rendering.

The blur only makes sense with a background image, so the rendered layer and
its blur-in class depend on both settings. The animation itself (app.css
keyframes) is visual; these tests pin the markup that triggers it.
"""

import io
import re

import pytest

# 1x1 transparent PNG.
_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d4944415478da63fcffffff0300050001a5f5ce4d00"
    "00000049454e44ae426082"
)


def upload_background(client):
    return client.post(
        "/settings",
        data={
            "healthcheck_interval_minutes": "5",
            "background_image": (io.BytesIO(_PNG), "bg.png"),
        },
        follow_redirects=True,
    )


def test_blur_is_off_by_default(app):
    from app.healthchecks import get_app_settings

    with app.app_context():
        assert get_app_settings().background_blur_enabled is False


def test_settings_post_persists_the_toggle(client, app):
    response = client.post(
        "/settings",
        data={"healthcheck_interval_minutes": "5",
              "background_blur_enabled": "1"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    from app.healthchecks import get_app_settings

    with app.app_context():
        assert get_app_settings().background_blur_enabled is True

    # Saving again without the checkbox turns it back off.
    client.post("/settings",
                data={"healthcheck_interval_minutes": "5"},
                follow_redirects=True)
    with app.app_context():
        assert get_app_settings().background_blur_enabled is False


def test_background_layer_is_rendered_when_an_image_is_set(client, app):
    upload_background(client)
    page = client.get("/", follow_redirects=True).get_data(as_text=True)
    assert 'class="bg-layer"' in page


def test_blur_class_only_with_image_and_toggle(client, app):
    # Image but no blur: layer without the blur-in class.
    upload_background(client)
    page = client.get("/", follow_redirects=True).get_data(as_text=True)
    assert 'class="bg-layer"' in page
    assert "bg-layer-blur-in" not in page

    # Blur on: class appears on the layer.
    client.post(
        "/settings",
        data={"healthcheck_interval_minutes": "5",
              "background_blur_enabled": "1"},
        follow_redirects=True,
    )
    page = client.get("/", follow_redirects=True).get_data(as_text=True)
    assert re.search(r'class="bg-layer[^"]*bg-layer-blur-in', page)

    # No image at all: no layer, even with blur on.
    client.post(
        "/settings",
        data={"healthcheck_interval_minutes": "5",
              "background_blur_enabled": "1",
              "clear_background": "1"},
        follow_redirects=True,
    )
    page = client.get("/", follow_redirects=True).get_data(as_text=True)
    assert 'class="bg-layer"' not in page
