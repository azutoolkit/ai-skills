# Azu Testing Harnesses, Golden Contracts, Production Hardening & Deployment

## Skill: `azu-testing-and-verification`

---
name: azu-testing-and-verification
description: Write fast socket-free Azu HTTP and WebSocket specs, golden OpenAPI contract snapshot tests, CQL database and Redis JoobQ integration specs, and zero-allocation memory benchmarks. Use when testing Azu endpoints, mocking time with Azu::Clock::Fake, testing CSRF flows, verifying JoobQ workflows, or running pre-commit verification.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.1.0"
---

# Azu Testing, Golden Contracts & Verification (`azu-testing-and-verification`)

## Overview

Use this skill to write deterministic, high-speed specs and run automated verification suites across **Azu**, **CQL**, **Session**, **JoobQ**, and **Authly** applications.

---

## 1. Socket-Free HTTP & CSRF Testing (`Azu::Testing::Client`)

Never bind real TCP ports for unit or endpoint contract specs. Use `Azu::Testing::Client` to dispatch `HTTP::Request` directly through your middleware pipeline and router in memory:

```crystal
require "../spec_helper"

describe Api::V1::CreateProjectEndpoint do
  it "creates a project with valid CSRF and bearer/session auth" do
    client = Azu::Testing::Client.new
    client.with_csrf # Automatically primes CSRF cookie + X-CSRF-Token / X-Requested-With headers

    response = client.post(
      "/api/v1/projects",
      headers: {"Authorization" => "Bearer #{test_jwt(scopes: ["projects:write"])}"},
      json: {"name" => "Payments Core", "environment" => "production"}
    )

    response.status_code.should eq(201)
    body = JSON.parse(response.body)
    body["name"].as_s.should eq("Payments Core")
  end
end
```

---

## 2. Deterministic Time Travel (`Azu::Clock::Fake`)

Never use `sleep` in specs to test token expiry, rate limit windows, or session TTLs. Inject `Azu::Clock::Fake`:

```crystal
it "expires short-lived challenge tokens after 120 seconds" do
  clock = Azu::Clock::Fake.new(Time.utc(2026, 11, 3, 12, 0, 0))
  Azu.config.clock = clock

  challenge = Authly.issue_challenge(client_id: "cli", user_id: "42", ttl: 120.seconds)

  clock.advance(121.seconds)

  expect_raises(Authly::Error, /expired/i) do
    Authly.verify_challenge(challenge.id, signature)
  end
end
```

---

## 3. Golden OpenAPI & Route Table Snapshot Specs

Prevent accidental breaking changes to your API or route table by asserting against a version-controlled golden snapshot (`spec/fixtures/openapi.v1.golden.json`):

- When `UPDATE_GOLDEN=1` is set in the environment, regenerate the golden file.
- In normal CI runs (`crystal spec`), fail with a clear diff if any endpoint path, method, request schema, or response schema drifted without updating the golden contract.

---

## 4. Isolated CQL & Redis (`JOOBQ_ENV=test`) Spec Harnesses

1. **CQL Database Isolation**:
   - Set `auto_sync: false` in test and run explicit `migrator.up` before the spec suite starts.
   - Wrap each spec in a rollback transaction or truncate mutable tables in `Spec.before_each`.
2. **Redis & JoobQ Isolation**:
   - Point `REDIS_URL` to a dedicated test database index (e.g., `redis://localhost:6379/15`) and set `JOOBQ_ENV=test`.
   - Flush only the test Redis DB (`redis.flushdb`) in `Spec.before_each` and stop worker fibers cleanly in `Spec.after_each`.

---

## 5. Automated Pre-Commit & CI Verification Script

In an Azu project, `azu verify --json` is the check an agent finishes with (azu CLI with `azu verify`): it runs
`crystal tool format --check src spec`, a type check of the first `shard.yml` target, Ameba when `lib/ameba` is
installed, and the specs under `CRYSTAL_ENV=test`, and stops at the first failure. Its one JSON document has
`ok`, `exit_code` and `failed_step`; the failing step carries the files to format, the compiler's diagnostics
(`error` is the root cause), the lint issues or the failing examples. `azu test --json` is the specs alone.

```bash
azu verify --json
azu verify --skip lint --json
```

For a repository with more than the Crystal app (migrations against a database, a Nuxt/SPA), run the bundled `scripts/verify_azu_project.sh` script to verify formatting, Ameba static analysis, database migrations, Crystal specs, and UI tests in one command:

```bash
bash skills/azu-testing-and-verification/scripts/verify_azu_project.sh
```

