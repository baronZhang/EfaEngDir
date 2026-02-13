---
name: efa-db
description: Access EFA PostgreSQL databases (DEV/SIT/UAT) via Docker. Supports Read-Only and Admin modes.
---

## Capabilities
Access and manage remote EFA PostgreSQL databases using Docker containers. This ensures client-server version compatibility (PostgreSQL 16.11).

## Environments

| Environment | Database Name | Server IP | Port |
|:---:|:---:|:---:|:---:|
| **DEV** | `efa_dev_db` | `111.229.142.51` | 5432 |
| **SIT** | `efa_sit_db` | `111.229.142.51` | 5432 |
| **UAT** | `efa_uat_db` | `111.229.142.51` | 5432 |

## Roles & Credentials

### 1. Read-Only Admin (Safe)
*Use this for querying data, checking schemas, and listing tables.*
- **User**: `ReadOnlyAdminEfa0201`
- **Password**: `12345678zWD..`

### 2. Read-Write Admin (Caution)
*Use this ONLY for migrations, updates, and data fixes.*
- **User**: `myuser`
- **Password**: `12345678zWD..`

---

## Critical Rules
1. **Default to Read-Only**: Always use the `ReadOnlyAdminEfa0201` user for information gathering.
2. **Approval Required for Writes**: Before running ANY command that modifies data (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`) using the `myuser` account, you **MUST** explicitly ask the user for approval.
   > "I am about to run a modification on [ENV]. command: [COMMAND]. Do you approve?"
3. **Use Docker**: Always use `postgres:16-alpine` to avoid version mismatch errors.

---

## Common Commands

### Run SQL Query
```bash
# Template
docker run --rm -e PGPASSWORD='<PASSWORD>' postgres:16-alpine \
  psql -h 111.229.142.51 -U <USER> -d <DB_NAME> -c "<SQL>"

# Example: List tables in DEV (Read-Only)
docker run --rm -e PGPASSWORD='12345678zWD..' postgres:16-alpine \
  psql -h 111.229.142.51 -U ReadOnlyAdminEfa0201 -d efa_dev_db \
  -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';"
```

### Interactive Shell
```bash
docker run -it --rm -e PGPASSWORD='<PASSWORD>' postgres:16-alpine \
  psql -h 111.229.142.51 -U <USER> -d <DB_NAME>
```

### Database Dump (Backup)
```bash
docker run --rm -e PGPASSWORD='<PASSWORD>' postgres:16-alpine \
  pg_dump -h 111.229.142.51 -U <USER> <DB_NAME> > backup.sql
```

### Copy Database (Pipe)
```bash
# Copy from Source (e.g., go_efa_zero) to Target (e.g., efa_dev_db)
docker run --rm -e PGPASSWORD='<PASSWORD>' postgres:16-alpine \
  pg_dump -h 111.229.142.51 -U <USER> <SOURCE_DB> | \
docker run -i --rm -e PGPASSWORD='<PASSWORD>' postgres:16-alpine \
  psql -h 111.229.142.51 -U <USER> <TARGET_DB>
```
