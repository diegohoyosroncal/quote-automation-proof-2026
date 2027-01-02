# Private demo deployment
The demo has **no customer authentication, subscriptions, payment collection, or rate limiting**. Do not expose it publicly or submit sensitive information.

## Private container (localhost only)
Run `docker compose -f compose.private.yml up --build -d` and open http://127.0.0.1:8765 on the same machine. The compose file publishes only to loopback. Do not forward the port, attach a public domain, or expose this service through a proxy.

## Check
Run `python -m unittest -v test_motor.py test_self_service.py`. For HTTP smoke tests run `python -m unittest -v test_http_smoke.py`.

## Before commercial deployment
Implement real authentication, tenant isolation, payment webhook verification, subscriptions, request throttling, upload safety, privacy/retention policies and production observability. The current quotes are drafts and must not be sent as approved supplier offers.