---

## References

- **[references/testing-harness-recipes.md](references/testing-harness-recipes.md)** — Complete code recipes for `spec/spec_helper.cr`, `Azu::Testing::Client`, WebSocket & Spark component specs, Golden OpenAPI contract tests, and `Benchmark.memory` zero-allocation assertions.
- **[scripts/verify_azu_project.sh](scripts/verify_azu_project.sh)** — All-in-one verification script for Crystal + Azu + Nuxt/SPA repositories.


### Reference (azu-testing-and-verification/testing-harness-recipes.md)

# Azu Testing Harnesses, Golden Contract Specs & Memory Benchmarks Reference

## 1. Complete `spec/spec_helper.cr` Template

```crystal
ENV["CRYSTAL_ENV"] = "test"
ENV["AZU_ENV"]     = "test"
ENV["JOOBQ_ENV"]   = "test"
ENV["SESSION_SECRET"] ||= "test-session-secret-at-least-32-bytes-long!!"
ENV["AUTHLY_SECRET_KEY"] ||= "test-authly-secret-at-least-32-bytes-long!!"

require "spec"
require "../src/app"

# Ensure migrations are up to date once before running specs
Spec.before_suite do
  migrator = CQL::Migrator.new(AppDB, CQL::MigratorConfig.new(auto_sync: false))
  migrator.up
end

Spec.before_each do
  # Reset fake clock and flush isolated test Redis DB (db 15)
  Azu.config.clock = Azu::Clock::System.new
  TestRedis.flushdb
end
```

---

## 2. Golden OpenAPI 3.1 Contract Spec (`spec/contracts/openapi_golden_spec.cr`)

```crystal
require "../spec_helper"

GOLDEN_OPENAPI_PATH = "spec/fixtures/openapi.v1.golden.json"

describe "OpenAPI 3.1 Contract Snapshot" do
  it "matches the committed golden OpenAPI specification" do
    current_json = JSON.parse(Azu::OpenAPI.generate.to_json).to_pretty_json

    if ENV["UPDATE_GOLDEN"]? == "1"
      Dir.mkdir_p(File.dirname(GOLDEN_OPENAPI_PATH))
      File.write(GOLDEN_OPENAPI_PATH, current_json + "\n")
    end

    File.exists?(GOLDEN_OPENAPI_PATH).should be_true,
      "Missing #{GOLDEN_OPENAPI_PATH}. Run `UPDATE_GOLDEN=1 crystal spec` to generate it."

    expected_json = File.read(GOLDEN_OPENAPI_PATH).strip
    current_json.strip.should eq(expected_json)
  end
end
```

---

## 3. Testing `Azu::Spark::Component` Stateful Events Without a Browser

```crystal
require "../spec_helper"

describe TaskBoardComponent do
  it "filters tasks when set_filter event is dispatched" do
    Task.create!(title: "Open Task", status: "open")
    Task.create!(title: "Done Task", status: "done")

    component = TaskBoardComponent.new
    component.mount(nil)
    component.tasks.size.should eq(2)

    component.on_event("set_filter", {"filter" => JSON::Any.new("done")})
    component.filter.should eq("done")
    component.tasks.size.should eq(1)
    component.tasks.first.title.should eq("Done Task")
    component.content.should contain("Done Task")
    component.content.should_not contain("Open Task")
  end
end
```

---

## 4. Zero-Allocation Hot-Path Verification (`Benchmark.memory`)

Use `Benchmark.memory` in performance specs to ensure router dispatch and middleware hot paths do not regress on heap allocations:

```crystal
require "benchmark"
require "../spec_helper"

describe "Router hot-path allocations" do
  it "allocates under 4 KB per healthcheck dispatch" do
    client = Azu::Testing::Client.new
    # Warm up
    client.get("/healthz")

    bytes_allocated = Benchmark.memory do
      client.get("/healthz")
    end

    bytes_allocated.should be < 4096
  end
end
```


## Skill: `azu-production-ops`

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


### Reference (azu-production-ops/deployment-and-ops-checklists.md)

# Production Boot Hardening, Dockerfiles, Leader Leases & Observability Reference

## 1. Secure Secret File Loader & `check_boot!`

