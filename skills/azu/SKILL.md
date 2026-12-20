---
name: azu
description: >-
  Build, secure, test, and document Crystal web applications and APIs with the Azu
  framework (Azu::App, Azu::Router, Azu::Endpoint, Azu::Request, Azu::Response,
  Azu::Auth RBAC/scopes/MFA/audit, Azu::OpenAPI 3.1, Azu::Channel WebSockets, and
  Azu::Spark LiveView components, azu/mcp MCP tools, Azu::Structured model output). Activate when working with Azu endpoints, routing,
  authentication, authorization, middleware, OpenAPI, channels, or Spark components.
metadata:
  short-description: Build and secure Azu web apps, APIs, OpenAPI, and Spark
---

# Azu Web & API Framework

Azu (`lib/azu`) provides typed `Azu::Endpoint(Request, Response)` structs, zero-allocation segment-tree routing (`Azu::Router`), pre-routing authentication & post-match RBAC/scope/MFA authorization (`Azu::Auth`), automatic OpenAPI 3.1 generation (`Azu::OpenAPI`), WebSocket channels (`Azu::Channel`), and Phoenix LiveView-style server components (`Azu::Spark`).

- **Authentication, Authorization, Authly OIDC/MFA & Audit**: Read [references/auth.md](./references/auth.md).
- **Endpoints, Contracts, OpenAPI 3.1, Channels, Spark, Testing & Agents (MCP tools, `Azu::Doc`, `Azu::Structured`)**: Read [references/endpoints-openapi-realtime.md](./references/endpoints-openapi-realtime.md).
- **Every documentation page**, generated from the repository's `docs/`: read [references/docs-index.md](./references/docs-index.md). Each entry links the page on https://azutoolkit.org/docs/ and names its `docs/` path, which is in `lib/azu/docs/` of a project at the installed version.

---

## 1. Request Lifecycle & Check Order

When `config.auth` is enabled, Azu enforces a strict 6-stage check order so unauthenticated callers cannot probe which routes exist:

1. **Authenticate (`Azu::Handler::Authentication`, pre-routing)**: Skips `public!` routes; otherwise verifies credentials and `principal.valid?(context)`. Answers `401 Unauthorized` on missing/invalid credentials or `503 Service Unavailable` (`Retry-After: 1`) on `Auth::VerificationUnavailable`.
2. **Route Match (`Azu::Router`)**: Answers `404 Not Found` on unknown paths or `405 Method Not Allowed` (with `Allow` header) on wrong HTTP verbs.
3. **Authorize & Enrolment (`Azu::Auth::Authorize`, post-match)**: Evaluates `route.effective_requirement(config.auth)` (roles, permissions, OAuth 2.0 scopes, step-up MFA `require_mfa!` / `require_challenge_response!`, social provider `require_social!`) and the enrolment gate (`principal.enrolment_pending?`). Answers `403 Forbidden`.
4. **Hygiene & CSRF (`Azu::Hygiene::BodyCheck` & `CSRF`)**: Checks `max_body_size` (`413`), `Content-Type: application/json` (`415` when `api_defaults!` is active), and CSRF token/header (`403` for `:cookie` principals).
5. **Request Contract (`Azu::Request`)**: Parses JSON/query/form/multipart params and runs `Schema::Validation` (`400 Bad Request` on malformed JSON, `422 Unprocessable Entity` on validation errors).
6. **Endpoint Action (`Azu::Endpoint`)**: Runs `before_action` hooks -> `#call` -> `after_action` hooks -> `Azu::Auth::AuditHook` (`on_audit`).

---

## 2. Quick Endpoint & Router Pattern

```crystal
require "azu"

struct CreateQueueRequest
  include Azu::Request

  getter name : String = ""
  getter concurrency : Int32 = 5

  validate :name, presence: true, size: 1..64
  validate :concurrency, gte: 1, lte: 100
end

struct QueueView
  include JSON::Serializable

  getter name : String
  getter actor : String

  def initialize(@name : String, @actor : String)
  end
end

struct CreateQueueEndpoint
  include Azu::Endpoint(CreateQueueRequest, Azu::Response::Json(QueueView))

  post "/api/v1/queues"
  require_role :operator
  require_scopes "queues:write"
  audit! action: "queue.create", critical: true
  summary "Create or update a background queue"
  success_status 201

  def call : Azu::Response::Json(QueueView)
    status 201
    Azu::Response::Json.new(
      QueueView.new(name: create_queue_request.name, actor: principal!.id)
    )
  end
end
```

### Critical Azu Guardrails
- **Never store a `struct` endpoint in a field typed as `Azu::Routable`** (causes a Crystal codegen segfault). Register endpoints via `router.endpoint(MyEndpoint.new(...))` or `app.routes { endpoint MyEndpoint }`.
- **Constructor arguments on endpoints**: An `Azu::Endpoint` struct that can be instantiated with zero arguments is automatically registered on `Azu::App.default` by its verb macro (`get "/path"`). If you register endpoint instances on a private `Azu::App` / `Azu::Router` with dependencies, give the struct an `initialize(...)` taking its dependencies.
- **Route parameters (`params["name"]`) are already URL-decoded** by `Azu::Router`; never decode them a second time.
- **Every route in an OpenAPI-documented app needs `summary "..."`**; response structs wrapped in `Azu::Response::Json(T)` must include `JSON::Serializable`.
