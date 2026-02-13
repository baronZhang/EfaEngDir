---
name: efa-redis
description: Access and manage EFA Redis environments (DEV/SIT/UAT) using Docker CLI. Handles connection details, authentication, and safety protocols for read/write operations.
compatibility: opencode
metadata:
  category: database
  env: docker
  type: procedure
---

## Capabilities
Access and manage remote EFA Redis databases using Docker containers (via `redis-stack-server` or `redis` image). Supports Read-Only and Admin modes across multiple environments.

## Environments

| Environment | Mode | Host | Port | Notes |
|:---:|:---:|:---:|:---:|:---:|
| **DEV** | Read/Write | `111.229.142.51` | 6379 | Current Master |
| **SIT** | Read | `111.229.142.51` | 6379 | Shared with DEV |
| **SIT** | Write | `111.229.142.51` | 6379 | *Planned: 111.229.142.52* |
| **UAT** | Read | `111.229.142.51` | 6379 | Shared with DEV |
| **UAT** | Write | `111.229.142.51` | 6379 | *Planned: 111.229.142.53* |

## Roles & Credentials

### 1. Read-Only Admin (Safe)
*Use this for querying data (`GET`, `KEYS`, `INFO`, `SCAN`), checking TTLs, and debugging.*
- **User**: `ReadOnlyAdminEfa0201`
- **Password**: `12345678z.`
- **Permissions**: Read-only access, Server Info. No config changes.

### 2. Admin/Write (Caution)
*Use this ONLY for modifications (`SET`, `DEL`, `FLUSHDB`) and configuration.*
- **User**: `default` (or omit user flag)
- **Password**: `12345678z.`
- **Permissions**: Full Admin.

---

## Critical Rules
1. **Default to Read-Only**: ALWAYS use the `ReadOnlyAdminEfa0201` user for information gathering and safe queries.
2. **Approval Required for Writes**: Before running ANY command that modifies data or config (`SET`, `DEL`, `FLUSH`, `CONFIG`, `HSET`) using the Admin account, you **MUST** explicitly ask the user for approval.
   > "I am about to run a modification on [ENV]. Command: [COMMAND]. Do you approve?"
3. **Connection Method**: Use local `redis` container via `docker exec` if available, otherwise fallback to ephemeral `docker run`.

---

## Common Commands

### 1. Read-Only Query (Docker Exec - Preferred)
*Use when local `redis` container is running.*
```bash
# Template: [ENV] Read-Only
docker exec redis redis-cli -h <HOST> -p 6379 --user ReadOnlyAdminEfa0201 -a "12345678z." <COMMAND>

# Example: Get key in DEV
docker exec redis redis-cli -h 111.229.142.51 -p 6379 --user ReadOnlyAdminEfa0201 -a "12345678z." GET my_key
```

### 2. Read-Only Query (Docker Run - Fallback)
*Use when no local container exists.*
```bash
docker run --rm redis redis-cli -h <HOST> -p 6379 --user ReadOnlyAdminEfa0201 -a "12345678z." <COMMAND>
```

### 3. Admin/Write Command (Interactive)
*Requires user approval first.*
```bash
# Template: [ENV] Write
docker exec redis redis-cli -h <HOST> -p 6379 -a "12345678z." <COMMAND>
```
