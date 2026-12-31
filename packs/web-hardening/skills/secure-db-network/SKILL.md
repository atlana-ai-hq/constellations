---
name: secure-db-network
description: >-
  Harden database network exposure for web apps. Use when reviewing infra,
  Docker/Compose, cloud networking, or when the user asks to prevent public
  database access, close DB ports, or isolate Postgres/MySQL/Mongo from the
  internet.
---

# Secure database network

Goal: the database is **never** reachable from the public internet—only from app servers on a private network.

## Checklist

1. **No public DB ports**
   - Postgres `5432`, MySQL `3306`, Mongo `27017`, Redis `6379` must not be bound to `0.0.0.0` on a public IP.
   - Prefer bind to private interface or internal Docker/K8s network only.

2. **Private connectivity**
   - App → DB over VPC / private subnet / Docker bridge / Compose internal network.
   - Managed DB: disable public endpoint; use private IP or private link (RDS, Cloud SQL, Neon private, etc.).

3. **Firewall / security groups**
   - Ingress to DB: **only** from app security group, bastion, or known private CIDRs.
   - Deny `0.0.0.0/0` (and `::/0`) on DB ports.

4. **No accidental exposure**
   - Review `docker-compose.yml` `ports:` mappings (host publish = exposure risk).
   - Review Kubernetes `Service` type `LoadBalancer`/`NodePort` on DB pods.
   - Review cloud “allow all” firewall rules created for debugging.

5. **Admin access**
   - Prefer VPN, SSM/Session Manager, or SSH tunnel—not a publicly open DB port.
   - Rotate any credential that was used while the DB was briefly public.

## Agent actions

When auditing a repo or config:

1. Search for DB port publishes, `0.0.0.0`, public `DATABASE_URL` hosts, and wide CIDRs.
2. List concrete findings with file paths.
3. Propose minimal diffs (Compose network, SG rules, remove public port).
4. Do **not** open the database to the world “for convenience.”

## Output format

```markdown
## DB network findings
- [ ] / [x] items…

## Risks
…

## Recommended changes
1. …
```
