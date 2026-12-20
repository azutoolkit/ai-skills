---
name: azu-production-ops
description: Harden, deploy, scale, and monitor production Azu Toolkit applications across Docker, Fly.io, and Kubernetes. Use when configuring Azu::Configuration#check_boot, secret files (*_FILE), CQL AsyncEngine and Redis pool sizing, distributed leader election, graceful shutdown ordering, Prometheus metrics, or running azu doctor/connect/joobq CLI diagnostics.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.1.0"
---

# Azu Production Operations, Deployment & Observability (`azu-production-ops`)

## Overview

Use this skill to harden, containerize, deploy, scale, and operate **Azu Toolkit** services (`Azu`, `CQL`, `Session`, `JoobQ`, `JoobQPro`, and `Authly`) in production.

---

## 1. Fail-Fast Production Boot Validation (`check_boot`)

Never allow a production process to start with missing secrets, default dev keys, or un-reachable data stores. Validate configuration before binding HTTP sockets or starting worker fibers:

1. **Secrets via Environment or `*_FILE` (0600 permissions)**:
   - Support reading secrets from mounted files (`SESSION_SECRET_FILE`, `AUTHLY_SECRET_KEY_FILE`, `DATABASE_URL_FILE`, `REDIS_URL_FILE`) for Docker Swarm / Kubernetes Secrets / systemd credentials.
   - Verify file permissions are `0600` (or `0400`) in production and reject world-readable secret files.
2. **Mandatory Production Flags**:
   - `Session.config.secure = true`, `http_only = true`
   - `Authly.config.enforce_pkce = true`, `enforce_s256 = true`, `rotate_refresh_tokens = true`
   - `CQL::MigratorConfig.new(auto_sync: false)` (never auto-mutate production schemas on boot)

---

## 2. Coordinated Graceful Shutdown Ordering

When receiving `SIGTERM` or `SIGINT` during rolling deploys, drain components in strict dependency order so no in-flight HTTP requests, workflow continuations, or database transactions are dropped:

```crystal
# config/initializers/shutdown.cr
Process.on_terminate do |signal|
  Log.info { "Received #{signal}, starting coordinated graceful shutdown..." }

  # 1. Stop accepting new HTTP connections and drain in-flight requests
  Azu.server.try(&.close)

  # 2. Stop JoobQPro FIRST (flushes workflow continuations, outbox relays, and leader leases)
  {% if @top_level.has_constant?("JoobQPro") %}
    JoobQPro.shutdown
  {% end %}

  # 3. Drain JoobQ base queues and return unfinished jobs to Redis
  JoobQ.shutdown

  # 4. Flush CQL AsyncEngine write buffers and close DB pools
  AppDB.close

  Log.info { "Graceful shutdown complete." }
  exit(0)
end
```

---

## 3. Connection Pool & Worker Sizing Formula

Avoid connection starvation by matching your PostgreSQL (`CQL`) and Redis (`JoobQ` / `Session`) pool sizes to your fiber concurrency:

- **Redis Pool Size (`REDIS_POOL_SIZE`)**:
  $$\text{Pool Size} \ge \left(\sum \text{JoobQ Queue Workers}\right) + \text{Scheduler Fibers} + \text{HTTP Concurrency Headroom (10..20)}$$
- **PostgreSQL Pool Size (`DB_POOL_SIZE`)**:
  - Keep `checkout_timeout` (`5.seconds`), `max_idle_pool_size`, and PgBouncer transaction pooling aligned with total replica count so $\text{Replicas} \times \text{DB\_POOL\_SIZE} < \text{PostgreSQL }\texttt{max\_connections}$.

---

## 4. Distributed Leader Election for Singleton Loops

In multi-replica deployments, background loops like Outbox Relays, Retention Pruners, or Quota Reconcilers must use a **Redis Leader Lease (`SET key node_id NX PX ttl`)** renewed via a compare-and-expire Lua script so only one replica executes singleton sweeps at a time.

---

## 5. Live Diagnostics with `azu` CLI

```bash
# Validate environment, shards, DB connectivity, and configuration (one JSON document)
azu doctor --json

# Queue depths, workers and dead letters, as data
azu jobs:status --json
azu jobs:dlq --json
```

For a person at a terminal, `azu connect --ssh monitor@production --snapshot /run/azu/monitor.json` is a read-only
production HUD over SSH and `azu joobq` the queue, workflow and dead-letter dashboard. Both need an interactive
terminal: do not start them from a script or an agent.

---

## References

- **[references/deployment-and-ops-checklists.md](references/deployment-and-ops-checklists.md)** — Multi-stage production `Dockerfile` (static/musl or slim Debian with BuildKit secrets), `check_boot` secret loader, Redis Lua leader-lease coordinator, `/healthz` + `/readyz` + `/metrics` endpoints, and Fly.io / Kubernetes manifests.