```crystal
module BootGuard
  # Reads ENV["KEY"] or reads file at ENV["KEY_FILE"] after verifying 0600/0400 permissions
  def self.read_secret!(env_key : String, min_bytes : Int32 = 32) : String
    value = if file_path = ENV["#{env_key}_FILE"]?
              info = File.info(file_path)
              mode = info.permissions.value & 0o077
              if mode != 0
                raise "SECURITY ERROR: Secret file #{file_path} (#{env_key}_FILE) has insecure permissions #{info.permissions}. Must be 0600 or 0400."
              end
              File.read(file_path).strip
            else
              ENV[env_key]?.try(&.strip) || raise "BOOT ERROR: Missing required secret #{env_key} (or #{env_key}_FILE)"
            end

    if value.bytesize < min_bytes
      raise "SECURITY ERROR: Secret #{env_key} must be at least #{min_bytes} bytes (got #{value.bytesize})"
    end
    value
  end

  def self.check_boot!
    return unless ENV["AZU_ENV"]? == "production" || ENV["CRYSTAL_ENV"]? == "production"

    read_secret!("SESSION_SECRET", min_bytes: 32)
    read_secret!("AUTHLY_SECRET_KEY", min_bytes: 32)

    if Session.config.secure == false
      raise "SECURITY ERROR: Session.config.secure must be true in production"
    end
  end
end
```

---

## 2. Distributed Redis Leader Lease (Compare-and-Renew / Release Lua Scripts)

```crystal
class RedisLeaderLease
  RENEW_LUA = <<-LUA
    if redis.call("get", KEYS[1]) == ARGV[1] then
      return redis.call("pexpire", KEYS[1], ARGV[2])
    else
      return 0
    end
  LUA

  RELEASE_LUA = <<-LUA
    if redis.call("get", KEYS[1]) == ARGV[1] then
      return redis.call("del", KEYS[1])
    else
      return 0
    end
  LUA

  getter node_id : String

  def initialize(@redis : Redis::PooledClient, @lease_key : String, @ttl : Time::Span = 15.seconds)
    @node_id = "#{System.hostname}:#{Process.pid}:#{Random::Secure.hex(6)}"
  end

  def acquire_or_renew? : Bool
    ttl_ms = @ttl.total_milliseconds.to_i64
    acquired = @redis. set(@lease_key, @node_id, nx: true, px: ttl_ms)
    return true if acquired == "OK"

    renewed = @redis.eval(RENEW_LUA, keys: [@lease_key], argv: [@node_id, ttl_ms.to_s])
    renewed.to_s == "1"
  end

  def release : Nil
    @redis.eval(RELEASE_LUA, keys: [@lease_key], argv: [@node_id])
  rescue
    nil
  end
end
```

---

## 3. Multi-Stage Production `Dockerfile` (Crystal `--release` + Non-Root Runtime)

```dockerfile
# syntax=docker/dockerfile:1.7
FROM crystallang/crystal:1.14.0-alpine AS builder

RUN apk add --no-cache \
    build-base \
    openssl-dev \
    openssl-libs-static \
    zlib-dev \
    zlib-static \
    pcre2-dev \
    pcre2-static \
    libevent-dev \
    libevent-static \
     pq-dev \
    sqlite-dev \
    sqlite-static \
    yaml-dev \
    yaml-static \
    git

WORKDIR /build

COPY shard.yml shard.lock ./
RUN shards install --production

COPY src ./src
COPY config ./config

RUN crystal build src/server.cr \
    -o /build/bin/server \
    --release \
    --no-debug \
    --static

FROM alpine:3.20 AS runtime

RUN apk add --no-cache ca-certificates tzdata curl \
    && adduser -D -u 10001 azuuser

WORKDIR /app
COPY --from=builder /build/bin/server /app/bin/server
COPY public ./public

USER azuuser
EXPOSE 4000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD ["curl", "-fsS", "http://127.0.0.1:4000/healthz"]

ENTRYPOINT ["/app/bin/server"]
```

---

## 4. Liveness (`/healthz`), Readiness (`/readyz`) & Prometheus (`/metrics`)

- **`GET /healthz` (`public!`, `csrf_exempt!`)**: Lightweight process liveness check (`200 OK` `{"status":"ok"}`). Does not query external dependencies so transient DB spikes do not trigger container restart loops.
- **`GET /readyz` (`public!`, `csrf_exempt!`)**: Verifies PostgreSQL (`SELECT 1`), Redis (`PING`), and migration readiness before load balancers route traffic to the replica.
- **`GET /metrics`**: Exposes Prometheus text format (`azu_http_requests_total`, `azu_http_request_duration_seconds`, `joobq_queue_latency_seconds`, `joobq_dlq_size`, `cql_pool_checked_out_connections`). Protect with internal network CIDR or bearer scrape token.

