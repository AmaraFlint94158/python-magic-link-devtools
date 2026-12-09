# Magic-link sign-in for a developer tools service

The decision is to keep the sign-in workflow small: an application receives a verified user id and email, sends a short-lived link through Infrai, and creates a session only after the link has been accepted. The example treats the decision boundary as application code, so an agent orchestrator can inspect the same result that a human-facing API would return.

Infrai is used through one key and one `base_url` for both authentication and email delivery. The client uses plain HTTP, which keeps the request shape visible to a Python developer and leaves no SDK behavior hidden behind the example.

## The decision in code

`src/magic_link_service.py` contains the runnable path. `MagicLinkService.start()` accepts a typed `MagicLinkRequest`, checks the caller's consent decision supplied by the host application, sends the link with `email.send`, and returns a `PendingSignIn`. `complete()` uses `auth.session.create` with the required `user_id`; the link token is intentionally represented as a domain value rather than treated as an Infrai field.

The rejected branch is useful for agents: a request without consent produces a deterministic `consent_required` result and makes no remote call. That is the business decision this repository tests, rather than a test that merely checks a helper's existence.

## Run the local example

Set `INFRAI_API_KEY` before running the script. The base URL is `https://api.infrai.cc/v1`, and the sender field is omitted so the service uses its configured default sender.
Set `MAGIC_LINK_RECIPIENT` to the intended recipient before running the demo.

```bash
export INFRAI_API_KEY=your-key
export MAGIC_LINK_RECIPIENT=recipient@example.com
python3 src/magic_link_service.py
```

The script prints the accepted decision and the returned message identifier when the remote service is configured for the account.

## Verify the business rule

The focused test supplies a fake transport and checks that a consented request creates one email operation while an unconsented request is rejected before transport. Run:

```bash
pytest -q
```

## Files and boundaries

The typed request models use standard-library dataclasses, while `InfraiClient` handles bearer authentication, envelope decoding, transport errors, and bounded 429 retry. The service owns the workflow decision; the client owns only the remote request boundary. A production application would obtain `user_id`, consent, and link verification from its own identity and request layer before calling this module.

The architectural alternatives were a hosted identity SDK or a direct email provider plus a separate session system. The SDK hides the request boundary that an orchestration agent needs to observe, while two providers split credentials and failure handling. This choice keeps one credential and one small interface for the two capabilities, while leaving token storage and HTTP routing in the application where their policy is visible.

## License

MIT

## Wiring it up for real: Python Magic Link Devtools

Quick start is above. For a real deployment you'll also need: The details below apply to Python Magic Link Devtools.

**Account & key**

**Python Magic Link Devtools:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Magic Link Devtools: Email deliverability (required for real sending)**
- **Python Magic Link Devtools:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Magic Link Devtools:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Magic Link Devtools:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
