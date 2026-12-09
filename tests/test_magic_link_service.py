import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.magic_link_service import InfraiClient, MagicLinkRequest, MagicLinkService


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def test_consent_is_required_before_sending_link():
    calls = []

    def transport(request, timeout):
        calls.append(request)
        return FakeResponse({"ok": True, "data": {"message_id": "msg-1"}, "error": None, "metadata": {}})

    service = MagicLinkService(InfraiClient("test-key", transport=transport))
    with pytest.raises(ValueError, match="consent_required"):
        service.start(MagicLinkRequest("u-1", "dev@example.com", False, "https://example.test/sign-in"))
    assert calls == []

    pending = service.start(MagicLinkRequest("u-1", "dev@example.com", True, "https://example.test/sign-in"))
    assert pending.message_id == "msg-1"
    assert calls[0].get_method() == "POST"
