# Azu Authentication, Authorization & Audit Reference (`Azu::Auth`)

## 1. Configure `config.auth` & `role_hierarchy`

```crystal
module MyApp
  include Azu

  configure do |config|
    config.api_defaults!
    config.auth.jwt Azu::Env.secret("JWT_SECRET"),
      issuer: "https://auth.example.com",
      audience: "https://api.example.com" do |identity, _context|
      !REVOKED_TOKENS.includes?(identity.token_id || "")
    end
    config.auth.role_hierarchy :viewer, :operator, :admin
  end
end
```

- `role_hierarchy(*roles)` orders roles from lowest to highest privilege and sets verb defaults:
  - `GET` and `HEAD` require `roles.first` (`:viewer`).
  - `POST`, `PUT`, `PATCH`, and `DELETE` require `roles[1]? || roles.first` (`:operator`).
- **Bearer Tokens**:
  ```crystal
  config.auth.bearer({"secret-token" => Azu::Auth::Identity.new("u-1", roles: ["admin"], scopes: ["queues:purge"])})
  ```
- **Authly (`azutoolkit/authly`)**:
  ```crystal
  # Resource server + OAuth2/OIDC provider mounted on Azu::Router
  config.auth.authly audience: "https://api.example.com", provider: true
  ```

---

## 2. Endpoint Macros & Runtime Helpers

### Declarative Macros inside `Azu::Endpoint`
| Macro | Effect |
| :--- | :--- |
| `public!` | Skips authentication and role/scope checks |
| `require_role :admin` / `require_roles :operator, :admin` | Requires the specified role or higher in `role_hierarchy` |
| `require_scopes "queues:purge"` / `require_permissions "..."` | Requires all listed OAuth 2.0 scopes / permissions |
| `require_mfa!` | Requires `principal.mfa_verified?` (`403 mfa_required` + `WWW-Authenticate` challenge) |
| `require_challenge_response!` | Requires Authly challenge-response MFA (`amr` containing `"challenge_response"`) |
| `require_social! :google` | Requires social login authentication (optionally constrained to provider) |
| `enrolment_exempt!` | Allows access while `principal.enrolment_pending?` is `true` (e.g., `/mfa/setup`, sign-out) |
| `csrf_exempt!` | Skips CSRF check for this route |
| `audit!` / `audit! action: "...", critical: true` | Records an `AuditEvent`; `critical: true` writes a `Pending` intent first and returns `503 audit_unavailable` if it fails |
| `before_action :hook_name` / `after_action :hook_name` | Runs hook methods around `#call` |

### Runtime Helpers inside `#call` or `before_action`
- `principal!` / `current_user!` -> returns `Azu::Auth::Principal` or raises `401`.
- `role?(:admin)` -> `Bool` (hierarchy-aware check).
- `scope?("queues:purge")` / `permission?("queues:purge")` -> `Bool`.
- `authorize!(role: :admin)` / `forbidden!("reason", code: "custom_code")` -> raises `403`.

---

## 3. Three-Layer Route Option Composition (`scope ▷ endpoint ▷ call-site`)

`Azu::RouteOptions` composes as `scope_options.merge(endpoint.route_options).merge(call_site_options)`:

```crystal
app.routes do
  endpoint HealthEndpoint

  scope "/v1", role: :viewer do
    endpoint PurgeQueueEndpoint
  end
end

# Or at call-site registration:
app.router.get "/auth/mfa", IdentityMfaStatusEndpoint.new(mfa), enrolment_exempt: true
```

---

## 4. `Azu::Auth::Principal` & `Azu::Auth::Identity` API

| Method | Returns | Description |
| :--- | :--- | :--- |
| `Principal#id` | `String` | Subject identifier (`sub` claim) |
| `Principal#name` | `String?` | Display name (`name` / `preferred_username`) |
| `Principal#roles` | `Enumerable(String)` | Granted role names |
| `Principal#permissions`, `Principal#scopes` | `Enumerable(String)` | Granted permissions / OAuth 2.0 scopes |
| `Principal#auth_scheme` | `Symbol` | `:bearer`, `:jwt`, `:cookie` (non-cookie schemes are CSRF-exempt) |
| `Principal#enrolment_pending?` | `Bool` | Refuses non-`enrolment_exempt` routes with `403` when `true` |
| `Principal#valid?(context)` | `Bool` | Per-request validity hook; `false` answers `401` |
| `Principal#mfa_verified?` | `Bool` | `true` when `mfa` claim is true, `amr` has MFA method, or `acr` is `aal2`/`aal3`/`mfa`/`phr` |
| `Principal#challenge_authenticated?` | `Bool` | `true` when authenticated via Authly challenge-response |
| `Principal#social_authenticated?` / `#auth_provider` | `Bool` / `String?` | Social login status and provider name (`"google"`, `"github"`, etc.) |
| `Identity.from_claims(payload)` | `Identity` | Builds an `Identity` from `Hash(String, JSON::Any)` or `Authly::Claims` |
| `Identity#client_id` / `#token_id` / `#key_id` | `String?` | `"cid"`/`"client_id"`, `"jti"`, and `"kid"`/`"key_id"` claims |

---

## 5. `config.auth` Configuration Options & Boot Validation

| Option | Default | Meaning |
| :--- | :--- | :--- |
| `enabled?` / `enabled=` | `false` | Installs `Handler::Authentication`, `Auth::Authorize`, `Hygiene::BodyCheck`, and `Auth::AuditHook` |
| `unauthorized_code` / `unauthorized_message` | `"unauthorized"` / `"Authentication required"` | Default `401` error code and message |
| `forbidden_code` / `forbidden_message` | `"forbidden"` / `"Insufficient permissions"` | Default `403` error code and message |
| `enrolment_gate` | `nil` | `Proc(Principal, Router::Route, Bool)?` custom enrolment check |
| `enrolment_error_code` / `enrolment_error_message` | `"enrolment_required"` | `403` code and message when enrolment is pending |
| `mfa_gate` / `mfa_error_code` | `nil` / `"mfa_required"` | Custom step-up MFA gate and `403` error code |
| `csrf_guard` (`config.csrf_guard`) | disabled | Custom header CSRF guard (`header_name`, `expected_value`, `error_code`, `error_message`) for cookie APIs |

### Boot Validation (`Configuration#check_auth_boot!`)
Raises `Azu::Configuration::BootError` before binding a socket if:
1. Any route declares `requires:` (or `config.auth` is enabled) without `Azu::Auth::Authorize` on the router.
2. `Azu::Auth::Authorize` is active without `Azu::Handler::Authentication`, `Azu::Auth::AuthenticationStage`, or `Authly::Handler::Bearer` in the handler pipeline.
3. A route is neither `public: true` nor covered by an explicit `requires:` or verb default.
4. Any route references a role name not listed in `config.auth.roles` (when non-empty).
