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
