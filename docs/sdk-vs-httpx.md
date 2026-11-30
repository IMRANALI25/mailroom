# The official SDK vs our httpx

Step 18: Mailroom pointed the official `resend` package at the practice
server and wrote the same send with it. Here they are side by side, then
what the package's own source shows, then the decision.

## Side by side

```python
# ours (mailroom/sending.py): the request is explicit
response = client.post(
    "/emails",
    json={"from": FROM_ADDRESS, "to": to, "subject": subject, "text": text},
    headers={"Authorization": f"Bearer {server.key}", "Idempotency-Key": key},
)
if response.status_code >= 400:
    raise server_said(response)   # our message, from the server's body

# theirs: the request is inside the library
import resend
resend.api_key = "re_practice"          # RESEND_API_URL points it at the
params: resend.Emails.SendParams = {    # practice server (see below)
    "from": "onboarding@resend.dev",
    "to": ["delivered@resend.dev"],
    "subject": "Sent by the official SDK",
    "text": "Hi there,",
}
email = resend.Emails.send(params)      # returns {'id': ...} or raises
```

Both were run against `http://localhost:4000`. Both got the email through.

## What the package's own source shows

All paths relative to `.venv/Lib/site-packages/resend/`.

- **Where it builds the request**: `http_client_requests.py:28-41` —
  `requests.request(method=..., url=..., headers=..., json=..., data=...)`
  inside its own HTTP layer. So the SDK ships a second HTTP stack
  (`requests`) next to our `httpx`.
- **Where an error becomes an exception**: `request.py:43-52` reads the
  body's `statusCode`, and calls `raise_for_code_and_type(...)` at
  `request.py:52`; `exceptions.py:229` maps codes to typed errors
  (`ValidationError`, `RateLimitError`, `ApplicationError`, ...).
- **Its timeout**: 30 seconds, hardcoded default —
  `http_client_requests.py:13` (`def __init__(self, timeout: int = 30)`).
- **Whether it retries**: **it never retries.** A search for retry/backoff
  across the package finds only the advice text inside `RateLimitError`
  ("wait before retrying") and idempotency-key docstrings. One request,
  one answer, one exception.
- **What it does give**: typed errors, and an idempotency key if you pass
  one — `emails/_emails.py:426-435` documents `idempotency_key` and sends
  it as the `Idempotency-Key` header.
- **Pointing it at the practice server**: `__init__.py:160` — the SDK reads
  `RESEND_API_URL` itself (default `https://api.resend.com`), the same
  variable Mailroom reads. That is why one env var moves both.

## The decision: Mailroom keeps httpx

The SDK does two things for us: it builds the request, and it maps errors
to exceptions. Everything Mailroom needs around that is left to us — and
we already built it, with tests:

- the retry policy (the SDK has none; ours: 3 tries, growing waits, never
  a 4xx)
- the two guards (localhost only, our domains only — the SDK would happily
  POST to the real service)
- error messages that show the server's own message and our exit codes
- the latency simulation and the at-once limit for the practice lab

Keeping httpx also means one HTTP stack instead of two, and the request is
visible in our code, not behind a wrapper. The `resend` package stays in
its own dependency group for this comparison only.

Without an idempotency key, how could a retry send twice? The first request
may have succeeded on the server while its answer got lost on the way back —
the retry is then a brand-new email. The key is how the server recognizes
the same email; with it, the same key twice is one email, and the same key
with a different payload is a 409.
