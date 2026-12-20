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
- **Every documentation page**, generated from the repository's `docs/`: read [references/docs-index.md](./references/docs-index.md). Each entry links the page on https://azutoolkit.org/docs/ and names its `docs/` path, which is in `lib/authly/docs/` of a project at the installed version.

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
