---
name: session
description: >-
  Configure and manage type-safe encrypted sessions in Crystal with the session shard
  (Session::Base, Session.use_store, CookieStore, MemoryStore, RedisStore,
  ClusteredRedisStore, AES-256-CBC + HMAC-SHA256 encrypt-then-sign, PBKDF2 key
  derivation, client binding, circuit breaker, flash messages, and Azu SessionAdapter).
  Activate when working with user sessions, cookies, or session middleware.
metadata:
  short-description: Type-safe encrypted Cookie, Redis, and Clustered sessions
---

# Session Management (`azutoolkit/session`)

The `session` shard provides strongly-typed, fiber-isolated, encrypted (`AES-256-CBC`) and signed (`HMAC-SHA256`) session management across Cookie, Memory, Redis, and Clustered Redis (L1 in-memory LRU + Redis Pub/Sub invalidation) backends.

- **Stores, Clustering, Encryption, Resilience & Middleware Reference**: Read [references/stores-and-security.md](./references/stores-and-security.md).
- **Every documentation page**, generated from the repository's `docs/`: read [references/docs-index.md](./references/docs-index.md). Each entry links the page on https://azutoolkit.org/docs/ and names its `docs/` path, which is in `lib/session/docs/` of a project at the installed version.

---

## 1. Quick Setup & `Session.use_store` Rule

Because Crystal generics are invariant (`MemoryStore(UserSession)` cannot be assigned to `Store(Base)?`), **always call `Session.use_store(ConcreteStore(YourSessionClass))` before `Session.configure`**:

```crystal
require "session"

class UserSession < Session::Base
  property user_id : Int64?
  property email : String?
  property role : String = "viewer"
  property mfa_verified : Bool = false

  def authenticated? : Bool
    !user_id.nil?
  end
end

Session.use_store(Session::CookieStore(UserSession))

Session.configure do |config|
  config.secret = ENV["SESSION_SECRET"] # >= 32 bytes required in production/staging
  config.timeout = 1.hour
  config.session_key = "_app_session"
  config.store = Session::CookieStore(UserSession).new
end
```

---

## 2. Three Critical Session Guardrails

1. **Wrap Generic Session Handlers in a Concrete Class**:
   Putting `Session::SessionHandler(UserSession)` or `Session::AuthenticationHandler(UserSession)` directly into `HTTP::Server.build_middleware` crashes with `SIGTRAP` on the first request in Crystal. Wrap them in a concrete `HTTP::Handler` class:
   ```crystal
   class AppSessionHandler
     include HTTP::Handler
     def initialize(@inner = Session::SessionHandler(UserSession).new); end
     def call(context : HTTP::Server::Context) : Nil
       @inner.call(context)
     end
   end
   ```
2. **Pass `config: Session.config.cluster` to `ClusteredRedisStore.new`**:
   `Session::ClusteredRedisStore#initialize` defaults `config` to `ClusterConfig.new` (`enabled: false`). Always pass `config: Session.config.cluster` explicitly so the Redis Pub/Sub L1 cache invalidation fiber starts:
   ```crystal
   Session.use_store(Session::ClusteredRedisStore(UserSession))
   Session.configure do |config|
     config.cluster.enabled = true
     config.cluster.channel = "session:invalidation"
     config.store = Session::ClusteredRedisStore(UserSession).new(client: redis, config: config.cluster)
   end
   ```
3. **Cookie Size Limit (`4096` bytes)**:
   `CookieStore(T)` writes `_session` (ID) and `_session._data_` (encrypted payload) and raises `CookieSizeExceededException` over 4096 bytes. Store only compact identifiers (`user_id`, `role`, `mfa_verified`) in `CookieStore`, or use `RedisStore` / `ClusteredRedisStore` for larger session payloads.
