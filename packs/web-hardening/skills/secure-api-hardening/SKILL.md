---
name: secure-api-hardening
description: >-
  Harden web APIs and HTTP surface: HTTPS, rate limits, validation, CORS,
  security headers, and dependency updates. Use when securing a public API,
  reviewing Next/Express/Rails/FastAPI configs, or reducing abuse that leads
  to data theft.
---

# Secure API and HTTP hardening

Goal: reduce abuse, interception, and injection at the HTTP edge.

## Checklist

1. **Transport**
   - HTTPS only in production; enable HSTS.
   - Redirect HTTP → HTTPS at the load balancer or app.

2. **Rate limiting**
   - Limit login, password reset, OTP, and expensive search/export endpoints.
   - Per-IP and per-account limits where possible.

3. **Input validation**
   - Validate types, lengths, enums on the **server**.
   - Reject unexpected fields on sensitive mutations.

4. **CORS**
   - Allow only known front-end origins.
   - Avoid `Access-Control-Allow-Origin: *` with credentials.

5. **Security headers**
   - `Content-Security-Policy` (tight default)
   - `X-Content-Type-Options: nosniff`
   - `X-Frame-Options` or CSP `frame-ancestors`
   - `Referrer-Policy`, `Permissions-Policy` as appropriate

6. **Supply chain**
   - Keep framework, ORM, and TLS libraries updated.
   - Run `npm audit` / `pip`/`cargo` advisories; patch critical CVEs quickly.

7. **Sessions / tokens**
   - HttpOnly, Secure, SameSite cookies for session cookies.
   - Short-lived access tokens; rotate refresh tokens on use if applicable.

## Agent actions

1. Inspect reverse-proxy and app middleware for TLS, CORS, headers, rate limits.
2. List missing controls with config file references.
3. Propose minimal middleware/config patches.

## Output format

```markdown
## Hardening gaps
…

## Suggested config / middleware
…
```
