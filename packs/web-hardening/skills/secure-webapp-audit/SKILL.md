---
name: secure-webapp-audit
description: >-
  Run a structured security self-audit focused on database info theft. Use when
  the user asks for a security review, checklist pass, or "is my web app safe
  against DB data theft." Orchestrates the other secure-* skills in priority
  order.
---

# Web app security audit (DB data theft focus)

Goal: produce a prioritized audit against the main paths attackers use to steal database information.

## Priority order

1. **Network** — Is the DB public? → follow **secure-db-network**
2. **Secrets** — Credentials in git/client? → **secure-secrets**
3. **App access** — SQLi, IDOR, auth gaps? → **secure-app-queries**
4. **HTTP edge** — TLS, rate limits, CORS, headers? → **secure-api-hardening**
5. **At rest** — Encryption, minimization, backups? → **secure-data-at-rest**

## Mandatory yes/no questions

Answer with evidence (file, config, or “unknown—needs runtime check”):

1. Can an arbitrary host open the DB port?  
2. Is a DB password or `DATABASE_URL` in the repo or frontend bundle?  
3. Is any SQL built by concatenating user input?  
4. Can user A read user B’s record by changing an id?  
5. Do production errors return SQL or stack traces?  
6. Are backups private and encrypted?

Any **yes** on 1–5 (or **no** on 6 for private/encrypted) is a high-priority finding.

## Process

1. Detect stack (framework, ORM, host).
2. Scan repo for ports, secrets, raw SQL, authz patterns.
3. Run through the five skill checklists; cite paths.
4. Rank findings: **Critical / High / Medium / Low**.
5. Give a short remediation plan (ordered, concrete).

## Rules

- Defensive guidance only; do not provide exploitation steps.
- Redact secrets; never echo live credentials.
- Prefer small patches over vague advice.

## Output format

```markdown
# Security audit — DB data protection

## Summary
One paragraph.

## Critical / High
| Finding | Evidence | Fix |

## Medium / Low
…

## Remediation order
1. …
2. …

## Residual risks / unknowns
…
```
