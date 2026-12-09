from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url="https://api.infrai.cc/v1", transport: Callable[..., Any] | None = None):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.transport = transport or urlopen

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.transport(request, timeout=10) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                if not envelope.get("ok"):
                    error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                    raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
                return envelope
            except HTTPError as error:
                try:
                    envelope = json.loads(error.read().decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    envelope = {}
                if envelope and not envelope.get("ok"):
                    detail = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                    raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, error.code)
                if error.code != 429 or attempt == 2:
                    raise
                delay = error.headers.get("Retry-After")
                time.sleep(float(delay) if delay else 2**attempt)
            except URLError:
                raise
        raise RuntimeError("request retry limit reached")


@dataclass(frozen=True)
class MagicLinkRequest:
    user_id: str
    email: str
    consent_granted: bool
    return_to: str


@dataclass(frozen=True)
class PendingSignIn:
    user_id: str
    message_id: str
    return_to: str


class MagicLinkService:
    def __init__(self, infrai: InfraiClient):
        self.infrai = infrai

    def start(self, request: MagicLinkRequest) -> PendingSignIn:
        if not request.consent_granted:
            raise ValueError("consent_required")
        envelope = self.infrai.request(
            "POST",
            "/email/send",
            {"to": request.email, "subject": "Your developer-tools sign-in link", "body": f"Sign in at {request.return_to}"},
        )
        return PendingSignIn(request.user_id, envelope["data"]["message_id"], request.return_to)

    def complete(self, user_id: str) -> dict[str, Any]:
        envelope = self.infrai.request(
            "POST",
            "/auth/session/create",
            {"user_id": user_id, "method": "magic_link", "mfa_factor": None, "require_mfa": False},
        )
        return envelope["data"]


def main() -> None:
    api_key = os.environ["INFRAI_API_KEY"]
    recipient = os.environ["MAGIC_LINK_RECIPIENT"]
    service = MagicLinkService(InfraiClient(api_key))
    pending = service.start(MagicLinkRequest("developer-42", recipient, True, "https://devtools.example/sign-in"))
    print(json.dumps({"decision": "link_sent", "message_id": pending.message_id}))


if __name__ == "__main__":
    main()
