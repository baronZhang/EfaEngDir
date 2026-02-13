---
name: efa-etcd
description: Access EFA Etcd environments (DEV/SIT/UAT) using Docker. Supports Read-Only and Admin modes.
compatibility: opencode
---

# EFA Etcd Access Skill

This skill provides instructions for accessing the EFA Etcd cluster using Docker.
It supports two modes: **Read-Only** and **Admin (Write)**.

## Environments

| Environment | Server IP | Port | Protocol | Container Image | Certificates Path |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **DEV** | `111.229.142.51` | 2379 | HTTPS (TLS) | `quay.io/coreos/etcd:v3.5.11` | `/Users/zwdm1/Documents/wd_ws/engforall/wd-go-all/infrastructures/wd-infrastructures-yml/docker-compose-efa/etcd/certs` |
| **SIT** | `111.229.142.51` | 2379 | HTTPS (TLS) | `quay.io/coreos/etcd:v3.5.11` | `/Users/zwdm1/Documents/wd_ws/engforall/wd-go-all/infrastructures/wd-infrastructures-yml/docker-compose-efa/etcd/certs` |
| **UAT** | `111.229.142.51` | 2379 | HTTPS (TLS) | `quay.io/coreos/etcd:v3.5.11` | `/Users/zwdm1/Documents/wd_ws/engforall/wd-go-all/infrastructures/wd-infrastructures-yml/docker-compose-efa/etcd/certs` |

## Roles & Credentials

### 1. Read-Only Admin (Default)
*Use this for ALL read operations (`get`, `member list`, `endpoint status`, etc.).*
- **User**: `ReadOnlyAdminEfa0201`
- **Password**: `12345678zWD..`

### 2. Admin / Write (Restricted)
*Use ONLY for modification operations (`put`, `del`, `user add`, etc.).*
- **User**: `root`
- **Password**: `12345678zWD..`
- **Constraint**: You **MUST** ask for user confirmation before executing any write command.

## Critical Rules
1. **Default to Read-Only**: Always use the `ReadOnlyAdminEfa0201` user unless explicitly performing a write operation.
2. **Approval Required for Writes**: Before running ANY command that modifies data, you **MUST** explicitly ask the user for approval.
3. **Use Ephemeral Containers**: Always use `docker run --rm` to execute commands.

## Command Templates

### Read-Only Command (Safe)
```bash
docker run --rm -i \
  -v <CERTS_PATH>:/certs \
  <IMAGE> \
  etcdctl \
  --endpoints=https://<SERVER_IP>:<PORT> \
  --cacert=/certs/ca.pem \
  --cert=/certs/client.pem \
  --key=/certs/client-key.pem \
  --user='ReadOnlyAdminEfa0201:12345678zWD..' \
  <COMMAND>
```

### Write Command (Requires Confirmation)
**WARNING**: Ask the user for permission before running this.

```bash
docker run --rm -i \
  -v <CERTS_PATH>:/certs \
  <IMAGE> \
  etcdctl \
  --endpoints=https://<SERVER_IP>:<PORT> \
  --cacert=/certs/ca.pem \
  --cert=/certs/client.pem \
  --key=/certs/client-key.pem \
  --user='root:12345678zWD..' \
  <COMMAND>
```

## Examples

**List Members (DEV):**
```bash
docker run --rm -i \
  -v /Users/zwdm1/Documents/wd_ws/engforall/wd-go-all/infrastructures/wd-infrastructures-yml/docker-compose-efa/etcd/certs:/certs \
  quay.io/coreos/etcd:v3.5.11 \
  etcdctl \
  --endpoints=https://111.229.142.51:2379 \
  --cacert=/certs/ca.pem \
  --cert=/certs/client.pem \
  --key=/certs/client-key.pem \
  --user='ReadOnlyAdminEfa0201:12345678zWD..' \
  member list -w table
```
