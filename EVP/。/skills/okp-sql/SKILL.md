---
name: okp-sql
description: (全局配置) 专用于通过 Docker 容器访问 OKP 多环境 SQL Server 数据库 (SIT/UAT/Premain/Prod)。支持 Read-Only 和 Admin 双模式。
---

## Capabilities

通过 Docker 容器访问和管理 OKP SQL Server 数据库，确保客户端与服务器版本兼容性。支持只读查询和读写管理两种模式。

## Environments

| Environment | Database Name | Server IP | Port |
|:---:|:---:|:---:|:---:|
| **SIT** | `okp2` | `10.0.0.1` | 51502 |
| **UAT** | `okp` | `10.0.0.1` | 51508 |
| **Premain** | `okp_2_251025_2` | `10.0.0.1` | 51508 |
| **Prod** | `OKP_PRD` | `10.0.0.1` | 51569 |
| **Premain81** | `okp_pre_main_81` | `10.0.0.1` | 51508 |

## Roles & Credentials

### 1. Read-Only Admin (Safe)
*Use this for querying data, checking schemas (sp_help), and listing tables.*

| Environment | User | Password |
|:---|:---|:---|
| **SIT** | `ReadOnlyAdminOKP0201` | `Abcd1234567890` |
| **UAT** | `ReadOnlyAdminOKP0201` | `Abcd1234567890` |
| **Premain** | `ReadOnlyAdminOKP0201` | `Abcd1234567890` |
| **Prod** | `okp_pool_user` | `P@ssw0rd1234567890` |
| **Premain81** | `gien` | `w5q3rguyj9o8sNDH` |

### 2. Read-Write Admin (Caution)
*Use this ONLY for migrations, updates, and data fixes.*

| Environment | User | Password |
|:---|:---|:---|
| **SIT** | `gien` | `6FeAHpJcQ9D7ggEY` |
| **UAT** | `gien` | `w5q3rguyj9o8sNDH` |
| **Premain** | `gien` | `w5q3rguyj9o8sNDH` |
| **Prod** | `okp_pool_user` | `P@ssw0rd1234567890` |
| **Premain81** | `gien` | `w5q3rguyj9o8sNDH` |

> **Note**: Prod environment uses the same user `okp_pool_user` for both Read-Only and Read-Write operations, but writes require explicit approval.

---

## Critical Rules

1. **Default to Read-Only**: Always use the `ReadOnlyAdminOKP0201` user for information gathering.
2. **Default Environment**: If user doesn't specify environment, **default to UAT** and notify user.
3. **Approval Required for Writes**: Before running ANY command that modifies data (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `GRANT`, `REVOKE`) using the `gien` account, you **MUST** explicitly ask the user for approval.
   > "I am about to run a modification on [ENV]. command: [COMMAND]. Do you approve?"
4. **Use Docker**: Always use `mcr.microsoft.com/mssql-tools` to avoid version mismatch errors.

---

## Common Commands

### Run SQL Query

```bash
# Template
docker run --rm mcr.microsoft.com/mssql-tools \
/opt/mssql-tools/bin/sqlcmd -S "<SERVER_IP>,<PORT>" -U "<USER>" -P "<PASSWORD>" -d "<DB_NAME>" -C -y 0 -w 65535 -Q "<SQL>"

# Example: List tables in UAT (Read-Only)
docker run --rm mcr.microsoft.com/mssql-tools \
/opt/mssql-tools/bin/sqlcmd -S "10.0.0.1,51508" -U "ReadOnlyAdminOKP0201" -P "Abcd1234567890" -d "okp" -C -y 0 -w 65535 -Q "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'"
```

### Interactive Shell

```bash
docker run -it --rm mcr.microsoft.com/mssql-tools \
/opt/mssql-tools/bin/sqlcmd -S "<SERVER_IP>,<PORT>" -U "<USER>" -P "<PASSWORD>" -d "<DB_NAME>" -C
```

### View Table Structure (sp_help)

```bash
# Template: View table structure
docker run --rm mcr.microsoft.com/mssql-tools \
/opt/mssql-tools/bin/sqlcmd -S "<SERVER_IP>,<PORT>" -U "<USER>" -P "<PASSWORD>" -d "<DB_NAME>" -C -Q "sp_help 'TableName'"

# Example: View structure of 'Users' table in SIT
docker run --rm mcr.microsoft.com/mssql-tools \
/opt/mssql-tools/bin/sqlcmd -S "10.0.0.1,51502" -U "ReadOnlyAdminOKP0201" -P "Abcd1234567890" -d "okp2" -C -Q "sp_help 'Users'"
```

---

## Best Practices

1. **事务安全**: 对于复杂的更新，尽量在 SQL 语句中包含 `BEGIN TRAN` 和 `ROLLBACK` (如果是为了测试) 或确保逻辑原子性。
2. **备份**: 在执行破坏性 DDL (如 `DROP TABLE`) 前，建议先确认是否需要备份数据。
3. **特殊字符**: 密码或 SQL 中的特殊字符需在 Bash 中正确转义。

---

## Quick Reference

| Task | Role | Command Pattern |
|:---|:---|:---|
| Query Data | Read-Only | `sqlcmd -S "10.0.0.1,<PORT>" -U "ReadOnlyAdminOKP0201" ...` |
| Modify Data | Admin | `sqlcmd -S "10.0.0.1,<PORT>" -U "gien" ...` |
| Check Schema | Read-Only | `-Q "sp_help 'Tablename'"` |
| List Tables | Read-Only | `-Q "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES ..."` |

---

## Environment Flags Reference

- `-C`: Trust server certificate
- `-y 0`: Output variable length columns to their full size
- `-w 65535`: Maximum output width

> **Note**: `-y 0` 和 `-W` 参数是互斥的，不能同时使用。建议使用 `-y 0`。
