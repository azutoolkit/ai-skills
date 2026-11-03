# Authly OAuth 2.0 / OIDC / FAPI 2.0, Session Management & Multi-Tenancy

## Skill: `session`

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
- **Complete GitBook `.md` Sitemap & Live `?ask=` Querying**: Read [references/llms-sitemap.md](./references/llms-sitemap.md).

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


### Reference (session/llms-sitemap.md)

# Session

## Session

- [Introduction](https://azutopia.gitbook.io/session/getting-started/readme.md)
- [Installation](https://azutopia.gitbook.io/session/getting-started/installation.md)
- [Quick Start](https://azutopia.gitbook.io/session/getting-started/quick-start.md)
- [Basic Configuration](https://azutopia.gitbook.io/session/configuration/basic.md)
- [Security Settings](https://azutopia.gitbook.io/session/configuration/security.md)
- [Performance Settings](https://azutopia.gitbook.io/session/configuration/performance.md)
- [Overview](https://azutopia.gitbook.io/session/storage-backends/overview.md)
- [Cookie Store](https://azutopia.gitbook.io/session/storage-backends/cookie-store.md)
- [Memory Store](https://azutopia.gitbook.io/session/storage-backends/memory-store.md)
- [Redis Store](https://azutopia.gitbook.io/session/storage-backends/redis-store.md)
- [Clustered Redis Store](https://azutopia.gitbook.io/session/storage-backends/clustered-redis-store.md)
- [Overview](https://azutopia.gitbook.io/session/clustering/overview.md)
- [Configuration](https://azutopia.gitbook.io/session/clustering/configuration.md)
- [Local Cache](https://azutopia.gitbook.io/session/clustering/local-cache.md)
- [Multi-Node Setup](https://azutopia.gitbook.io/session/clustering/multi-node-setup.md)
- [Type-Safe Sessions](https://azutopia.gitbook.io/session/core-features/type-safe-sessions.md)
- [Flash Messages](https://azutopia.gitbook.io/session/core-features/flash-messages.md)
- [Session Lifecycle](https://azutopia.gitbook.io/session/core-features/session-lifecycle.md)
- [Encryption & Signing](https://azutopia.gitbook.io/session/security/encryption.md)
- [Key Derivation](https://azutopia.gitbook.io/session/security/key-derivation.md)
- [Client Binding](https://azutopia.gitbook.io/session/security/client-binding.md)
- [Circuit Breaker](https://azutopia.gitbook.io/session/resilience/circuit-breaker.md)
- [Retry Logic](https://azutopia.gitbook.io/session/resilience/retry-logic.md)
- [Error Handling](https://azutopia.gitbook.io/session/resilience/error-handling.md)
- [Metrics](https://azutopia.gitbook.io/session/observability/metrics.md)
- [Query Interface](https://azutopia.gitbook.io/session/observability/query-interface.md)
- [AZU Framework](https://azutopia.gitbook.io/session/integrations/azu-framework.md)
- [HTTP::Server](https://azutopia.gitbook.io/session/integrations/http-server.md)
- [Store API](https://azutopia.gitbook.io/session/api-reference/store.md)
- [Session API](https://azutopia.gitbook.io/session/api-reference/session.md)
- [Exceptions](https://azutopia.gitbook.io/session/api-reference/exceptions.md)


### Reference (session/stores-and-security.md)

# Session Storage Backends, Cryptography & Resilience Reference

## 1. Storage Backends (`Session::Store(T)`)

| Backend | Persistence | Key Features |
| :--- | :--- | :--- |
| `CookieStore(T)` | Client cookies (`_session` + `_session._data_`) | Encrypted + HMAC-SHA256 signed, 4096-byte max guard (`CookieSizeExceededException`) |
| `MemoryStore(T)` | Process memory (`Hash`) | Fast in-memory storage with `QueryableStore(T)` for specs and local development |
| `RedisStore(T)` | Redis `SETEX` (`session:<id>`) | Gzip `Compression` (`threshold: 256`), `CircuitBreaker`, exponential-backoff `Retry`, cursor-based `SCAN` (`QueryableStore(T)`), optional `encrypt_redis_data = true` |
| `ClusteredRedisStore(T)` | L1 in-memory LRU `LocalCache(T)` + L2 `RedisStore(T)` | Publishes session updates/deletions over Redis Pub/Sub (`ClusterCoordinator(T)`) so multi-node deployments evict stale L1 cache entries immediately |

---

## 2. Encryption, Signing & Client Binding

- **Encrypt-then-Sign (`Message::Encryptor` & `Message::Verifier`)**:
  - Encrypts payload with `AES-256-CBC` (random 16-byte IV appended to ciphertext).
  - Signs with `HMAC-SHA256` and verifies signature in constant time (`Crypto::Subtle.constant_time_compare`) before attempting decryption.
  - Supports PBKDF2-HMAC-SHA256 key derivation (`config.use_kdf = true`, configurable `kdf_iterations`).
  - Raises `Session::InsecureSecretException` at boot in `production`/`staging` if `SESSION_SECRET` is missing or shorter than 32 bytes.
- **Client Binding (`config.bind_to_ip`, `config.bind_to_user_agent`)**:
  Optionally binds sessions to client IP address and/or `User-Agent` fingerprint to detect session hijacking.

---

## 3. Fiber Isolation, Lifecycle & Azu Integration

- `Session::Store(T)` stores active sessions per fiber (`@current_sessions[Fiber.current]`) and cleans them up in `ensure`.
- Regenerate the session ID on privilege elevation (sign-in, MFA verification, role change) via `Session.session.regenerate_id` to prevent session fixation.
- When used with `Azu`, `Azu::SessionAdapter` bridges `Session.session` into templates, `Azu::Handler::CSRF`, and `Azu::Testing::Client`.


## Skill: `authly`

---
name: authly
description: >-
  Implement OAuth 2.0, OpenID Connect, FAPI 2.0 security (PKCE S256, PAR, JARM, mTLS,
  JWKS key rotation), cryptographic challenge-response (HMAC, Ed25519, RSA, ECDSA),
  Device Code flow (RFC 8628), Dynamic Client Registration (RFC 7591), social sign-in,
  and resource server protection with Authly. Activate when configuring Authly grants,
  custom stores, token verifiers, or mounting Authly in Azu.
metadata:
  short-description: Authly OAuth 2.0, OIDC, PKCE, PAR, JARM, mTLS, and JWKS
---

# Authly OAuth 2.0 & OpenID Connect Engine (`azutoolkit/authly`)

`Authly` (`lib/authly`) is a production OAuth 2.0, OpenID Connect (OIDC), and FAPI 2.0 authorization and resource server library for Crystal with first-class `Azu` integration (`config.auth.authly` and `router.mount_authly`).

- **Grants, Custom Store Interfaces (`AuthorizableClient`, `AuthorizableOwner`, `TokenStore`, `ChallengeStore`), FAPI & JWKS Reference**: Read [references/grants-stores-and-fapi.md](./references/grants-stores-and-fapi.md).
- **Complete GitBook `.md` Sitemap & Live `?ask=` Querying**: Read [references/llms-sitemap.md](./references/llms-sitemap.md).

---

## 1. Critical Authly Guardrails

1. **Custom `Authly::AuthorizableClient` Must Implement `allowed_grant_type?`**:
   `Authly::ResponseType`, `AuthorizationHandler`, and the grant strategies invoke `Authly.clients.allowed_grant_type?(client_id, grant_type)`, which is defined on `Authly::Clients` rather than as an `abstract def` on `AuthorizableClient`. Always implement `def allowed_grant_type?(client_id : String, grant_type : String) : Bool` on custom client stores:
   ```crystal
   class PostgresClientStore
     include Authly::AuthorizableClient

     def valid_redirect?(client_id : String, redirect_uri : String) : Bool; ...; end
     def authorized?(client_id : String, client_secret : String) : Bool; ...; end
     def allowed_scopes?(client_id : String, scopes : String) : Bool; ...; end
     def allowed_grant_type?(client_id : String, grant_type : String) : Bool; ...; end
   end
   ```
2. **Refresh Token Family Replay Detection**:
   `RefreshToken` tracks token rotation families (`fid`) and absolute family expiration (`fexp`). Presenting an already-consumed refresh token triggers **automatic family-wide revocation** (`RefreshToken.revoke_family`) to stop token theft.
3. **Store Outage Handling (`503 Service Unavailable`)**:
   When a backing `TokenStore` raises `Authly::StoreUnavailable` / `VerificationUnavailable`, `Authly::Handler::Bearer` and `Azu::Auth::AuthlyAuthenticator` answer `503 Service Unavailable` with `Retry-After: 1` (never `401`, which would falsely sign out clients during a transient DB/Redis blip).


### Reference (authly/grants-stores-and-fapi.md)

# Authly Grants, Stores, FAPI 2.0 & Azu Integration Reference

## 1. Configuration (`Authly.configure`)

```crystal
require "authly"

Authly.configure do |config|
  # Core signing & cryptographic parameters
  config.secret_key = ENV.fetch("AUTHLY_SECRET_KEY") # >= 32 bytes for HS256 / state HMAC
  config.algorithm  = Authly::Algorithm::RS256       # HS256, HS384, HS512, RS256, RS384, RS512, ES256, ES384, ES512, EdDSA
  config.issuer     = ENV.fetch("AUTHLY_ISSUER", "https://auth.example.com")

  # Asymmetric keypair or JWKS rotation
  config.private_key_pem = ENV["AUTHLY_PRIVATE_KEY_PEM"]?
  config.public_key_pem  = ENV["AUTHLY_PUBLIC_KEY_PEM"]?

  # Token lifetimes
  config.access_ttl              = 15.minutes
  config.refresh_ttl             = 30.days
  config.code_ttl                = 1.minute
  config.device_code_ttl         = 10.minutes
  config.device_polling_interval = 5.seconds
  config.par_request_uri_ttl     = 60.seconds

  # Security enforcement flags
  config.token_strategy          = :jwt              # :jwt or :opaque
  config.enforce_pkce            = true
  config.enforce_s256            = true              # Reject plain PKCE
  config.enforce_par             = false             # Set true for strict FAPI 2.0 clients
  config.rotate_refresh_tokens   = true              # One-time use + replay family revocation
  config.require_mtls            = false

  # Pluggable adapters
  config.clients         = AuthlyCqlClientAdapter.new
  config.owners          = AuthlyCqlOwnerAdapter.new
  config.token_store     = AuthlyRedisTokenStore.new(redis)
  config.challenge_store = AuthlyRedisChallengeStore.new(redis)
end
```

---

## 2. Adapter Contracts

### 2.1 `Authly::AuthorizableClient`

Every OAuth client model or adapter must implement `Authly::AuthorizableClient`, including `allowed_grant_type?(grant_type : String) : Bool`:

```crystal
class OAuthClientAdapter
  include Authly::AuthorizableClient

  getter id : String
  getter secret : String
  getter redirect_uris : Array(String)
  getter allowed_scopes : Array(String)
  getter allowed_grant_types : Array(String)
  getter public_client : Bool

  def initialize(
    @id,
    @secret,
    @redirect_uris,
    @allowed_scopes,
    @allowed_grant_types = ["authorization_code", "refresh_token"],
    @public_client = false
  )
  end

  def valid_redirect?(uri : String) : Bool
    @redirect_uris.includes?(uri)
  end

  def valid_secret?(candidate : String) : Bool
    return true if @public_client
    Crypto::Subtle.constant_time_compare(@secret.to_slice, candidate.to_slice)
  end

  def allowed_scopes?(requested_scopes : String) : Bool
    requested_scopes.split.all? { |s| @allowed_scopes.includes?(s) }
  end

  # REQUIRED: Always implement allowed_grant_type? explicitly!
  def allowed_grant_type?(grant_type : String) : Bool
    @allowed_grant_types.includes?(grant_type)
  end
end
```

### 2.2 `Authly::AuthorizableOwner`

```crystal
class OAuthOwnerAdapter
  include Authly::AuthorizableOwner

  def valid_creds?(username : String, password : String) : Bool
    guard user = UserRepo.find_by_email(username) else
      return false
    end
    Crypto::Bcrypt::Password.new(user.password_digest).verify(password)
  end

  def sub(username : String) : String
    UserRepo.find_by_email!(username).id.to_s
  end

  def id_token_claims(user_id : String, scopes : Array(String)) : Hash(String, JSON::Any)
    user = UserRepo.find!(user_id.to_i64)
    claims = {"sub" => JSON::Any.new(user.id.to_s)}
    if scopes.includes?("profile")
      claims["name"] = JSON::Any.new(user.name)
    end
    if scopes.includes?("email")
      claims["email"] = JSON::Any.new(user.email)
      claims["email_verified"] = JSON::Any.new(user.email_verified?)
    end
    claims
  end
end
```

### 2.3 `Authly::TokenStore` & Refresh Token Family Replay Detection

In production, implement `Authly::TokenStore` backed by Redis or CQL (never `InMemoryStore` in multi-worker production):

- `store(token_id : String, metadata : TokenMetadata, ttl : Time::Span)`
- `fetch(token_id : String) : TokenMetadata?`
- `revoke(token_id : String) : Bool`
- `revoked?(token_id : String) : Bool`
- `revoke_family(family_id : String) : Int32` — When a rotated refresh token is presented a second time (replay attack), `Authly` automatically calls `revoke_family(family_id)` to invalidate the entire refresh token chain and all associated access tokens.

---

## 3. All 6 Grant Strategies

### 3.1 Authorization Code + PKCE (`S256`)

1. **Client generates verifier & challenge**:
   ```crystal
   code_verifier  = Random::Secure.urlsafe_base64(32)
   digest         = OpenSSL::Digest.new("SHA256").update(code_verifier).final
   code_challenge = Base64.urlsafe_encode(digest, padding: false)
   ```
2. **Authorization request**:
   `GET /oauth/authorize?response_type=code&client_id=cid&redirect_uri=https://app.example.com/cb&scope=openid+profile&state=xyz&code_challenge=<challenge>&code_challenge_method=S256`
3. **Token exchange**:
   ```crystal
   token = Authly.access_token(
     grant_type: "authorization_code",
     client_id: "cid",
     client_secret: "secret",
     code: auth_code,
     redirect_uri: "https://app.example.com/cb",
     code_verifier: code_verifier
   )
   ```

### 3.2 Refresh Token Rotation (`refresh_token`)

```crystal
token = Authly.access_token(
  grant_type: "refresh_token",
  client_id: "cid",
  client_secret: "secret",
  refresh_token: previous_refresh_token
)
# Returns a new access_token AND a new refresh_token (previous refresh_token is marked consumed)
```

### 3.3 Client Credentials (`client_credentials`)

```crystal
token = Authly.access_token(
  grant_type: "client_credentials",
  client_id: "service_client",
  client_secret: ENV["SERVICE_CLIENT_SECRET"],
  scope: "jobs:enqueue metrics:read"
)
```

### 3.4 Device Authorization Grant (RFC 8628 — CLI & Smart TVs)

1. **Start device authorization (`POST /oauth/device_authorization`)**:
   ```crystal
   device_resp = Authly.device_authorize(client_id: "cli_client", scope: "openid api:write")
   # Returns:
   # - device_code (secret code polled by CLI)
   # - user_code (short human-friendly code e.g. "WDJB-MJHT")
   # - verification_uri ("https://auth.example.com/device")
   # - verification_uri_complete ("https://auth.example.com/device?user_code=WDJB-MJHT")
   # - expires_in (600)
   # - interval (5)
   ```
2. **User approves in browser (`POST /device/verify`)**:
   ```crystal
   Authly.approve_device_code(user_code: "WDJB-MJHT", user_id: current_user.id.to_s)
   ```
3. **CLI polls token endpoint (`POST /oauth/token`)**:
   ```crystal
   token = Authly.access_token(
     grant_type: "urn:ietf:params:oauth:grant-type:device_code",
     client_id: "cli_client",
     device_code: device_resp.device_code
   )
   # Raises Authly::Error.authorization_pending or Authly::Error.slow_down until approved
   ```

### 3.5 Cryptographic Challenge-Response Grant (Passkeys / Hardware Keys / Step-Up)

Used for hardware key authentication, native mobile enclave signing, and Azu `require_challenge_response!` step-up authorization:

1. **Issue challenge (`POST /oauth/challenge`)**:
   ```crystal
   challenge = Authly.issue_challenge(
     client_id: "native_app",
     user_id: user.id.to_s,
     algorithm: "Ed25519", # HMAC-SHA256, Ed25519, RSA-PSS, ECDSA-P256
     scope: "payments:approve",
     ttl: 120.seconds
   )
   ```
2. **Verify signed nonce and mint scoped token**:
   ```crystal
   token = Authly.access_token(
     grant_type: "urn:authly:params:oauth:grant-type:challenge_response",
     client_id: "native_app",
     challenge_id: challenge.id,
     signature: base64url_signature
   )
   ```

### 3.6 Password Grant (`password` — Legacy / First-Party Migration Only)

```crystal
token = Authly.access_token(
  grant_type: "password",
  client_id: "legacy_client",
  client_secret: "secret",
  username: email,
  password: password,
  scope: "openid profile"
)
```

---

## 4. FAPI 2.0 Security Profile (PAR, JARM, mTLS, JWKS Rotation)

### 4.1 Pushed Authorization Requests (PAR — RFC 9126)

Clients push authorization parameters directly to `POST /oauth/par` with client authentication before redirecting the browser:

```crystal
par_response = Authly::PAR.register(
  client_id: "fapi_client",
  client_secret: "secret",
  params: {
    "response_type"         => "code",
    "redirect_uri"          => "https://bank.example.com/cb",
    "scope"                 => "openid accounts:transfer",
    "code_challenge"        => challenge,
    "code_challenge_method" => "S256",
    "state"                 => state,
  }
)
# Returns:
# request_uri: "urn:ietf:params:oauth:request_uri:6esc_11ACC5bwc014ltc14eY22c"
# expires_in: 60

# Browser redirects with ONLY client_id and request_uri:
# GET /oauth/authorize?client_id=fapi_client&request_uri=urn:ietf:params:oauth:request_uri:...
```

### 4.2 JWT-Secured Authorization Response Mode (JARM)

When `response_mode=jwt` (or `query.jwt`, `fragment.jwt`, `form_post.jwt`), Authly signs the authorization response (`code`, `state`, `iss`, `aud`, `exp`) as a JWT so tampering or mix-up attacks are cryptographically prevented.

### 4.3 Certificate-Bound Access Tokens (mTLS — RFC 8705)

When `config.require_mtls = true`, Authly computes the SHA-256 thumbprint (`x5t#S256`) of the client's TLS certificate and embeds it in the JWT confirmation claim:

```json
{
  "sub": "user_42",
  "cnf": {
    "x5t#S256": "bwcK0esc3ACC3DB2Y5_lESsXE8o9ltc05O89jdN-dg2"
  }
}
```

Resource servers verify that the presenting TLS client certificate thumbprint matches `claims["cnf"]["x5t#S256"]`.

### 4.4 JWKS Key Rotation (`/.well-known/jwks.json`)

```crystal
# Add a new signing key while keeping the previous public key active for verification
Authly.jwks.rotate!(
  kid: "key-2026-11",
  algorithm: Authly::Algorithm::ES256,
  private_key_pem: new_ec_private_pem,
  public_key_pem: new_ec_public_pem,
  retain_previous: 24.hours
)
```

---

## 5. Mounting Authly Inside an Azu Application

```crystal
# config/initializers/authly.cr
Azu.configure do |config|
  config.auth.enabled = true

  config.auth.authly do |authly|
    authly.issuer                 = ENV.fetch("AUTHLY_ISSUER", "http://localhost:4000")
    authly.secret_key             = ENV.fetch("AUTHLY_SECRET_KEY")
    authly.enforce_pkce           = true
    authly.enforce_s256           = true
    authly.rotate_refresh_tokens  = true
    authly.clients                = AppClientAdapter.new
    authly.owners                 = AppOwnerAdapter.new
    authly.token_store            = AppTokenStore.new
    authly.challenge_store        = AppChallengeStore.new
  end

  # Register social login providers
  config.auth.social.provider :google,
    client_id: ENV["GOOGLE_CLIENT_ID"],
    client_secret: ENV["GOOGLE_CLIENT_SECRET"],
    redirect_uri: "#{ENV.fetch("APP_URL", "http://localhost:4000")}/auth/google/callback",
    scopes: ["openid", "email", "profile"]
end

# Route registration
Azu.router do
  mount_authly "/oauth"
  # Automatically exposes:
  # GET  /oauth/authorize
  # POST /oauth/token
  # POST /oauth/revoke
  # POST /oauth/introspect
  # POST /oauth/par
  # POST /oauth/device_authorization
  # POST /oauth/challenge
  # GET  /.well-known/openid-configuration
  # GET  /.well-known/jwks.json
end
```


### Reference (authly/llms-sitemap.md)

# Authly

## Authly

- [Welcome to Authly](https://azutopia.gitbook.io/authly/readme.md): Production-ready OAuth 2.0, OpenID Connect, and FAPI authentication library for Crystal.
- [Overview](https://azutopia.gitbook.io/authly/tutorials/tutorials.md): Hands-on lessons to get you productive with Authly from scratch.
- [Getting Started: First OAuth2 Server & API](https://azutopia.gitbook.io/authly/tutorials/tutorials/getting-started.md): Build your first Crystal OAuth2 Authorization Server and Bearer-protected Resource API in 10 minutes.
- [Interactive Sign-In with PKCE & OIDC](https://azutopia.gitbook.io/authly/tutorials/tutorials/authorization-code-pkce.md): Authenticate human resource owners with Authorization Code, PKCE (S256), and OpenID Connect ID Tokens.
- [Cryptographic Challenge-Response Auth](https://azutopia.gitbook.io/authly/tutorials/tutorials/challenge-response-auth.md): Authenticate clients and resource owners using cryptographic challenge-response signatures (HMAC-SHA256, Ed25519, RSA, ECDSA).
- [Overview](https://azutopia.gitbook.io/authly/how-to-guides/how-to.md): Practical recipes for configuring Authly in production environments.
- [Implement Custom Clients, Owners & Redis Stores](https://azutopia.gitbook.io/authly/how-to-guides/how-to/custom-stores-and-models.md): Connect Authly to PostgreSQL and Redis by implementing AuthorizableClient, AuthorizableOwner, TokenStore, and ChallengeStore.
- [Protect Resource APIs & Mount in Azu](https://azutopia.gitbook.io/authly/how-to-guides/how-to/protect-resource-apis.md): Protect HTTP::Server and Azu endpoints with Authly::Handler::Bearer, RequireScope, and audience verification.
- [Enable FAPI & Advanced Security (PKCE, PAR, JARM, mTLS)](https://azutopia.gitbook.io/authly/how-to-guides/how-to/fapi-and-advanced-security.md): Harden OAuth 2.0 flows with PKCE S256 enforcement, Pushed Authorization Requests (PAR), JARM, and mTLS Certificate-Bound Tokens.
- [Configure Asymmetric Keys, Key Rotation & JWKS](https://azutopia.gitbook.io/authly/how-to-guides/how-to/key-rotation-and-jwks.md): Sign tokens with RS256/ES256, rotate signing keys with zero downtime, and publish /.well-known/jwks.json.
- [Configure Dynamic Client Registration & Device Flow](https://azutopia.gitbook.io/authly/how-to-guides/how-to/dynamic-client-registration.md): Enable RFC 7591 Dynamic Client Registration and RFC 8628 Device Authorization with rate-limiting protection.
- [Configure Social Sign-In (Google, GitHub, Apple, Microsoft, Discord)](https://azutopia.gitbook.io/authly/how-to-guides/how-to/social-sign-in.md): Configure Google, GitHub, Apple, Microsoft, Discord, and custom OAuth2/OIDC social sign-in flows.
- [Overview](https://azutopia.gitbook.io/authly/reference/reference.md): Exhaustive technical specifications for Authly's configuration, HTTP endpoints, Crystal APIs, and error codes.
- [Configuration Reference](https://azutopia.gitbook.io/authly/reference/reference/configuration.md): Complete reference of every setting, store, callback, and TTL on Authly::Configuration.
- [HTTP Endpoints & Wire Protocol](https://azutopia.gitbook.io/authly/reference/reference/http-endpoints.md): Complete HTTP wire protocol specification for every endpoint mounted by Authly::Handler.
- [Crystal API, Grants & Store Interfaces](https://azutopia.gitbook.io/authly/reference/reference/grants-and-interfaces.md): Signatures and contracts for Authly's Crystal modules, structs, classes, and store interfaces.
- [Errors & RFC 6750 Challenge Responses](https://azutopia.gitbook.io/authly/reference/reference/errors.md): Complete catalog of Authly::Error codes, HTTP status mappings, and RFC 6750 WWW-Authenticate headers.
- [Overview](https://azutopia.gitbook.io/authly/explanation/explanation.md): Architectural deep-dives into Authly's design principles, token lifecycle, and security model.
- [Architecture & Design Principles](https://azutopia.gitbook.io/authly/explanation/explanation/architecture.md): How Authly separates the Authorization Server, Resource Server, host user authentication, and storage interfaces.
- [Token Strategies & Refresh Token Lifecycle](https://azutopia.gitbook.io/authly/explanation/explanation/token-strategies-and-lifecycle.md): Trade-offs between JWT and Opaque tokens, token-type isolation, and refresh token rotation with family replay detection.
- [Security Model & Multi-Node Deployment](https://azutopia.gitbook.io/authly/explanation/explanation/security-model.md): How Authly prevents TOCTOU replay attacks, timing side-channels, algorithm confusion, and resource exhaustion.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/authly/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.


## Skill: `azu-auth-and-multitenancy`

---
name: azu-auth-and-multitenancy
description: Implement multi-tenant authentication, hierarchical RBAC, Authly OAuth 2.0 and OIDC, MFA and hardware key step-up verification, session revocation, and audit logging in Azu applications. Use when designing login flows, API scopes, tenant isolation, PostgreSQL advisory locks, or security compliance controls.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.0.0"
---

# Azu Authentication, Authorization & Multi-Tenancy (`azu-auth-and-multitenancy`)

## Overview

Use this skill to architect and implement **defense-in-depth authentication, authorization, session management, and multi-tenant isolation** across the **Azu Toolkit** (`Azu::Auth`, `Authly`, `Session`, and `CQL`).

---

## 1. Three-Layer Authorization Defense (`scope ▷ endpoint ▷ call-site`)

Never rely on a single check. Combine Azu's three declarative and imperative layers:

1. **Layer 1: Router Scope Gate (`scope`)** — Coarse baseline requirement applied to a route prefix (e.g., `/api/v1/admin/*` requires `:viewer` role and authenticated session/token).
2. **Layer 2: Endpoint Macros (`require_role`, `require_scopes`, `require_mfa!`, `require_challenge_response!`, `audit!`)** — Declarative compile-time policy on each `Azu::Endpoint` struct.
3. **Layer 3: Call-Site Tenant & Resource Ownership (`authorize!`, `forbidden!`)** — Runtime verification inside `#call` that the authenticated `principal!` belongs to the target organization/environment and owns the resource.

---

## 2. Hierarchical RBAC & Enrolment Enforcement

Configure your role hierarchy once in `config/initializers/azu.cr`:

```crystal
Azu.configure do |config|
  config.auth.enabled = true

  config.auth.role_hierarchy = {
    :superadmin => [:admin, :operator, :viewer],
    :admin      => [:operator, :viewer],
    :operator   => [:viewer],
    :viewer     => [] of Symbol,
  }

  # Require all human operators to enroll MFA/2FA before accessing protected endpoints
  config.auth.require_enrolment = true
end
```

- Endpoints used to complete MFA setup or initial password change must declare `enrolment_exempt!` so un-enrolled users are not trapped in a redirect loop.
- Health checks and public OAuth discovery endpoints must declare `public!`.

---

## 3. Multi-Tenant Isolation & Concurrency Safety (`CQL` + PostgreSQL)

### 3.1 Scoped Repository Queries

Never call `Model.find(id)` directly on tenant-owned tables. Always scope queries by `(organization_id, environment_id, id)`:

```crystal
module TenantScopedRepo
  def self.find_queue!(org_id : Int64, env_id : Int64, queue_id : Int64) : QueueRecord
    QueueRecord.where(
      organization_id: org_id,
      environment_id: env_id,
      id: queue_id
    ).first? || raise Azu::Response::NotFoundError.new("/queues/#{queue_id}")
  end
end
```

### 3.2 Atomic Per-Tenant Quota & Topology Locks (`pg_advisory_xact_lock`)

When enforcing tenant resource quotas (e.g., max API keys, max queues, or primary failovers), `SELECT COUNT(*)` followed by `INSERT` is vulnerable to TOCTOU race conditions. Serialize concurrent mutations for the same tenant inside a CQL transaction using `pg_advisory_xact_lock`:

```crystal
AppDB.transaction do |tx|
  # Acquire transaction-scoped advisory lock for this tenant (released automatically on commit/rollback)
  tx.exec("SELECT pg_advisory_xact_lock($1, $2)", [org_id, env_id])

  current_count = ApiKey.where(organization_id: org_id, environment_id: env_id, revoked_at: nil).count
  if current_count >= tenant_plan.max_api_keys
    raise Azu::Response::ValidationError.new("quota", "Maximum API keys reached for this environment")
  end

  ApiKey.create!(organization_id: org_id, environment_id: env_id, name: name, key_hash: hash)
end
```

---

## 4. Session Security Reset & Token Family Revocation

When a user changes their password, revokes a compromised device, or has their role downgraded:

1. **Browser Sessions (`Session`)**:
   - Call `Session::SecurityReset.invalidate_user_sessions(user.id)` or rotate the user's `session_version` column so all existing cookies on other devices are immediately rejected.
   - Always call `session.regenerate_id` on login and privilege elevation to prevent session fixation.
2. **OAuth Tokens (`Authly`)**:
   - Enable `config.rotate_refresh_tokens = true`.
   - Implement `revoke_family(family_id)` in your `Authly::TokenStore` so any replayed refresh token revokes the entire token lineage.
   - Don't forget `def allowed_grant_type?(grant_type : String) : Bool` on your `Authly::AuthorizableClient` adapter so restricted service clients cannot use interactive grants.

---

## 5. Critical Security Audit Logging (`audit!`)

Annotate every state-changing administrative or financial endpoint with `audit!`:

```crystal
struct Api::V1::Tenants::RotateMasterKeyEndpoint
  include Azu::Endpoint(RotateKeyRequest, RotateKeyResponse)

  post "/api/v1/tenants/:tenant_id/rotate-key"

  require_role :admin
  require_mfa!
  require_challenge_response!
  audit! action: "tenant.rotate_master_key", critical: true

  def call : RotateKeyResponse
    user = principal!
    tenant = TenantRepo.find_for_member!(user.id, params["tenant_id"].to_i64)
    authorize!(tenant.owner_id == user.id || role?(:superadmin))

    KeyRotationService.rotate!(tenant, actor: user)
    RotateKeyResponse.new(status: "rotated")
  end
end
```

- When `critical: true` is set, Azu writes the **intent log** before executing `#call` and the **outcome log** upon completion or exception, ensuring an immutable trail even if the worker crashes mid-operation.

---

## References

- **[references/multitenant-authly-recipes.md](references/multitenant-authly-recipes.md)** — Complete implementation recipes for multi-tenant `Principal` structs, Redis-backed `Authly::TokenStore` with refresh family revocation, `Session` user-index invalidation, and step-up MFA + challenge-response endpoints.


### Reference (azu-auth-and-multitenancy/multitenant-authly-recipes.md)

# Multi-Tenant Principal, Redis TokenStore & Step-Up Auth Recipes

## 1. Multi-Tenant `Principal` Implementation

```crystal
struct AppPrincipal
  include Azu::Auth::Principal

  getter id : String
  getter email : String
  getter org_id : Int64
  getter env_id : Int64
  getter roles : Array(Symbol)
  getter scopes : Array(String)
  getter mfa_verified : Bool
  getter challenge_verified : Bool
  getter enrolled : Bool
  getter social_provider : String?

  def initialize(
    @id : String,
    @email : String,
    @org_id : Int64,
    @env_id : Int64,
    @roles : Array(Symbol),
    @scopes : Array(String) = [] of String,
    @mfa_verified : Bool = false,
    @challenge_verified : Bool = false,
    @enrolled : Bool = true,
    @social_provider : String? = nil
  )
  end

  def mfa_verified? : Bool
    @mfa_verified
  end

  def challenge_verified? : Bool
    @challenge_verified
  end

  def enrolled? : Bool
    @enrolled
  end
end
```

---

## 2. Redis-Backed `Authly::TokenStore` with Refresh Token Family Revocation

```crystal
class RedisAuthlyTokenStore
  include Authly::TokenStore

  def initialize(@redis : Redis::PooledClient, @namespace : String = "authly:tokens")
  end

  def store(jti : String, metadata : Authly::TokenMetadata, ttl : Time::Span) : Nil
    key = "#{@namespace}:jti:#{jti}"
    family_key = "#{@namespace}:family:#{metadata.family_id}"
    ttl_seconds = Math.max(ttl.total_seconds.to_i64, 1_i64)

    @redis.multi do |multi|
      multi.set(key, metadata.to_json, ex: ttl_seconds)
      multi.sadd(family_key, jti)
      multi.expire(family_key, ttl_seconds)
    end
  end

  def fetch(jti : String) : Authly::TokenMetadata?
    raw = @redis.get("#{@namespace}:jti:#{jti}")
    return nil unless raw
    Authly::TokenMetadata.from_json(raw)
  end

  def revoke(jti : String) : Bool
    guard meta = fetch(jti) else
      return false
    end
    meta.revoked = true
    @redis.set("#{@namespace}:jti:#{jti}", meta.to_json, keepttl: true)
    true
  end

  def revoked?(jti : String) : Bool
    guard meta = fetch(jti) else
      return true
    end
    meta.revoked?
  end

  # Invoked automatically by Authly when a consumed refresh token is replayed!
  def revoke_family(family_id : String) : Int32
    family_key = "#{@namespace}:family:#{family_id}"
    jtis = @redis.smembers(family_key).map(&.to_s)
    count = 0
    jtis.each do |jti|
      count += 1 if revoke(jti)
    end
    count
  end
end
```

---

## 3. User-Indexed Session Revocation (`Session` + Redis)

Track active session IDs per user so password resets, MFA resets, or admin lockouts revoke every active device session immediately:

```crystal
module UserSessionRegistry
  def self.register_login(redis : Redis::PooledClient, user_id : Int64, session : Session::Base, ttl : Time::Span = 24.hours)
    # 1. Regenerate session ID on login to prevent session fixation
    session.regenerate_id
    # 2. Index session ID under the user's active set
    set_key = "user_sessions:#{user_id}"
    redis.sadd(set_key, session.id)
    redis.expire(set_key, ttl.total_seconds.to_i)
  end

  def self.revoke_all_for_user(redis : Redis::PooledClient, store : Session::Store, user_id : Int64) : Int32
    set_key = "user_sessions:#{user_id}"
    session_ids = redis.smembers(set_key).map(&.to_s)
    session_ids.each do |sid|
      store.delete(sid)
    end
    redis.del(set_key)
    session_ids.size
  end
end
```

