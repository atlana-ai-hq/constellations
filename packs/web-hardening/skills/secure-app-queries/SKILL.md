---
name: secure-app-queries
description: >-
  Prevent data theft through the application layer: SQL injection, auth bypass,
  IDOR, verbose errors, and exposed admin/debug surfaces. Use when reviewing
  API routes, queries, authorization, or when the user asks how attackers read
  the DB via the app.
---

# Secure app queries and access control

Goal: even with a private DB, the **app** must not become a proxy that dumps data.

## Checklist

1. **SQL injection**
   - Use parameterized queries or an ORM bind API only.
   - Never concatenate request params into SQL strings.
   - Avoid unsafe raw SQL helpers unless parameters are bound.

2. **Authentication**
   - Every sensitive route verifies session/JWT **on the server**.
   - Do not trust client-only flags (`isAdmin: true` from the body).

3. **Authorization / IDOR**
   - For every read/write: “Does *this* user own or may access *this* row?”
   - Scope queries with `user_id` / tenant id from the verified session—not from client-supplied ids alone.
   - Object-level checks on GET-by-id, list, update, delete, export.

4. **Admin and debug**
   - Admin UI behind strong auth (+ 2FA if possible); do not advertise publicly.
   - Debug endpoints, swagger with write ops, and `rails console`-style remote tools off in production.

5. **Error responses**
   - Production: generic 5xx messages.
   - Never return SQL text, connection strings, stack traces, or table names to clients.

6. **Static and backup files**
   - No `.env`, DB dumps, or backups under the web root or public bucket.

## Agent actions

1. Review handlers for string-built SQL and missing authz.
2. Trace one sensitive resource (e.g. `/api/users/:id`) for IDOR.
3. Propose concrete patches (parameterize, add ownership clause).
4. Prefer minimal, testable changes.

## Output format

```markdown
## Access-control findings
| Location | Issue | Severity | Fix |

## Priority patches
1. …
```
