---
name: secure-secrets
description: >-
  Protect database passwords, API keys, and other secrets for web apps. Use when
  reviewing .env handling, CI secrets, least-privilege DB users, credential
  rotation, or when the user asks how to keep secrets out of git and the client.
---

# Secure secrets and credentials

Goal: secrets never ship in git or the browser; DB users have the minimum rights needed.

## Checklist

1. **Storage**
   - Secrets live in environment variables or a secret manager (Vault, AWS Secrets Manager, GCP Secret Manager, Doppler, etc.).
   - **Never** commit `.env`, `credentials.json`, private keys, or connection strings.
   - Ensure `.env` is in `.gitignore`; add `.env.example` with placeholders only.

2. **Client vs server**
   - Anything prefixed for the browser (e.g. `NEXT_PUBLIC_`, `VITE_`) is public—**no DB URLs or private keys**.
   - DB credentials only on the server / backend process.

3. **Least-privilege DB role**
   - App role: `SELECT` / `INSERT` / `UPDATE` / `DELETE` only on required schemas/tables.
   - Not superuser; no `CREATE USER`, no access to other databases.
   - Separate roles for migrations (DDL) vs runtime (DML) when practical.

4. **Environments**
   - Distinct credentials for local / staging / production.
   - Staging must not reuse production passwords.

5. **Rotation**
   - Rotate after any leak or public exposure of `.env`.
   - Prefer short-lived credentials where the platform supports them.

## Agent actions

1. Scan for committed secrets (`DATABASE_URL`, `password=`, private keys).
2. Flag public env vars that contain sensitive values.
3. Suggest `.gitignore`, secret manager wiring, and a restricted DB user grant list.
4. Do not print real secrets back in chat; redact.

## Output format

```markdown
## Secret findings
- path / pattern / severity

## DB user grants (recommended)
…

## Remediation steps
1. …
```
