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

---

## 3. Agents, Contracts & Model Checks (azu 1.15.0)

Read the installed pages (`lib/azu/docs/reference/api/<page>.md`) for the signatures; this is what to reach for.

- **Agents** ([Agents](https://azutoolkit.org/docs/azu/reference/api/agents), `agents.md`): an AI agent is an
  `Azu::Auth::Agent` (`agent?`, `delegator`, `chain`). A token with an RFC 8693 `act` claim reads as one, with the
  person as its `delegator`. Per route:
  - `humans_only!` keeps every agent out;
  - `require_delegation "scope"` lets an agent in only when it acts for a person who gave it the scope;
  - `agents_allowed!` opens a route under `c.auth.agents = :opt_in`.

  `Azu::Policy` has `agent?`/`human?`. The OpenAPI operation carries `x-agent-access`.
- **The gate:** `Azu::Handler::AgentGate.new(paths: ["/mcp", "/mcp/", "/api/"], prefix: "app_") { |token, ctx| agent_or_nil }`,
  put **before** `Handler::Authentication`. `"/mcp"` covers that path only, and the MCP server also answers at `/mcp/`:
  name both. It reads no cookie, answers JSON 401/403/429, and limits calls per agent and
  failed tokens per address. `Azu::Auth::AgentToken.generate(prefix)` makes a token; store `AgentToken.digest(token)`
  only. Specs use `Azu::Testing::Client#as_agent(token)`.
- **MCP tools** ([MCP tools](https://azutoolkit.org/docs/azu/reference/api/mcp), `mcp.md`): `mcp_tool "name", ...` on
  an endpoint, served by `Azu::MCP::Handler`. A `humans_only!` route is never a tool. `mcp_tool ..., task: true`
  (`require "azu/mcp/tasks"`) runs the call as a durable run. `confirm: true` asks the handler's `approval` proc
  first, and with `task: true` it waits instead until a person calls `Runs.approve(task_id, "confirm", ...)`.
- **Contracts** ([Contracts](https://azutoolkit.org/docs/azu/reference/api/contracts), `contracts.md`):
  `require "azu/contract"`, `include Azu::Contract`, then:
  - `expects(:method) { ... }`, `ensures(:method, old: expr) { |result, before| ... }` and `invariant { ... }`;
  - on an endpoint the method is `call`; `requires` is its access rule, not a contract.

  A broken promise answers 500 `contract_violated`. `azu.contracts.lock` pins the text of every contract, `validate`
  rule and the OpenAPI document. `Azu::Contract.check` sends the edge cases of a request's `validate` rules through the
  test client.
- **Model checks** ([Verify](https://azutoolkit.org/docs/azu/reference/api/verify), `verify.md`):
  `require "azu/verify"`, then `Azu::Verify.findings` reads the durable runs and every route's access rules without
  running anything. It runs `runs.ends`, `runs.waits`, `runs.compensation`, `access.admin_mfa`, `access.agent_writes`
  and `access.public_writes`. `azu verify`'s `models` step fails on an error that no `Verify.exempt` or
  `@[Azu::Verify::Exempt(check, because:)]` mutes. `@[Azu::Verified]` holds a type to the `verified` step's rules (no
  `not_nil!`, `.as(`, bare `rescue`, interpolated SQL, `Process.run`, `sleep`).
- **Runs and model calls** ([Runs](https://azutoolkit.org/docs/azu/reference/api/runs),
  [LLM calls](https://azutoolkit.org/docs/azu/reference/api/llm)):
  - `Azu::Runs.define` with `approval :step, by:, timeout:`;
  - `Runs.memo(key) { }`;
  - `Azu::LLM.call(model:, prompt:) { |call| }`, which records the prompt's SHA-256, never its text.

  The `azu-workflow-and-jobs-architect` and `azu-agentic-app-builder` skills cover these.
