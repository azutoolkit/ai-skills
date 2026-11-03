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
