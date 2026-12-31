---
name: secure-data-at-rest
description: >-
  Limit damage if the database or backups are accessed: encryption at rest,
  field-level encryption, data minimization, monitoring, and safe backups.
  Use when the user asks about stolen DB dumps, encrypting PII, or backup
  security.
---

# Secure data at rest and recovery

Goal: a stolen disk, dump, or backup should not yield plaintext secrets or full PII for free.

## Checklist

1. **Encryption at rest**
   - Enable provider-managed disk/DB encryption (RDS, Cloud SQL, etc.).
   - Prefer customer-managed keys when policy requires.

2. **Field-level protection**
   - Encrypt or hash highly sensitive fields (tokens, government ids) before store.
   - Passwords: strong one-way hash (e.g. Argon2/bcrypt)—never encrypt-only, never plaintext.

3. **Data minimization**
   - Do not store what you do not need (full card numbers, raw government docs, etc.).
   - Prefer tokens / last-four / external vaults (e.g. Stripe) over local PAN storage.

4. **Backups**
   - Backups encrypted and in private storage.
   - Access logged and restricted to ops roles.
   - Test restore periodically; do not leave dumps on app servers or public buckets.

5. **Monitoring**
   - Alert on bulk exports, sudden query volume spikes, new admin users, failed login storms.
   - Retain audit logs outside the primary DB when possible.

6. **Breach readiness**
   - Know what PII you hold and notification obligations.
   - Document rotation steps for DB credentials and API keys.

## Agent actions

1. Identify sensitive columns and whether they are hashed/encrypted.
2. Review backup scripts and storage ACLs in the repo.
3. Recommend minimization and encryption—without inventing non-existent compliance claims.

## Output format

```markdown
## Sensitive data map
| Field | Storage | Recommendation |

## Backup & monitoring gaps
…
```
