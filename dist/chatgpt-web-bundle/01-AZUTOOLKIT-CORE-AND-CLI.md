# Azu Toolkit Core Architecture, Schema, HTTP Framework & CLI

## Universal Azu Toolkit Production Guardrails

# Azu Toolkit Production Guardrails & Crystal Rules

Follow these non-negotiable guardrails whenever writing or reviewing Crystal code using the Azu Toolkit (`azu`, `azu-cli`, `cql`, `session`, `schema`, `joobq`, `joobq_pro`, `authly`):

1. **Never store a `struct` endpoint in a field typed as `Azu::Routable`**:
   Boxing a value-type `struct` endpoint into an interface module field on a record/struct triggers a Crystal codegen segfault at startup. Always register struct endpoints via `router.endpoint(MyEndpoint.new(...))` or verb methods on `Azu::Router`.
2. **Wrap generic `HTTP::Handler` subclasses in a concrete class**:
   Placing a generic handler like `Session::SessionHandler(UserSession)` or `Session::AuthenticationHandler(UserSession)` directly in `HTTP::Server.build_middleware` crashes with `SIGTRAP` on the first request in Crystal. Wrap them in concrete non-generic classes.
3. **Do not call `validate :field` twice on the same field in `Schema::Validation`**:
   `SCHEMA_VALIDATIONS[attribute] = options` overwrites previous predicates for that field. Combine all predicates for a field into a single `validate :field, gte: 18, lte: 65` call or use `use CustomValidator`.
4. **Custom `Authly::AuthorizableClient` classes must implement `allowed_grant_type?`**:
   `Authly::ResponseType`, `AuthorizationHandler`, and grant strategies call `Authly.clients.allowed_grant_type?(client_id, grant_type)`. Always define `def allowed_grant_type?(client_id : String, grant_type : String) : Bool` on custom client stores.
5. **Pass `config: Session.config.cluster` explicitly to `Session::ClusteredRedisStore.new`**:
   `ClusteredRedisStore#initialize` defaults `config` to `ClusterConfig.new` (`enabled: false`), which skips starting the Redis Pub/Sub invalidation fiber unless passed explicitly. Also call `Session.use_store(...)` before `Session.configure`.
6. **CQL Model, Projection & Migration Rules**:
   - `record.update!(**attrs)` writes directly to the database **without** running validations, callbacks, or optimistic locking; mutate properties and call `record.save!` (or `record.update_with_optimistic_lock!`) when validations or callbacks are required.
   - Calling `Model.select(:id, :name).all` fails `DB::Serializable` when other non-nil properties exist on a struct model; use `Model.select(:id, :name).select_rows` to deserialize into the generated nil-safe `Model::Row` struct.
   - Columns inside `schema.table :t` default to `null: false`, whereas `add_column` inside `schema.alter :t` defaults to `null: true`.
   - Set `auto_sync: false` in `CQL::MigratorConfig` in multi-schema or production apps so runtime migrations do not rewrite schema files, and use `migration_namespace` to isolate schemas.
7. **JoobQ & JoobQPro Workflow Rules**:
   - **Shutdown Order**: Always call `JoobQPro.shutdown(timeout)` **before** `JoobQ.shutdown` so workflow workers resign the scheduler leader lease and stop dispatching activities before `JoobQ` drains its queues.
   - **`continued_as_new` is a Closed Status**: `terminate`, `cancel`, and `redrive` refuse a run in `continued_as_new` status (`409` naming the successor); resolve the open head via `client.current_run(id)`.
   - **Worker Build IDs**: Upgrade all processes before the first `promote_build` or `repin` (`BuildPinned` history event).
   - **Redacted Archives**: `FileArchive` redacts secrets by default; a redacted archive cannot be replayed (`409 archive_redacted`).
   - **Cooperative Fiber Timeouts (`JoobQ::Timeout`)**: Timed-out job fibers continue running in the background after `JobTimeoutError` is raised; use `ctx.dedupe_key` to keep external side effects idempotent.
8. **Concurrency & Exception Properties**:
   - Guard shared mutable in-process state (caches, counters, memo tables) with `Sync::Mutex` (not `Mutex`) and measure durations with `Time.instant`.
   - Do not name a custom exception property `status` if it is not an HTTP status code (Azu's error logger treats `#status` as an HTTP error); use `http_status`.
9. **AI-Agent Non-Interactive CLI Execution**:
   - Start with `azu context --json` (the project, from its files) and `azu commands --json` (every command and option) instead of guessing flags.
   - Pass `--json` for one JSON document on stdout and read the exit code first: `0` done, `1` it ran and failed, `2` the call was wrong and nothing changed. Pass `--yes` to `azu new`/`azu generate` (and to a destructive command only when the change is intended), `--dry-run` to preview and `--check` on generators, so commands never block on a prompt. `--ui json` is an NDJSON progress stream, not the one-document contract.
   - Finish with `azu verify --json` (format, type check, lint, specs; `failed_step` names what broke) and `shards build`.
   - Use `azu version` and `azu help` (never `azu --version` or `azu --help`).

---

## Skill: `azutoolkit`

---
name: azutoolkit
description: >-
  Cross-stack architecture, Crystal language idioms, Schema query/form coercion and
  validation, and the 7 critical production guardrails across the Azu Toolkit (azu,
  azu-cli, cql, authly, session, schema, joobq, joobq_pro). Activate this skill when
  designing, reviewing, or debugging multi-shard Crystal applications using the Azu
  ecosystem or when working with Schema::Definition and Schema::Validation.
metadata:
  short-description: Azu Toolkit idioms, Schema validation, and guardrails
---

# Azu Toolkit Architecture, Crystal Idioms & Guardrails

This skill synthesizes the cross-stack architecture, Crystal language idioms, `Schema` coercion/validation library, and production guardrails across the Azu Toolkit ecosystem (`azu`, `azu-cli`, `cql`, `authly`, `session`, `schema`, `joobq`, `joobq_pro`).

- For `Schema::Definition` and `Schema::Validation` details, annotations, predicates, and deep Crystal idioms, read [references/schema-and-idioms.md](./references/schema-and-idioms.md).
- To read any page of the six projects' documentation (`azu`, `azu-cli`, `cql`, `joobq`, `authly`, `session`), run [scripts/read_docs.sh](./scripts/read_docs.sh): `read_docs.sh <project>` prints the page index, `read_docs.sh <project> docs/<page>.md` the page (from `lib/<shard>/docs/` when the project has it installed, else from the repository). The same pages are published at https://azutoolkit.org/docs/.

## The Installed Docs Win

These skills summarize the toolkit at the time they were written; the libraries change between releases. In a
project, the documentation of each installed shard, at the version the project uses, is on disk after
`shards install`: start at `lib/azu/docs/SUMMARY.md`, `lib/cql/docs/SUMMARY.md`, `lib/joobq/docs/SUMMARY.md`
(and the same for `authly`, `session`). When a skill and `lib/<shard>/docs` disagree, the installed docs are right.
`azu context --json` names the locked versions, and `azu commands --json` the CLI's real commands and options.
Read `lib/` there, never edit it.

## Ecosystem Skill Routing

| Layer / Task | Dedicated Reference Skill | Developer / Agent Workflow Skill |
| :--- | :--- | :--- |
| Web, APIs, RBAC Auth, OpenAPI, Channels, Spark | `azu` | `azu-webapp-builder`, `azu-api-and-spa-builder` |
| CLI Scaffolding, Dev TUI, Generators, DB/Jobs CLI | `azu-cli` | `azu-native-and-cli-builder` |
| Models, Typed SQL, Migrations, PG AsyncEngine | `cql` | `azu-testing-and-verification`, `azu-production-ops` |
| Encrypted Cookie, Redis & Clustered Sessions | `session` | `azu-auth-and-multitenancy` |
| Background Queues, Encrypted Jobs, Pro Workflows | `joobq` | `azu-workflow-and-jobs-architect` |
| OAuth 2.0, OIDC, PKCE, PAR, JARM, mTLS, JWKS | `authly` | `azu-auth-and-multitenancy`, `azu-native-and-cli-builder` |
| AI agents: MCP tools, delegation, durable runs with approval, model steps, verify/sim | `azu` | `azu-agentic-app-builder` |

---

## 1. Five Core Crystal Idioms Powering the Stack

1. **Value-Type `struct`s & Stack Slicing for Zero Heap Allocation**:
   - Request contracts (`Azu::Request`), API responses (`Azu::Response::Json(T)`), endpoints (`struct MyEndpoint`), CQL models (`struct AccountRecord`), and JoobQ jobs (`struct EmailJob`) are stack-allocated `struct`s.
   - `Azu::Router::Tree(T)` slices incoming URL paths using read-only `Bytes` views (`Bytes.new(ptr + from, to - from, read_only: true)`) over a stack-allocated `StaticArray(Int32, 32)` of slash offsets—performing static route lookups with **zero heap allocations**.
2. **Avoidance of Mixed Value/Reference Union Boxing**:
   - Because `Azu::Endpoint` can be included in either a `struct` or a `class`, storing an interface module like `Azu::Routable` directly in a field creates a mixed value+reference union in Crystal (which can segfault or box on dispatch). `Azu::Router::Target::Of(T)` wraps each endpoint in a heap class once at route registration and copies `@endpoint` to a local variable on `call(context)`.
3. **Two-Phase Compile-Time Macros (`macro included` + `macro finished`)**:
   - Used in `Schema::Definition`, `Schema::Validation`, `CQL::ActiveRecord::Model`, and `JoobQ::Job`. Declarations accumulate in compile-time constants (`SCHEMA_VALIDATIONS`, `SCHEMA_VALIDATORS`) and `macro finished` / `macro finalized` synthesizes validators, typed getters, OpenAPI schemas, and `QueueFactory` procs once all ivars and rules are known.
4. **Fiber-Local Isolation & Concurrency (`Fiber` extensions, `Sync::Mutex`, `Channel`)**:
   - `Azu` extends `Fiber` with `azu_scope : Azu::FiberScope?` (`app` + `config`) and `crinja_scopes` so concurrent fibers rendering templates or running multiple `Azu::App` instances never leak state across fibers.
   - `Session::Store(T)` isolates active sessions per fiber (`@current_sessions[Fiber.current]`) and releases them in `ensure`.
   - Always use `Sync::Mutex` (not `Mutex`) for shared mutable in-process state and `Time.instant` for monotonic durations.
5. **Direct Socket IO Streaming (`to_json(io)`)**:
   - `Azu::Response::Json(T)#render` serializes `@value.to_json(response)` directly into `HTTP::Server::Response` without allocating an intermediate JSON `String`.

---

## 2. Seven Non-Negotiable Production Guardrails

1. **Never store a `struct` endpoint in a field typed as `Azu::Routable`**:
   Boxing a value-type `struct` endpoint into an interface module field on a record/struct triggers a Crystal codegen segfault at startup. Always register struct endpoints via `router.endpoint(MyEndpoint.new(...))`.
2. **Wrap generic `HTTP::Handler` subclasses in a concrete class**:
   Placing a generic handler like `Session::SessionHandler(UserSession)` or `Session::AuthenticationHandler(UserSession)` directly in `HTTP::Server.build_middleware` crashes with `SIGTRAP` on the first request in Crystal. Wrap them in concrete non-generic classes.
3. **Do not call `validate :field` twice on the same field in `Schema::Validation`**:
   `SCHEMA_VALIDATIONS[attribute] = options` overwrites previous predicates for that field. Combine all predicates for a field into a single `validate :field, gte: 18, lte: 65` call or use `use CustomValidatorClass`.
4. **Custom `Authly::AuthorizableClient` classes must implement `allowed_grant_type?`**:
   `Authly::ResponseType`, `AuthorizationHandler`, and grant strategies call `Authly.clients.allowed_grant_type?(client_id, grant_type)`. Always define `def allowed_grant_type?(client_id : String, grant_type : String) : Bool` on custom client stores.
5. **`Session::ClusteredRedisStore.new` requires explicit `config: Session.config.cluster`**:
   `ClusteredRedisStore#initialize` defaults `config` to `ClusterConfig.new` (`enabled: false`). Pass `config: Session.config.cluster` explicitly so the Redis Pub/Sub invalidation fiber starts.
6. **CQL Migrations & Model Persistence Gotchas**:
   - Set `auto_sync: false` in `CQL::MigratorConfig` and use `migration_namespace` to isolate schemas in multi-schema apps.
   - `record.update!(**attrs)` writes directly to the DB **without** running validations, callbacks, or optimistic locking; mutate properties and call `record.save!` (or `record.update_with_optimistic_lock!`) when validations/callbacks are needed.
   - Calling `Model.select(:id, :name).all` fails `DB::Serializable` when other non-nil properties exist on a struct model; use `Model.select(:id, :name).select_rows` to deserialize into the generated nil-safe `Model::Row` struct.
   - Columns inside `schema.table :t` default to `null: false`, whereas `add_column` inside `schema.alter :t` defaults to `null: true`.
7. **`JoobQPro` Workflow Engine & Shutdown Rules**:
   - Always call `JoobQPro.shutdown(timeout)` **before** `JoobQ.shutdown` so workflow workers resign the scheduler leader lease and stop dispatching activities before `JoobQ` drains its queues.
   - `continued_as_new` is a closed status: `terminate`, `cancel`, and `redrive` refuse it (`409` naming the successor); resolve the open head via `client.current_run(id)`.
   - Upgrade all processes before the first `promote_build` or `repin` (`BuildPinned` history event).
   - Redacted archives cannot be replayed (`409 archive_redacted`).
   - Crystal fiber timeouts (`JoobQ::Timeout`) are cooperative: timed-out fibers continue running in the background after `JobTimeoutError` is raised, so external side effects must use `ctx.dedupe_key` for idempotency.


### Reference (azutoolkit/schema-and-idioms.md)

# `Schema` (`azutoolkit/schema`) & Deep Crystal Idioms Reference

## 1. `Schema::Definition` — Query, Form & JSON Coercion

`Schema::Definition` includes `JSON::Serializable` and generates `.from_query`, `.from_urlencoded`, `.from_http_param`, `#to_query`, and `#to_urlencoded`.

```crystal
require "schema"

struct SearchUsersParams
  include Schema::Definition
  include Schema::Validation

  @[Schema::Param(key: "createdAfter", converter: Time::ISO8601Converter)]
  getter created_after : Time?

  getter role : String = "viewer"
  getter page : Int32 = 1
  getter tags : Array(String) = [] of String

  validate :role, in: ["viewer", "operator", "admin"], message: "Invalid role"
  validate :page, gte: 1, lte: 1000
end
```

### Annotations & Coercion Rules
- **`@[Schema::Param(key: "customKey", converter: Time::EpochConverter)]`**:
  Customizes parameter key or converter module (`Time::EpochConverter`, `Time::ISO8601Converter`, `Time::LocalConverter`, `Time::TimeConverter`).
- **`@[Schema::Definition::Scalar]`**:
  Marks types (`Bool`, `Char`, `Int8..64`, `UInt8..64`, `Float32/64`, `String`, `URI`, `Time`) that parse from a single string value.
- **Automatic 6-Case Key Matching**:
  Unless `@[Schema::Param(key: ...)]` is specified, scalar fields automatically match raw (`foo_bar`), `underscore`, `camelcase` (`FooBar`), `foo-bar`, `Foo-Bar`, and `fooBar`.
- **Nested Schemas, Arrays & Unions**:
  - Scalar arrays accept both `tags[]=a&tags[]=b` and `tags[0]=a&tags[1]=b`.
  - Nested non-scalar schema arrays require explicit indices: `items[0][name]=Alice&items[1][name]=Bob` (empty `items[][name]` raises `EmptyIndexForNonScalarArrayParamError`).

---

## 2. `Schema::Validation` — Declarative Predicates & Custom Validators

### Macro DSL
- `validate :field, <predicate>: <expected>, message: "..."`
- `use CustomValidatorClass` (subclasses of `Schema::Validator`)
- `predicates do ... end` (custom inline predicate definitions)

### 11 Built-In Predicates
| Predicate | Expected Argument Type | Meaning |
| :--- | :--- | :--- |
| `eq` | `T` | Equal to value |
| `exclude` | `Array(T) \| Range(B, E)` | Value must not be in collection/range |
| `gt` | `Comparable` | Strictly greater than (`>`) |
| `gte` | `Comparable` | Greater than or equal to (`>=`) |
| `in` | `Array(T) \| Range(B, E)` | Value must be included in collection/range |
| `lt` | `Comparable` | Strictly less than (`<`) |
| `lte` | `Comparable` | Less than or equal to (`<=`) |
| `presence` | `Bool` | Not `nil` and not `.empty?` (for strings/collections) |
| `match` | `Regex` | String matches regular expression |
| `required` | `Bool` | Not `nil` |
| `size` | `Int32 \| Range(Int32, Int32)` | `.size` matches exact length or range |

> [!WARNING]
> **Single `validate` Call Per Field Rule**:
> `validate :field, ...` stores options in `SCHEMA_VALIDATIONS[attribute] = options`. Calling `validate :age, gte: 18` followed by `validate :age, lte: 65` overwrites the `gte: 18` check! Always combine multiple predicates for the same field into a single call:
> ```crystal
> validate :age, gte: 18, lte: 65
> ```

### Custom `Schema::Validator`
```crystal
class PasswordConfirmationValidator < Schema::Validator
  getter :record, :field, :message

  def initialize(@record : SignupRequest)
    @field = :password_confirmation
    @message = "Password confirmation must match password"
  end

  def valid? : Array(Schema::Error)
    errors = [] of Schema::Error
    if @record.password != @record.password_confirmation
      errors << Schema::Error.new(@field, @message)
    end
    errors
  end
end
```


## Skill: `azu`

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


### Reference (azu/auth.md)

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


### Reference (azu/docs-index.md)

# Azu documentation

Generated by `scripts/sync_docs.py` from [azutoolkit/azu](https://github.com/azutoolkit/azu) `docs/` (default branch). Do not edit by hand.

Each page is on the portal at https://azutoolkit.org/docs/azu/ and in the repository at `docs/<page>.md`. In a project with `azu` installed the same page, at the installed version, is `lib/azu/docs/<page>.md`: read that one when it exists.

## Start

- [Overview](https://azutoolkit.org/docs/azu/): Typed request and response contracts, segment-tree routing and built-in real-time for Crystal web apps. (`docs/README.md`)

## Start here

- [Getting started](https://azutoolkit.org/docs/azu/tutorials/getting-started): Build a small Azu app in about 15 minutes: a validated endpoint, an HTML page, a test and the development dashboard. (`docs/tutorials/getting-started.md`)
- [Examples](https://azutoolkit.org/docs/azu/examples): The runnable apps in the repository's playground folder, what each one shows, and the command that starts it. (`docs/examples.md`)
- [Everything in the box](https://azutoolkit.org/docs/azu/explanation/features): What Azu ships today, grouped by what you are trying to do, with a link to the guide or reference for each. (`docs/explanation/features.md`)
- [FAQ and troubleshooting](https://azutoolkit.org/docs/azu/faq): Common questions, issues, and solutions when working with Azu. (`docs/faq.md`)
- [Migrate to 1.0](https://azutoolkit.org/docs/azu/how-to/migrate-to-1.0): Upgrade from Azu 0.9 to the current 1.x release. (`docs/how-to/migrate-to-1.0.md`)
- [Migrate to 0.6](https://azutoolkit.org/docs/azu/how-to/migrate-to-0.6): 0.6 makes an application a value: `Azu::App` owns a configuration and a router, and nothing starts when you `require "azu"`. (`docs/how-to/migrate-to-0.6.md`)

## Tutorials

- [Building a user API](https://azutoolkit.org/docs/azu/tutorials/building-a-user-api): Build a complete RESTful API for user management with type-safe endpoints, validation, and proper error handling. (`docs/tutorials/building-a-user-api.md`)
- [Working with databases](https://azutoolkit.org/docs/azu/tutorials/working-with-databases): Store the users of an API in SQLite with CQL, in the files azu new generates, with one transaction per request. (`docs/tutorials/working-with-databases.md`)
- [Adding WebSockets](https://azutoolkit.org/docs/azu/tutorials/adding-websockets): Add real-time features to your Azu application using WebSocket channels. (`docs/tutorials/adding-websockets.md`)
- [Building live components](https://azutoolkit.org/docs/azu/tutorials/building-live-components): Create real-time, interactive UI with Azu's live components, called Spark components. (`docs/tutorials/building-live-components.md`)
- [Testing your app](https://azutoolkit.org/docs/azu/tutorials/testing-your-app): Write tests for an Azu application: endpoints, request contracts, WebSocket channels and live components. (`docs/tutorials/testing-your-app.md`)
- [Deploying to production](https://azutoolkit.org/docs/azu/tutorials/deploying-to-production): Deploy an Azu application to a production environment. (`docs/tutorials/deploying-to-production.md`)
- [Build an agentic app](https://azutoolkit.org/docs/azu/tutorials/build-an-agentic-app): Build an app that AI agents use safely: MCP tools behind an agent gate, a durable approval run with a model step and compensations, a live status page, property checks, model checks and a simulation. (`docs/tutorials/build-an-agentic-app.md`)
- [Build a desktop app](https://azutoolkit.org/docs/azu/tutorials/build-a-desktop-app): Build a desktop app for macOS and Linux with the Azu CLI: pages in React, SQLite on the person's computer, a menu, a file dialog and an installer. (`docs/tutorials/build-a-desktop-app.md`)

## How-to guides

- [Create an endpoint](https://azutoolkit.org/docs/azu/how-to/endpoints/create-endpoint): Create type-safe HTTP endpoints in Azu. (`docs/how-to/endpoints/create-endpoint.md`)
- [Handle parameters](https://azutoolkit.org/docs/azu/how-to/endpoints/handle-parameters): Extract and work with request parameters. (`docs/how-to/endpoints/handle-parameters.md`)
- [Return different formats](https://azutoolkit.org/docs/azu/how-to/endpoints/return-different-formats): Return JSON, HTML, text, and other response formats. (`docs/how-to/endpoints/return-different-formats.md`)
- [Build Inertia pages](https://azutoolkit.org/docs/azu/how-to/endpoints/build-inertia-pages): Serve React, Vue or Svelte pages from Azu endpoints with Inertia, with typed props and validation errors on the form. (`docs/how-to/endpoints/build-inertia-pages.md`)
- [Publish your OpenAPI document](https://azutoolkit.org/docs/azu/how-to/api/publish-openapi): Serve your app's OpenAPI document, show it in Swagger UI, keep a copy in git that CI checks, and add what Azu cannot infer. (`docs/how-to/api/publish-openapi.md`)
- [Work with coding agents](https://azutoolkit.org/docs/azu/how-to/ai/work-with-coding-agents): Set an Azu project up for AI coding agents: AGENTS.md, the Azu MCP server in Claude Code or Cursor, request contracts offered to agents as tools and schemas, and azu verify as the last step. (`docs/how-to/ai/work-with-coding-agents.md`)
- [Mount an app under a prefix](https://azutoolkit.org/docs/azu/how-to/apps/mount-an-app): Serve a second Azu::App below a path of your app, link into it, guard it with middleware and test it. (`docs/how-to/apps/mount-an-app.md`)
- [Run several apps in one process](https://azutoolkit.org/docs/azu/how-to/apps/run-several-apps): Serve two Azu::App values on two ports from one program, stop one of them, and combine them with the include Azu facade. (`docs/how-to/apps/run-several-apps.md`)
- [Build and sign a desktop app](https://azutoolkit.org/docs/azu/how-to/native/build-and-sign): Build installers for macOS and Linux in CI, and sign and notarize the macOS app so that it opens on other computers. (`docs/how-to/native/build-and-sign.md`)
- [Publish updates for a desktop app](https://azutoolkit.org/docs/azu/how-to/native/publish-updates): Let an installed desktop app find, verify and install its next version with Azu::Native::Updater. (`docs/how-to/native/publish-updates.md`)
- [Use pages built to files in a desktop app](https://azutoolkit.org/docs/azu/how-to/native/use-built-pages): Give a desktop window to an app whose user interface is built to static files and talks to an Azu API. (`docs/how-to/native/use-built-pages.md`)
- [Validate requests](https://azutoolkit.org/docs/azu/how-to/validation/validate-requests): Add validation to your request contracts. (`docs/how-to/validation/validate-requests.md`)
- [Handle validation errors](https://azutoolkit.org/docs/azu/how-to/validation/handle-validation-errors): Handle and respond to validation errors in your Azu application. (`docs/how-to/validation/handle-validation-errors.md`)
- [Handle file uploads](https://azutoolkit.org/docs/azu/how-to/file-handling/handle-file-uploads): Accept and process file uploads in Azu. (`docs/how-to/file-handling/handle-file-uploads.md`)
- [Validate file types](https://azutoolkit.org/docs/azu/how-to/file-handling/validate-file-types): Validate uploaded file types for security. (`docs/how-to/file-handling/validate-file-types.md`)
- [Keep files on disk, S3 or Google Cloud Storage](https://azutoolkit.org/docs/azu/how-to/file-handling/store-files): Keep uploaded files in a directory while you develop and in S3, Cloudflare R2, MinIO or Google Cloud Storage in production, with the same code. (`docs/how-to/file-handling/store-files.md`)
- [Attach files to records](https://azutoolkit.org/docs/azu/how-to/file-handling/attach-files): Give a CQL model files with has_one_attached and has_many_attached: take an upload, show it, replace it, and list records without a query for each. (`docs/how-to/file-handling/attach-files.md`)
- [Upload straight to the storage service](https://azutoolkit.org/docs/azu/how-to/file-handling/upload-directly): Let the browser send a file straight to S3, Google Cloud Storage or the disk with Azu::Storage.direct_upload!, and attach it to a record by its signed id. (`docs/how-to/file-handling/upload-directly.md`)
- [Resize images](https://azutoolkit.org/docs/azu/how-to/file-handling/resize-images): Show smaller copies of uploaded images, made when they are first asked for. (`docs/how-to/file-handling/resize-images.md`)
- [Preview PDFs and videos](https://azutoolkit.org/docs/azu/how-to/file-handling/preview-files): Show an image of a PDF or a video, and read the size, duration or page count of kept files. (`docs/how-to/file-handling/preview-files.md`)
- [Serve kept files](https://azutoolkit.org/docs/azu/how-to/file-handling/serve-files): Mount Azu::Storage.app, link to kept files with signed addresses, and choose between sending the browser to the bucket and sending the file through the app. (`docs/how-to/file-handling/serve-files.md`)
- [Delete and copy files in jobs](https://azutoolkit.org/docs/azu/how-to/file-handling/storage-jobs): Delete and mirror kept files in JoobQ jobs with azu/storage/joobq, and sweep up the uploads nothing was ever attached to. (`docs/how-to/file-handling/storage-jobs.md`)
- [Handle errors gracefully](https://azutoolkit.org/docs/azu/how-to/errors/handle-errors-gracefully): Catch, format, log and report errors in your Azu application. (`docs/how-to/errors/handle-errors-gracefully.md`)
- [Create custom errors](https://azutoolkit.org/docs/azu/how-to/errors/create-custom-errors): Create custom error types for your Azu application. (`docs/how-to/errors/create-custom-errors.md`)
- [Debug exceptions](https://azutoolkit.org/docs/azu/how-to/errors/debug-exceptions): Read Azu's development exception page, open frames in your editor, find every error in the dev dashboard, and add likely causes and signals of your own. (`docs/how-to/errors/debug-exceptions.md`)
- [Create custom middleware](https://azutoolkit.org/docs/azu/how-to/middleware/create-custom-middleware): Write your own handlers. (`docs/how-to/middleware/create-custom-middleware.md`)
- [Add logging](https://azutoolkit.org/docs/azu/how-to/middleware/add-logging): Log requests and your own events in an Azu application. (`docs/how-to/middleware/add-logging.md`)
- [Use sessions](https://azutoolkit.org/docs/azu/how-to/middleware/use-sessions): Azu reads sessions through `Azu::SessionAdapter`, which the `session` shard fills. (`docs/how-to/middleware/use-sessions.md`)
- [Authenticate and authorize requests](https://azutoolkit.org/docs/azu/how-to/middleware/authenticate-and-authorize): Set up JWT, Bearer, or Authly authentication, declare role and scope rules on endpoints, and audit state-changing requests. (`docs/how-to/middleware/authenticate-and-authorize.md`)
- [Identify AI agents](https://azutoolkit.org/docs/azu/how-to/middleware/identify-agents): Let AI agents call your Azu app with tokens of their own, keep people's decisions for people with humans_only!, and accept agents acting for a person with require_delegation. (`docs/how-to/middleware/identify-agents.md`)
- [Protect forms and APIs](https://azutoolkit.org/docs/azu/how-to/middleware/protect-forms-and-apis): Add CSRF protection to forms and JavaScript calls, CORS to an API, a rate limit to the login, and the headers that matter behind a proxy. (`docs/how-to/middleware/protect-forms-and-apis.md`)
- [Render HTML templates](https://azutoolkit.org/docs/azu/how-to/templates/render-html-templates): Render HTML templates with Azu's Crinja template engine (Jinja2 syntax). (`docs/how-to/templates/render-html-templates.md`)
- [Use Vite](https://azutoolkit.org/docs/azu/how-to/templates/use-vite): Build an Azu app's scripts and styles with Vite, with hot module replacement in development and hashed files in production. (`docs/how-to/templates/use-vite.md`)
- [Enable hot reload](https://azutoolkit.org/docs/azu/how-to/templates/enable-hot-reload): See template changes without restarting the server during development. (`docs/how-to/templates/enable-hot-reload.md`)
- [Localize your app](https://azutoolkit.org/docs/azu/how-to/templates/localize-your-app): Translate pages and messages into several languages and serve each visitor in the one their browser asks for. (`docs/how-to/templates/localize-your-app.md`)
- [Create a WebSocket channel](https://azutoolkit.org/docs/azu/how-to/real-time/create-websocket-channel): Accept WebSocket connections with `Azu::Channel`. (`docs/how-to/real-time/create-websocket-channel.md`)
- [Broadcast messages](https://azutoolkit.org/docs/azu/how-to/real-time/broadcast-messages): Channels and Spark components exchange messages through topics of `Azu::PubSub`. (`docs/how-to/real-time/broadcast-messages.md`)
- [Build a live component](https://azutoolkit.org/docs/azu/how-to/real-time/build-live-component): A live component keeps its state on the server. (`docs/how-to/real-time/build-live-component.md`)
- [Stream server-sent events](https://azutoolkit.org/docs/azu/how-to/real-time/stream-server-sent-events): Push a live feed from an endpoint to the browser with server-sent events, fed by `Azu::PubSub` and resumed after a reconnect. (`docs/how-to/real-time/stream-server-sent-events.md`)
- [Stream a model's answer](https://azutoolkit.org/docs/azu/how-to/real-time/stream-a-model-answer): Show a model's answer while it is written, with server-sent events or in a Spark component, and stop paying for it when the reader leaves. (`docs/how-to/real-time/stream-a-model-answer.md`)
- [Let a model use your app](https://azutoolkit.org/docs/azu/how-to/real-time/let-a-model-use-your-app): Let a model use your app's own endpoints for the signed-in person, within limits, and ask the person before a call that cannot be taken back. (`docs/how-to/real-time/let-a-model-use-your-app.md`)
- [Create models](https://azutoolkit.org/docs/azu/how-to/database/create-models): Create CQL models that map to your database tables. (`docs/how-to/database/create-models.md`)
- [Run migrations](https://azutoolkit.org/docs/azu/how-to/database/run-migrations): Change the database with CQL migrations; azu db:migrate regenerates the schema file from it. (`docs/how-to/database/run-migrations.md`)
- [Query data](https://azutoolkit.org/docs/azu/how-to/database/query-data): Query data with CQL models. (`docs/how-to/database/query-data.md`)
- [Handle transactions](https://azutoolkit.org/docs/azu/how-to/database/handle-transactions): Use database transactions with CQL for atomic operations. (`docs/how-to/database/handle-transactions.md`)
- [Set up a memory cache](https://azutoolkit.org/docs/azu/how-to/caching/setup-memory-cache): The memory store is the default: with no configuration `Azu.cache` already stores up to 1000 entries for an hour each, evicting the least recently used. (`docs/how-to/caching/setup-memory-cache.md`)
- [Set up a Redis cache](https://azutoolkit.org/docs/azu/how-to/caching/setup-redis-cache): Make `Azu.cache` use Redis, so several processes or servers share one cache that survives restarts. (`docs/how-to/caching/setup-redis-cache.md`)
- [Run background jobs](https://azutoolkit.org/docs/azu/how-to/jobs/background-jobs): Enqueue work from an endpoint and process it in a separate worker process. (`docs/how-to/jobs/background-jobs.md`)
- [Run agent work durably](https://azutoolkit.org/docs/azu/how-to/jobs/run-agent-work-durably): Run an agent's multi-step work so it survives restarts, retries its steps, and waits for a person before it does anything that cannot be undone. (`docs/how-to/jobs/run-agent-work-durably.md`)
- [Send email](https://azutoolkit.org/docs/azu/how-to/mail/send-email): Write a mailer, send a message from an endpoint, test it, and deliver over SMTP in production. (`docs/how-to/mail/send-email.md`)
- [Receive email](https://azutoolkit.org/docs/azu/how-to/mail/receive-mail): Take mail from your own mail server, Postmark, SendGrid, Mailgun or Amazon SES, and keep each one in the database. (`docs/how-to/mail/receive-mail.md`)
- [Test endpoints](https://azutoolkit.org/docs/azu/how-to/testing/test-endpoints): Write specs for Azu endpoints with `Azu::Testing::Client`: requests, contracts, authentication, CSRF, redirects and time. (`docs/how-to/testing/test-endpoints.md`)
- [Test WebSockets](https://azutoolkit.org/docs/azu/how-to/testing/test-websockets): Test `Azu::Channel`s and Spark live components with `Azu::Testing`: messages, broadcasts, refusals and the Spark wire protocol. (`docs/how-to/testing/test-websockets.md`)
- [Simulate your app](https://azutoolkit.org/docs/azu/how-to/testing/simulate-your-app): Find a race condition with Azu Sim: write a scenario and an invariant, run seeds, replay the failing one, fix, and prove the fix. (`docs/how-to/testing/simulate-your-app.md`)
- [Guard behavior with contracts](https://azutoolkit.org/docs/azu/how-to/testing/guard-behavior-with-contracts): Write down what a service or endpoint promises, have every call check it, and see in review when a promise changes. (`docs/how-to/testing/guard-behavior-with-contracts.md`)
- [Optimize endpoints](https://azutoolkit.org/docs/azu/how-to/performance/optimize-endpoints): Make Azu endpoints faster. (`docs/how-to/performance/optimize-endpoints.md`)
- [Optimize database queries](https://azutoolkit.org/docs/azu/how-to/performance/optimize-database-queries): Improve database performance in an Azu application that uses CQL. (`docs/how-to/performance/optimize-database-queries.md`)
- [Monitor performance in development](https://azutoolkit.org/docs/azu/how-to/performance/monitor-performance): Record request, cache and component metrics with the performance monitor, and read them from code or as a report. (`docs/how-to/performance/monitor-performance.md`)
- [Use the dev dashboard](https://azutoolkit.org/docs/azu/how-to/performance/use-dev-dashboard): Mount the development dashboard with the performance monitor that fills it, open it, and find what each tab shows. (`docs/how-to/performance/use-dev-dashboard.md`)
- [Configure production](https://azutoolkit.org/docs/azu/how-to/deployment/configure-production): Configure your Azu application for production deployment. (`docs/how-to/deployment/configure-production.md`)
- [Deploy with Docker](https://azutoolkit.org/docs/azu/how-to/deployment/deploy-with-docker): Containerize your Azu application and run it with Docker. (`docs/how-to/deployment/deploy-with-docker.md`)
- [Scale horizontally](https://azutoolkit.org/docs/azu/how-to/deployment/scale-horizontally): Run several Azu processes behind one load balancer: keep shared state out of the process, give every process the same secrets, and let real-time traffic cross processes through Redis. (`docs/how-to/deployment/scale-horizontally.md`)
- [Shut down gracefully](https://azutoolkit.org/docs/azu/how-to/deployment/graceful-shutdown): See what happens to requests, streams and WebSockets when an Azu app is told to stop, and make a long-lived response cooperate. (`docs/how-to/deployment/graceful-shutdown.md`)
- [Enable HTTP/2](https://azutoolkit.org/docs/azu/how-to/deployment/enable-http2): Serve an Azu application over HTTP/2 on its TLS port. (`docs/how-to/deployment/enable-http2.md`)
- [Enable HTTP/3](https://azutoolkit.org/docs/azu/how-to/deployment/enable-http3): Serve an Azu application over HTTP/3 (QUIC), beside HTTP/1.1 and HTTP/2. Experimental. (`docs/how-to/deployment/enable-http3.md`)
- [Use feature flags](https://azutoolkit.org/docs/azu/how-to/deployment/use-feature-flags): Ship code behind a flag, turn it on for one account, roll it out by percentage, and remove the flag when it is done. (`docs/how-to/deployment/use-feature-flags.md`)
- [Inspect production from your machine](https://azutoolkit.org/docs/azu/how-to/deployment/inspect-production) (`docs/how-to/deployment/inspect-production.md`)

## Reference

- [App](https://azutoolkit.org/docs/azu/reference/api/app): `Azu::App`: an application as a value, with its configuration, router, handler chain and lifecycle; the `include Azu` facade and the `Azu` module functions. (`docs/reference/api/app.md`)
- [Router](https://azutoolkit.org/docs/azu/reference/api/router): `Azu::Router`: declare routes (verbs, `endpoint`, `ws`, `scope`, `mount`), how requests are matched, and what a request that matches no route gets. (`docs/reference/api/router.md`)
- [Endpoint](https://azutoolkit.org/docs/azu/reference/api/endpoint): Endpoints handle HTTP requests with type-safe request and response contracts: route macros, the helpers of `call`, request access and redirects. (`docs/reference/api/endpoint.md`)
- [Authentication and authorization](https://azutoolkit.org/docs/azu/reference/api/auth): `Azu::Auth`, `Azu::Access`, `Azu::RouteOptions`, and `Azu::Handler::Authentication`: principals, authenticators, role hierarchies, permissions, OAuth 2.0 scopes, and check-order guarantees. (`docs/reference/api/auth.md`)
- [Request](https://azutoolkit.org/docs/azu/reference/api/request): Request contracts define the expected shape of incoming request data and the validation rules it must pass. (`docs/reference/api/request.md`)
- [Response](https://azutoolkit.org/docs/azu/reference/api/response): Response objects define how endpoint results are rendered to clients: built-in types, errors, headers and status. (`docs/reference/api/response.md`)
- [Content negotiation](https://azutoolkit.org/docs/azu/reference/api/content-negotiation): One response type renders itself as HTML, JSON, XML or plain text, and the request's `Accept` header picks the format. (`docs/reference/api/content-negotiation.md`)
- [Streaming and server-sent events](https://azutoolkit.org/docs/azu/reference/api/streaming): Keep the connection open and write the body in pieces, as a chunked stream or as server-sent events. (`docs/reference/api/streaming.md`)
- [Error types](https://azutoolkit.org/docs/azu/reference/errors/error-types): Azu's built-in error types, the status each one answers with, and the body it is written as. (`docs/reference/errors/error-types.md`)
- [Built-in handlers](https://azutoolkit.org/docs/azu/reference/handlers/built-in): Every middleware handler Azu ships in `Azu::Handler`: what it does, its options and where it goes in the chain. (`docs/reference/handlers/built-in.md`)
- [Handler pipeline](https://azutoolkit.org/docs/azu/reference/api/handler-pipeline): Compose a chain of HTTP handlers with `Azu::HandlerPipeline`, and how it differs from the handler array an app starts with. (`docs/reference/api/handler-pipeline.md`)
- [Session adapter](https://azutoolkit.org/docs/azu/reference/api/session-adapter): The seam through which templates, the CSRF session token store and the test client reach your session library. (`docs/reference/api/session-adapter.md`)
- [OpenAPI](https://azutoolkit.org/docs/azu/reference/api/openapi): Generate an OpenAPI 3.1 document from your endpoint contracts, serve it, and know what it cannot describe. (`docs/reference/api/openapi.md`)
- [MCP tools](https://azutoolkit.org/docs/azu/reference/api/mcp): Azu::MCP: offer endpoints to AI agents as MCP tools, with the request contract as the tool's input schema and the route's access rules applied to every call. (`docs/reference/api/mcp.md`)
- [Agents](https://azutoolkit.org/docs/azu/reference/api/agents): Agent identity in Azu: Azu::Auth::Agent, delegated tokens (RFC 8693 act), humans_only! and require_delegation, Handler::AgentGate, agent tokens, and agents in OpenAPI, MCP and audit events. (`docs/reference/api/agents.md`)
- [Structured input](https://azutoolkit.org/docs/azu/reference/api/structured): Azu::Structured: read a model's JSON output (or any JSON from outside) into a request contract and check it with the contract's validate rules. (`docs/reference/api/structured.md`)
- [Runtime contracts](https://azutoolkit.org/docs/azu/reference/api/contracts): Azu::Contract: state what a method expects and ensures, check it on every call, and pin the text of every promise in a lockfile. (`docs/reference/api/contracts.md`)
- [Runs](https://azutoolkit.org/docs/azu/reference/api/runs): Azu::Runs: durable work of several steps on JoobQ workflows, with the principal that started it, a person's approval, and who may see it. (`docs/reference/api/runs.md`)
- [AI](https://azutoolkit.org/docs/azu/reference/api/ai): Azu::AI: ask Claude, OpenAI, Gemini, Grok or a model server of your own, get typed answers checked by a request contract, let the model use your endpoints, and fake the model in specs. (`docs/reference/api/ai.md`)
- [LLM calls](https://azutoolkit.org/docs/azu/reference/api/llm): Azu::LLM.call: account for each model call by the prompt's digest, tokens, time and outcome, and replay its answer when a run's step is retried. (`docs/reference/api/llm.md`)
- [Verify](https://azutoolkit.org/docs/azu/reference/api/verify): Azu::Verify: check the durable runs and the route access rules of an app without running them, the models step of azu verify. (`docs/reference/api/verify.md`)
- [Testing](https://azutoolkit.org/docs/azu/reference/api/testing): Drive an `Azu::App` in process from a spec: HTTP requests, typed calls, cookies, sessions, CSRF, time and WebSockets, with no socket. (`docs/reference/api/testing.md`)
- [Simulation](https://azutoolkit.org/docs/azu/reference/api/sim): Azu::Sim: scenarios, invariants, faults, the simulated client, database and job worker, the command line and the MCP tools of a simulation binary. (`docs/reference/api/sim.md`)
- [Flight Recorder](https://azutoolkit.org/docs/azu/reference/api/flight-recorder): Azu::FlightRecorder: a ring buffer of scrubbed requests and job triggers that is written out as a Replay Bundle when a request fails. (`docs/reference/api/flight-recorder.md`)
- [Channel](https://azutoolkit.org/docs/azu/reference/api/channel): Handle a WebSocket connection with `Azu::Channel`: callbacks, instance methods, origin checks, topics and shutdown. (`docs/reference/api/channel.md`)
- [PubSub](https://azutoolkit.org/docs/azu/reference/api/pubsub): The topic bus channels, Spark components and Presence share: subscribe, broadcast, the in-memory and Redis backends, and writing a backend of your own. (`docs/reference/api/pubsub.md`)
- [Presence](https://azutoolkit.org/docs/azu/reference/api/presence): Track who is in a topic across processes with `Azu::Presence`, and receive join and leave diffs. (`docs/reference/api/presence.md`)
- [Component](https://azutoolkit.org/docs/azu/reference/api/component): Static HTML with `Azu::Component` and live, server-rendered views with `Azu::Spark::Component`: declarations, lifecycle, socket, bindings and testing. (`docs/reference/api/component.md`)
- [Spark JavaScript client](https://azutoolkit.org/docs/azu/reference/spark-client): The browser half of Spark: serving the script, the connection lifecycle, event delivery, compressed frames, the client API, accessibility, patches, CSP and rehydration. (`docs/reference/spark-client.md`)
- [Spark benchmarks](https://azutoolkit.org/docs/azu/reference/spark-benchmarks): The Spark benchmark suite in `benchmark/spark/`: how to run it, what it measures and how to read and compare its results. (`docs/reference/spark-benchmarks.md`)
- [Configuration options](https://azutoolkit.org/docs/azu/reference/configuration/options): Every option of `Azu::Configuration`, with its type, default and environment variable. (`docs/reference/configuration/options.md`)
- [Spark configuration](https://azutoolkit.org/docs/azu/reference/configuration/spark): Every setting of Spark live views: its type, default, environment variable and meaning, and the signing secret rule. (`docs/reference/configuration/spark.md`)
- [Environments](https://azutoolkit.org/docs/azu/reference/configuration/environments): Exactly which Azu behaviours depend on the environment, and how to set and check it. (`docs/reference/configuration/environments.md`)
- [Azu::Env](https://azutoolkit.org/docs/azu/reference/configuration/env): The one place an application reads its environment: `.env` files, typed accessors and secrets. (`docs/reference/configuration/env.md`)
- [Declared infrastructure](https://azutoolkit.org/docs/azu/reference/configuration/infrastructure) (`docs/reference/configuration/infrastructure.md`)
- [Templates and Renderable](https://azutoolkit.org/docs/azu/reference/templates/renderable): How `Azu::Templates` finds, preloads, reloads and escapes templates, and how `Azu::Templates::Renderable#view` renders one with the request's variables. (`docs/reference/templates/renderable.md`)
- [Template engine](https://azutoolkit.org/docs/azu/reference/templates/engine): The syntax of Crinja, Azu's Jinja2-compatible template engine: variables, tags, inheritance, includes, macros, filters, tests and operators. (`docs/reference/templates/engine.md`)
- [Template helpers](https://azutoolkit.org/docs/azu/reference/templates/helpers): Azu's built-in template helpers: forms, links, endpoint URLs, assets, dates, numbers, HTML and internationalization. (`docs/reference/templates/helpers.md`)
- [Vite](https://azutoolkit.org/docs/azu/reference/templates/vite): The vite_tags template function and config.vite: tags from the Vite dev server in development and from the build manifest elsewhere. (`docs/reference/templates/vite.md`)
- [Cache](https://azutoolkit.org/docs/azu/reference/api/cache): The application cache: string values under keys, with a TTL, in memory or in Redis. (`docs/reference/api/cache.md`)
- [Redis](https://azutoolkit.org/docs/azu/reference/api/redis): The one Redis layer the cache, PubSub and Presence share: its config, pool, retries, health check and shutdown. (`docs/reference/api/redis.md`)
- [Instrumentation](https://azutoolkit.org/docs/azu/reference/api/instrumentation): Subscribe to cache operations, Redis calls and Spark component steps, and hook into an app's start, through `Azu::Instrumentation`. (`docs/reference/api/instrumentation.md`)
- [Clock](https://azutoolkit.org/docs/azu/reference/api/clock): The time source behind every TTL, window and token lifetime in Azu, and the fake clock that lets a spec move time instead of sleeping. (`docs/reference/api/clock.md`)
- [CQL bridge](https://azutoolkit.org/docs/azu/reference/api/cql-bridge): Build CQL models from request contracts, responses from models, and run each request in a CQL transaction. (`docs/reference/api/cql-bridge.md`)
- [JoobQ bridge](https://azutoolkit.org/docs/azu/reference/api/joobq-bridge): Carry the request id into JoobQ jobs, enqueue only after a successful response, and see a request's jobs on the exception page. (`docs/reference/api/joobq-bridge.md`)
- [Mail](https://azutoolkit.org/docs/azu/reference/api/mail): Azu::Mailer, Azu::Mail::Message and the SMTP, provider API, log and memory transports: what they accept, what they refuse and how delivery is configured. (`docs/reference/api/mail.md`)
- [Mailbox](https://azutoolkit.org/docs/azu/reference/api/mailbox): Azu::Mailbox: reads a raw email into its addresses, bodies and files, keeps each inbound mail once in the database, receives it over HTTP, routes it to your code, and its limits. (`docs/reference/api/mailbox.md`)
- [Storage](https://azutoolkit.org/docs/azu/reference/api/storage): Azu::Storage: where an app keeps files. The disk, memory, S3, Google Cloud Storage and mirror services, their methods, STORAGE_URL and the errors. (`docs/reference/api/storage.md`)
- [Storage records](https://azutoolkit.org/docs/azu/reference/api/storage-records): Azu::Storage::Blob and Attachment: rows that say what a kept file is called, what it is, and which record it belongs to, with the migration for their tables. (`docs/reference/api/storage-records.md`)
- [Inertia](https://azutoolkit.org/docs/azu/reference/api/inertia): Azu::Inertia: endpoints that answer with a page component and typed props, and the handler that speaks the rest of the Inertia protocol. (`docs/reference/api/inertia.md`)
- [Native apps](https://azutoolkit.org/docs/azu/reference/api/native): Azu::Native: run an Azu application as a native desktop app on macOS and Linux, without a network port. (`docs/reference/api/native.md`)
- [Feature flags](https://azutoolkit.org/docs/azu/reference/api/features): Azu::Features: feature flags with per-scope switches and percentage rollouts, decided by the environment, a memory or Redis store, and the definition. (`docs/reference/api/features.md`)
- [Tasks](https://azutoolkit.org/docs/azu/reference/api/tasks): Azu::AppTasks - work a person starts by name, from the terminal, the dev dashboard or a server. (`docs/reference/api/tasks.md`)
- [Dev tools](https://azutoolkit.org/docs/azu/reference/dev/azu-dev): What `require "azu/dev"` adds: the dev dashboard and performance monitor handlers, the metrics they share, the reporters, and the profiler, memory leak detector and benchmark helpers. (`docs/reference/dev/azu-dev.md`)
- [Remote dashboard](https://azutoolkit.org/docs/azu/reference/dev/remote-dashboard) (`docs/reference/dev/remote-dashboard.md`)
- [Database dashboard](https://azutoolkit.org/docs/azu/reference/database-dashboard): How the dev dashboard's Database tab records every SQL statement an Azu app runs, how to set it up with CQL, and how another ORM can feed it. (`docs/reference/database-dashboard.md`)
- [CQL API](https://azutoolkit.org/docs/azu/reference/database/cql-api): The CQL ORM as Azu apps use it: schemas, adapters, tables, models, CRUD, associations, callbacks, scopes, transactions and errors. (`docs/reference/database/cql-api.md`)
- [Query methods](https://azutoolkit.org/docs/azu/reference/database/query-methods): Every CQL model query method: retrieval, filtering, ordering, limits, selection, aggregates, joins, batches, bulk writes, locking and raw SQL. (`docs/reference/database/query-methods.md`)
- [Database validations](https://azutoolkit.org/docs/azu/reference/database/validations): The rules, messages, custom validators and lifecycle of CQL model validations (`CQL::ActiveRecord::Validations`). (`docs/reference/database/validations.md`)
- [Breaking changes](https://azutoolkit.org/docs/azu/reference/breaking-changes): The breaking changes between Azu versions, and how to migrate across each one. (`docs/reference/breaking-changes.md`)

## Concepts

- [Architecture overview](https://azutoolkit.org/docs/azu/explanation/architecture/overview): How the parts of Azu fit together: the app, the handler chain, the router, endpoints and the real-time layer. (`docs/explanation/architecture/overview.md`)
- [Apps, configuration and scope](https://azutoolkit.org/docs/azu/explanation/architecture/apps-and-scope): Why an Azu app is a value, how code finds the configuration of the app serving it, what each app owns and what the process shares, and what a mount is. (`docs/explanation/architecture/apps-and-scope.md`)
- [Request lifecycle](https://azutoolkit.org/docs/azu/explanation/architecture/request-lifecycle): An HTTP request passes through an Azu application in eight stages, from the socket to the response. (`docs/explanation/architecture/request-lifecycle.md`)
- [Endpoints](https://azutoolkit.org/docs/azu/explanation/concepts/endpoints): The concept of endpoints in Azu and how they provide a structured approach to handling HTTP requests. (`docs/explanation/concepts/endpoints.md`)
- [Requests, responses and contracts](https://azutoolkit.org/docs/azu/explanation/concepts/contracts): What Azu means by request, response and contract: a request and a response are structs, and the two an endpoint names are its contract. (`docs/explanation/concepts/contracts.md`)
- [Middleware](https://azutoolkit.org/docs/azu/explanation/concepts/middleware): Azu's middleware, called handlers, and how they enable cross-cutting concerns. (`docs/explanation/concepts/middleware.md`)
- [Real-time](https://azutoolkit.org/docs/azu/explanation/concepts/real-time): How Azu does real-time communication: WebSocket channels for your own message protocol, the PubSub bus that connects them, and Spark live components for server-rendered UI. (`docs/explanation/concepts/real-time.md`)
- [Components](https://azutoolkit.org/docs/azu/explanation/concepts/components): The ideas behind Azu's components. (`docs/explanation/concepts/components.md`)
- [Spark live views](https://azutoolkit.org/docs/azu/explanation/spark-live-views): Spark keeps server-rendered components in sync with the browser over a WebSocket, and sends back only the HTML that changed. (`docs/explanation/spark-live-views.md`)
- [Deterministic simulation](https://azutoolkit.org/docs/azu/explanation/simulation): How Azu Sim runs a whole app inside seeded, single-threaded universes, what it virtualizes, and where its limits are. (`docs/explanation/simulation.md`)
- [Type safety](https://azutoolkit.org/docs/azu/explanation/architecture/type-safety): Azu uses Crystal's type system so that the shape of every request, response and endpoint is checked when the application compiles. (`docs/explanation/architecture/type-safety.md`)
- [Performance design](https://azutoolkit.org/docs/azu/explanation/architecture/performance-design): What Azu does to keep the work per request small, what it does not do, and how to measure your own application. (`docs/explanation/architecture/performance-design.md`)
- [Request-path performance and concurrency](https://azutoolkit.org/docs/azu/explanation/request-path-performance) (`docs/explanation/request-path-performance.md`)

## Contributing

- [Development setup](https://azutoolkit.org/docs/azu/contributing/setup): How to get a working checkout of Azu, run its specs and checks, and try a change. (`docs/contributing/setup.md`)
- [Code standards](https://azutoolkit.org/docs/azu/contributing/standards): The conventions used in the Azu source. (`docs/contributing/standards.md`)
- [Documentation style](https://azutoolkit.org/docs/azu/contributing/docs-style): The rules every page under docs/ follows, and which block to use for what. (`docs/contributing/docs-style.md`)
- [Development roadmap](https://azutoolkit.org/docs/azu/contributing/roadmap): What is implemented and what is pending in Azu and the rest of the toolkit, and where contributions help most. (`docs/contributing/roadmap.md`)


### Reference (azu/endpoints-openapi-realtime.md)

# Azu Endpoints, OpenAPI 3.1, WebSockets (`Azu::Channel`), LiveView (`Azu::Spark`) & Testing

## 1. `Azu::App`, Server Limits & `config.api_defaults!`

- **Multiple Isolated Apps**: `Azu::App.new(config)` owns its own `Azu::Configuration` and `Azu::Router`. Sub-apps can be mounted via `router.mount "/prefix", sub_app`.
- **Connection Gate & Slowloris Defense (`server_limits.cr`)**:
  Lock-free `ConnectionGate` (`max_connections`), `header_timeout` (10s), `read_timeout` (30s), `write_timeout` (60s), and token-bucket `min_body_rate` (1024 B/s, answering `408 Request Timeout` on slow-body attacks).
- **`config.api_defaults!`**:
  - Sets `ErrorFormat::JsonEnvelope` (`{"error": {"code", "message", "details", "request_id"}}`).
  - Sets `require_json_content_type = true` (`415 unsupported_media_type` when body is sent without `Content-Type: application/json`).
  - Enables `router.method_not_allowed = true` (`405` with `Allow` header).
  - Disables method override and automatic HEAD wrapping.

---

## 2. `Azu::Request`, `Azu::Params` & Multipart Uploads

- `Azu::Request` includes `JSON::Serializable`, `URI::Params::Serializable`, and `Schema::Validation`.
- Use `Azu::Request::Empty` for endpoints that take no request body.
- `Azu::Params(Request)` merges path/query overrides into JSON payloads (`json_with_url_overrides`), enforces `upload.max_params` (1000), and streams multipart uploads into `0600` tempfiles (yielding every 80KB and cleaning up tempfiles in `ensure`).

---

## 3. `Azu::OpenAPI` 3.1 Document Generation

- Generate the OpenAPI 3.1 document from any `Azu::App`:
  ```crystal
  doc = Azu::OpenAPI.document(app, title: "My API", version: "1.0.0")
  ```
- Extracts request schemas from `Azu::Request` structs, response schemas from `Azu::Response::Json(T)` (where `T` includes `JSON::Serializable`), roles (`x-required-role`), security schemes, `summary`, `description`, `tags`, and `success_status`.

---

## 4. Real-Time WebSockets (`Azu::Channel`, `Azu::PubSub`, `Azu::Presence`)

```crystal
class ChatChannel < Azu::Channel
  ws "/ws/chat"

  def on_connect : Nil
    subscribe("room:lobby")
  end

  def on_message(message : String) : Nil
    Azu::PubSub.broadcast("room:lobby", message)
  end

  def on_close(code : HTTP::WebSocket::CloseCode?, message : String?) : Nil
    unsubscribe_all
  end
end
```

- Enforces CSWSH origin validation, `BoundedProtocol` frame size caps (`1009 MessageTooBig`), heartbeat pings (`30s`), and idle teardown (`90s`).
- `Azu::PubSub` supports in-memory (single process) and Redis backends (multi-instance horizontal scaling).

---

## 5. `Azu::Spark` LiveView Components

- Server-rendered stateful components synchronized over `/spark` WebSocket using SHA-256 DOM diff patching:
  - Declare `prop` and `state` (with `persist: true` for HMAC-signed state snapshots across reconnects using `SPARK_SECRET`).
  - Declare compile-time verified `event def` handlers bound with `**spark_click` / `**spark_change`.
  - Executes events sequentially in a single-fiber inbox per connection.
  - Embed in templates with `Azu::Spark.render(MyApp::CounterSpark)` and include `Azu::Spark.script_tag` (`/_spark/azu_spark.js`).

---

## 6. In-Process Testing (`Azu::Testing::Client`)

```crystal
require "spec"
require "azu"
require "azu/testing"

describe "Endpoints" do
  it "tests CSRF and rate limits with a fake clock" do
    clock = Azu::Clock::Fake.new
    client = Azu::Testing::Client.new(Azu::App.default, handlers, clock: clock).with_csrf

    response = client.post("/api/v1/queues", json: {"name" => "default", "concurrency" => 5})
    response.status_code.should eq 201

    clock.advance(15.minutes)
  end
end
```

---

## 7. Agents: MCP Tools (`azu/mcp`), Field Docs (`Azu::Doc`) & Structured Output (`Azu::Structured`)

Needs azu 1.7.0 or later. The reference pages for the installed version are `lib/azu/docs/reference/api/mcp.md`
and `lib/azu/docs/reference/api/structured.md`: read them there when they disagree with this summary.

**An endpoint as an MCP tool.** `require "azu/mcp"` is opt-in. Only endpoints that declare `mcp_tool` become tools.
The tool's input schema is the endpoint's request contract with its `validate` rules. A call goes through the router
like an HTTP request: the route's `requires:`, roles, `authorize` and contract validation all run, as the principal
that the handlers in front of the MCP handler authenticated.

```crystal
require "azu"
require "azu/mcp"

# CreatePostRequest: an Azu::Request with `getter title : String` and `validate title, presence: true, size: 3..80`.
# PostResponse: an Azu::Response that includes JSON::Serializable and renders `to_json`.
struct CreatePostEndpoint
  include Azu::Endpoint(CreatePostRequest, PostResponse)

  post "/posts"
  description "Publish a blog post"
  mcp_tool "create_post", idempotent: false

  def call : PostResponse
    content_type "application/json"
    PostResponse.new(create_post_request.title)
  end
end

app = Azu::App.default
handlers = [Azu::MCP::Handler.new(app, info: Azu::MCP::Info.new("blog", "1.0.0"))] of HTTP::Handler
app.server(app.default_handlers(handlers))
```

- `mcp_tool` takes `name`, `title`, `description` (default: the endpoint's `description`), and the hints
  `read_only` (default `true` for GET), `destructive` (default `true` for DELETE), `idempotent` and `open_world`.
- `arguments: {review: "number"}` lets the agent write `review` for the route's `:number`.
- `confirm: true` runs a call only when the handler's `approval` proc returns `true`.
- `Azu::MCP::Handler.new(app, info:, path: "/mcp", allowed_origins: [] of String, instructions: nil, approval: nil)`.
  It serves Streamable HTTP (POST JSON, no stream, no session) and refuses a foreign `Origin` with 403.
- An unknown argument is a tool error that names the accepted ones (`additionalProperties: false`).
- A refusal (status 400 or higher) comes back as `isError: true` with the response body, so the agent can correct
  the call.
- Tools only: no resources, prompts or SSE stream. Channels and WebSocket routes cannot be tools.

**Field descriptions.** `@[Azu::Doc("...")]` on a request field (or a `JSON::Serializable` field) is its
`description`, the same in the OpenAPI document, the MCP input schema and `Azu::Structured.schema`. Put one on every
field an agent fills in.

```crystal
struct WorkRequest
  include Azu::Request

  @[Azu::Doc("How long to wait for work, in seconds")]
  getter wait : Int32 = 20
end
```

**A model's JSON output, checked by a contract.** `Azu::Structured` (core, no extra require) reads JSON that did not
come from a request into an `Azu::Request` contract. It checks the same `validate` rules, so a value that passes is
one an endpoint would accept. It does not call a model. `Azu::Structured.schema(Triage)` is the JSON Schema to give
the model.

```crystal
struct Triage
  include Azu::Request

  getter severity : Int32
  getter summary : String

  validate severity, gte: 1, lte: 4
  validate summary, presence: true

  def initialize(@severity = 1, @summary = "")
  end
end

result = Azu::Structured.parse(Triage, %({"severity": 9, "summary": "Disk full"}))
result.ok?                    # => false
result.problems.map(&.field)  # => ["severity"]
```

`result.value` is `nil` unless every rule passed, and `value!` raises `Structured::Invalid`. `problems` is
JSON-serializable: send it back to the model as the reason to try again.

`Azu::MCP` is the server inside the app. The `azu-mcp` development server (`azu mcp setup`), which lets coding agents
read and build the project, is a different program.


## Skill: `azu-cli`

---
name: azu-cli
description: >-
  Create, generate, run, inspect, migrate, and manage Azu applications using the Azu CLI
  (azu new, azu init, azu generate, azu undo, azu dev, azu serve, azu routes, azu config,
  azu console, azu doctor, azu test, azu verify, azu context, azu commands,
  azu agents:init, azu mcp, azu db:*, azu jobs:*, azu runs:*, azu contracts:accept,
  azu joobq, azu session:*, azu openapi:*). Activate when running or troubleshooting azu CLI commands or code
  generators.
metadata:
  short-description: Scaffold, run, migrate, and inspect Azu apps via CLI
---

# Azu CLI (`azu`) Reference & Agent Guide

The `azu` CLI scaffolds projects, generates contract-aligned layers (models, migrations, endpoints, requests, services, pages, Spark live components, Auth, JoobQ jobs), manages CQL databases and JoobQ workers, exports/imports OpenAPI 3.1 specs, and provides a live terminal HUD.

- **All CLI Commands, Flags & Generators Reference**: Read [references/commands-and-generators.md](./references/commands-and-generators.md).
- **Every documentation page**, generated from the repository's `docs/`: read [references/docs-index.md](./references/docs-index.md). Each entry links the page on https://azutoolkit.org/docs/ and names its `docs/` path.

---

## 1. AI-Agent Rules (Mandatory)

1. **Start with what the project says about itself.** `azu context --json` reads the project's files (versions,
   database, models, routes, jobs, env names; never values) and `azu commands --json` lists every command with its
   options. Read those instead of guessing flags.
2. **Pass `--json` for one JSON document on stdout**; log lines go to stderr. Check the exit code first: `0` done,
   `1` it ran and failed, `2` the call was wrong (unknown option, bad value, a confirmation without `--yes`) and
   nothing changed. `--ui json` is something else: an NDJSON progress stream for `azu new`/`azu generate`.
3. **Never wait on a prompt.** Pass `--yes` to `azu new` and `azu generate`, and to a destructive command
   (`db:drop`, `db:reset`, `db:rollback`, `session:clear`) only when the change is intended; without a terminal and
   without `--yes` they end with exit code 2. Use `--dry-run` first where it exists, and `--check` on generators to
   type-check the project with the generated files before they are written.
4. **Finish with `azu verify --json`** (azu CLI v0.1.81 or later). It runs `format`, `compile`, `contracts`, `models`,
   `verified`, `lint` and `specs`, stopping at the first failure. `failed_step` names the step, and that step carries
   what to fix:
   - the files to format, or the compiler's file/line/message;
   - the contract `changes` (`spec_mutation`), the model `findings` (`check`, `subject`, `severity`), or the `verified`
     and lint `issues`;
   - the failing examples.

   `--skip STEP` leaves a step out. Then `shards build`.
5. **Use `azu version` and `azu help [command]`** (or `azu <command> --help`, which never runs the command):
   `azu --version` exits with code 2.
6. **Do not start `azu dev`, `azu console`, `azu joobq` or `azu connect` from a script**: they are screens for a person.
7. **Run commands from the project root** (where `shard.yml` lives).
8. **Never accept a changed promise yourself.** When the `contracts` step fails, a contract, a `validate` rule or the
   OpenAPI document changed. `azu contracts:accept` pins it in `azu.contracts.lock` only after a person has read the
   change. Fix a `models` error, or exempt it with a written reason (`@[Azu::Verify::Exempt(check, because:)]`).
9. **Durable runs from the terminal:** `azu runs:list|show|cancel` take `--json`. `runs:cancel` needs `--yes` without a
   terminal (`--dry-run` first). `runs:approve` asks a person `[y/N]`: an agent does not run it.
10. **Generate before you write.** Policies, model questions, durable runs, MCP tools and the page for people's agents have
    generators (section 2): they set up the gate, the worker and the specs once. Never print, log or commit an agent's
    token, and leave `AGENT_TOKEN` in `.env`.

---

## 2. Core Commands Quick Table

| Command | Purpose | Agent-Safe Invocation Example |
| :--- | :--- | :--- |
| `azu context` | The project from its files: versions, database, models, routes, jobs, env names | `azu context --json` |
| `azu commands` | Every command with its options, the generator and field types, the exit codes | `azu commands --json` |
| `azu new <name>` | Create a `web`, `api`, `cli` or `agentic` project (writes `AGENTS.md` and `CLAUDE.md`) | `azu new my_app --type web --db postgresql --yes --json` |
| `azu init` | Initialize generator directories in an existing project | `azu init --json` |
| `azu agents:init` | Write `AGENTS.md` and `CLAUDE.md` into an existing project; `--mcp` adds `.mcp.json` | `azu agents:init --dry-run --json` |
| `azu generate <type> <name>` (`g`) | Generate model, endpoint, request, service, page, spark, scaffold, etc. | `azu g scaffold post title:string body:text --check --yes --json` |
| `azu g policy\|ai\|run\|mcp_tool\|agents` | What agents and models use: who may do what, a checked model answer, a durable run, an MCP tool, a person's own agents | `azu g mcp_tool SearchPosts query:string --read-only --yes --json` |
| `azu undo` | Revert the files created by the last `azu generate` | `azu undo --dry-run --json` |
| `azu verify` | Format, compile, contracts, models, verified, lint and specs in one run, stopping at the first failure | `azu verify --json` |
| `azu contracts:accept` | Pin the app's promises in `azu.contracts.lock` after a person read the changes | `azu contracts:accept --dry-run --json` |
| `azu runs:*` | `runs:list`, `runs:show`, `runs:cancel`, `runs:approve`: the app's durable runs (azu/runs, Redis) | `azu runs:list --status running --json` |
| `azu test` (`t`) | Run `crystal spec` under the `test` environment | `azu test --json` |
| `azu routes` | List all routes, methods, endpoints, request & response types (compiles the app) | `azu routes --json` |
| `azu config` | Print effective app configuration with secrets masked | `azu config --json` |
| `azu doctor` | Read-only preflight check (Crystal, shards, DB, env, secrets, port) | `azu doctor --json` |
| `azu db:*` | `db:create`, `db:migrate`, `db:rollback`, `db:reset`, `db:seed`, `db:setup`, `db:status`, `db:data:migrate` | `azu db:status --json` |
| `azu jobs:*` | `jobs:worker`, `jobs:status`, `jobs:clear`, `jobs:retry`, `jobs:dlq`, `jobs:pause`, `jobs:resume`, `jobs:ui` | `azu jobs:status --json` |
| `azu dev` | Rebuild and restart on change with live Mission Control HUD | `azu dev` (a person's terminal) |
| `azu serve` (`s`) | Compile and run server, restarting on source/template changes | `azu serve` |
| `azu joobq` | Terminal dashboard for queues, workflows, retries, DLQ | `azu joobq` (a person's terminal; `azu jobs:status --json` for a script) |
| `azu connect` | Read-only SSH production HUD from a metric snapshot | `azu connect --ssh monitor@host --snapshot /run/azu/monitor.json` |
| `azu mcp` | Configure or run the native Azu Toolkit MCP server (`azu-mcp`, installed separately) | `azu mcp setup` |
| `azu session:*` | `session:setup` (`--backend cookie\|redis\|memory`), `session:clear` | `azu session:setup --backend redis --yes --json` |
| `azu openapi:*` | `openapi:export` (app -> JSON/YAML), `openapi:generate` (spec -> Crystal code) | `azu openapi:export --output openapi.json --json` |


### Reference (azu-cli/commands-and-generators.md)

# Azu CLI Commands & Generators Reference

## 1. `azu new <name>` Options

```bash
azu new blog --type web --db sqlite --yes --json
azu new shop --api --db postgresql --docker --yes --json
azu new tool --type cli --yes --json
azu new support --type agentic --yes --json
```

| Flag | Values / Default | Notes |
| :--- | :--- | :--- |
| `--type TYPE` | `web` (default), `api`, `cli`, `agentic` | `--api` is shorthand for `--type api`. `cli` has no server/DB/jobs/Docker. `agentic` (CLI 0.4.0) is a web app AI agents use for the people who sign in; see below |
| `--example` / `--no-example` | `on` (default) | `agentic`: the refunds example. `--no-example` leaves it out |
| `--db DATABASE` | `sqlite` (default), `postgresql` (`postgres`/`pg`), `mysql` | Start PostgreSQL/MySQL before running `azu db:setup` |
| `--test TEST` | `spec` (default), `minitest` | Test framework |
| `--docker` / `--no-docker` | `off` (default) | Generates `Dockerfile` and `.dockerignore` (`web` and `api` only) |
| `--ci CI` / `--no-ci` | `"GitHub Actions"` (default) or `"None"` | CI workflow |
| `--joobq` / `--no-joobq` | `on` (default for `web`/`api`) | Includes JoobQ background job setup |
| `--module MODULE` | PascalCase of `<name>` | Root Crystal module name |
| `--yes` | `off` | Skip interactive prompts |
| `--json` | `off` | One JSON document on stdout (implies the defaults, like `--yes`) |
| `--no-agents` | `off` | Skip `AGENTS.md` and `CLAUDE.md` (written by default) |
| `--ui MODE` | `rich`, `plain`, `json` | `json` is an NDJSON progress stream; also controlled by `AZU_UI`, `NO_COLOR`, `CI` |

### The `agentic` project type
Sign-in, a page where a person adds and revokes their AI agents (`/account/agents`), an MCP server at `/mcp`, durable
runs, and a working example: an agent asks for a refund, a model assesses it, the agent's person approves, a run issues it.
It needs Redis and a second process, `azu jobs:worker`. In production the example does not boot without `AI_API_KEY`.
`--no-joobq`, `--test minitest` and the Inertia frontends are refused.

### `.env` Loading Precedence
Loaded before every command except `new`, `init`, `help`, `version`, and `completion` (highest priority first):
1. Process `ENV`
2. `.env.local`
3. `.env.<CRYSTAL_ENV>`
4. `.env`

---

## 2. `azu generate` (`azu g`) Generators

Every generator accepts `--dry-run` (preview files/diffs without writing), `--check` (compile-check via `crystal build --no-codegen` before keeping files), `--yes`, `--force`, and `--api-only` / `--web-only`.

| Generator | Command Syntax | Generated Artifacts |
| :--- | :--- | :--- |
| `scaffold` | `azu g scaffold post title:string body:text published:bool [--spark]` | Model, migration, 5 endpoints, requests, services, pages & Jinja templates (or live `Spark` index when `--spark` is passed) |
| `api_resource` | `azu g api_resource product name:string price:float64` | Model, migration, 5 JSON API endpoints, requests, services, and JSON response structs |
| `model` | `azu g model user email:string:unique role:string` | `src/models/user.cr` + `src/db/migrations/<ts>_create_users.cr` |
| `endpoint` | `azu g endpoint posts index show create update destroy` | `src/endpoints/posts/<action>_endpoint.cr` |
| `request` | `azu g request post create title:string body:text` | `src/requests/posts/create_request.cr` with validations |
| `service` | `azu g service post create update destroy title:string` | `src/services/posts/<action>_service.cr` |
| `page` | `azu g page post index title:string` | `src/pages/posts/index_page.cr` + Jinja template (or JSON response in API mode) |
| `spark` | `azu g spark Counter count:int32 [--page]` | `src/components/counter_spark.cr`, spec, `src/initializers/spark.cr`, `SPARK_SECRET` in `.env` (and endpoint/page/template with `--page`) |
| `component` | `azu g component Badge label:string` | Static `Azu::Component` in `src/components/badge.cr` |
| `migration` | `azu g migration add_published_to_posts published:bool` | Timestamped CQL migration + schema registration |
| `data:migration` | `azu g data:migration backfill_user_roles` | Data migration run via `azu db:data:migrate` |
| `validator` | `azu g validator post_title` | Custom `Azu::Validator` / `Schema::Validator` class |
| `middleware` | `azu g middleware RateLimit` | `HTTP::Handler` skeleton in `src/middleware/` |
| `auth` | `azu g auth` | Sign-up, sign-in, sign-out, protected account page, encrypted session cookie, and login throttle |
| `channel` | `azu g channel chat` | `Azu::Channel` WebSocket endpoint |
| `mailer` | `azu g mailer User welcome password_reset` | `Azu::Mailer` with a method and Jinja templates per email, `src/initializers/mail.cr` (needs `azu/mail`, azu 1.6+) |
| `feature` | `azu g feature new_checkout --percentage 10` | A flag defined in `src/initializers/features.cr` (needs `azu/features`, azu 1.6+) |
| `job` | `azu g job EmailNotification user_id:int32 template:string` | A typed `JoobQ::Job` struct |
| `policy` | `azu g policy Post update destroy --owner user_id` | `src/policies/post_policy.cr` + spec: one question per name (`update?`). Every answer is no until its rule is written; `--owner` says yes to the person whose id is in that column |
| `ai` | `azu g ai TicketTriage severity:int32 summary:string` | `src/ai/ticket_triage.cr`: a question to a language model with a typed, checked answer; a spec that needs no key; `src/initializers/ai.cr` once |
| `run` | `azu g run Refund prepare confirm:approval issue` | `src/runs/refund_run.cr` + spec: a durable run; `name:approval` waits for a person; the runs worker in `src/worker.cr` once |
| `mcp_tool` | `azu g mcp_tool SearchPosts query:string --read-only` | An endpoint agents call as an MCP tool, with request, response and spec; the first one adds `/mcp`, the gate and one `AGENT_TOKEN` in `.env` |
| `agents` | `azu g agents` (no name) | `/account/agents`: people add and revoke their own agents, each with a token of its own; the `agents` table keeps digests only. Then `azu db:migrate` |
| `joobq` | `azu g joobq [--redis URL] [--queue NAME] [--workers N]` | JoobQ setup: initializer, configuration, worker |

### Spark Generator Constraints (`azu g spark` & `--spark`)
- Supported field types for `spark` / `--spark` are **required scalars**: `string`, `text`, `email`, `url`, `int32`/`integer`, `int64`, `float32`, `float64`/`float`, and `bool`/`boolean`.
- Nullable fields, dates, JSON, UUID, and relationships are rejected by `--spark`; generate a standard scaffold first and adapt the live component explicitly for complex types.

### Generators for Agents and Models (CLI 0.3.0; `agents` 0.4.0)
A refused generator writes nothing and says what to do first:
- `ai`, `run`, `mcp_tool`, `agents` and `--type agentic` need azu 1.25 or later (`version: ">= 1.25.0, < 2.0"`, then
  `shards update azu`); `run` also needs joobq 0.9 and the project's JoobQ setup (`azu g joobq`).
- `policy` needs a model of that name in `src/models/`. `--owner` must name one of its columns.
- `agents` is for a `web` project with sign-in: run `azu g auth` first.
- After `azu g agents`, the token of `mcp_tool` (`AGENT_TOKEN`) opens nothing: each person's agent has its own. An edited
  `src/initializers/agents.cr` is left alone, and the command says what to change.

**Never print, log or commit an agent's token.** `AGENT_TOKEN` stays in the git-ignored `.env`; do not read it back into a
chat, a spec or `.mcp.json`. The page of `azu g agents` shows a token once, to the person who created the agent. The specs
use an agent of their own (`spec/support/spec_agent.cr`).

In a project made with 0.3.0 or 0.3.1, check `PATHS` in `src/initializers/agents.cr`: it must hold `"/mcp/"` beside `"/mcp"`.


### Reference (azu-cli/docs-index.md)

# Azu CLI documentation

Generated by `scripts/sync_docs.py` from [azutoolkit/azu_cli](https://github.com/azutoolkit/azu_cli) `docs/` (default branch). Do not edit by hand.

Each page is on the portal at https://azutoolkit.org/docs/cli/ and in the repository at `docs/<page>.md`. The CLI is not a dependency of a project: for the installed version, `azu help <command>` and `azu commands --json` describe its commands and options.

## Start

- [Azu CLI](https://azutoolkit.org/docs/cli/): Build, inspect, and improve Azu applications from one terminal workspace. (`docs/README.md`)

## Getting Started

- [Installation](https://azutoolkit.org/docs/cli/getting-started/installation): Install the Azu CLI binary or build it from source, keep it up to date, and add shell completion. (`docs/getting-started/installation.md`)
- [Quickstart](https://azutoolkit.org/docs/cli/getting-started/quickstart): Create, run and extend your first Azu app in about 60 seconds. (`docs/getting-started/quickstart.md`)
- [An app AI agents use](https://azutoolkit.org/docs/cli/getting-started/agentic-app): Create an app that AI agents use for the people who sign in, and take a refund from an agent's request to a person's approval. (`docs/getting-started/agentic-app.md`)
- [A desktop app](https://azutoolkit.org/docs/cli/getting-started/desktop-app): Make a desktop app for macOS and Linux with azu new --native, work on it in its window, and build its installer. (`docs/getting-started/desktop-app.md`)
- [Project Structure](https://azutoolkit.org/docs/cli/getting-started/project-structure): Where everything lives in a generated Azu project, and the naming scheme the generators follow. (`docs/getting-started/project-structure.md`)
- [Generated UI and Navigation](https://azutoolkit.org/docs/cli/generators/ui): Build and customize generated daisyUI pages with automatic application navigation. (`docs/generators/ui.md`)
- [Terminal UI](https://azutoolkit.org/docs/cli/getting-started/terminal-ui): Navigate Azu's development dashboard, inspect live data, and keep your terminal under control. (`docs/getting-started/terminal-ui.md`)

## Command Reference

- [Overview](https://azutoolkit.org/docs/cli/command-reference/): Index of every Azu CLI command with a link to its page, the global options, environment variables and exit codes. (`docs/command-reference/README.md`)
- [azu new](https://azutoolkit.org/docs/cli/command-reference/azu-new): Create a new Azu project with the wizard or flags, covering project types, databases, Docker and CI, and the files it writes. (`docs/command-reference/azu-new.md`)
- [azu init](https://azutoolkit.org/docs/cli/command-reference/azu-init): Prepare an existing Crystal project for the Azu CLI by creating the directories the generators write to. (`docs/command-reference/azu-init.md`)
- [azu generate](https://azutoolkit.org/docs/cli/command-reference/azu-generate): Generate models, endpoints, requests, pages, services, migrations and whole CRUD scaffolds, previewed on a terminal and undoable with azu undo. (`docs/command-reference/azu-generate.md`)
- [azu dev](https://azutoolkit.org/docs/cli/command-reference/azu-dev): Run your app in development, rebuilding and restarting it on every source change, with a dashboard for builds, the CLI's commands, a console, requests, SQL, jobs and logs. (`docs/command-reference/azu-dev.md`)
- [azu connect](https://azutoolkit.org/docs/cli/command-reference/azu-connect): Look at production from your machine, read-only - the dev dashboard after an approval, or a HUD of metric snapshots. (`docs/command-reference/azu-connect.md`)
- [azu approve](https://azutoolkit.org/docs/cli/command-reference/azu-approve): Approve, with your SSH key, that somebody looks at the dev dashboard of a production app. (`docs/command-reference/azu-approve.md`)
- [azu mcp](https://azutoolkit.org/docs/cli/command-reference/azu-mcp): Connect coding assistants to the native Crystal Azu Toolkit MCP server with explicit workspace trust and reviewed changes. (`docs/command-reference/azu-mcp.md`)
- [azu joobq](https://azutoolkit.org/docs/cli/command-reference/azu-joobq): Inspect JoobQ queues, workflow steps, retries and dead letters from a bounded terminal dashboard. (`docs/command-reference/azu-joobq.md`)
- [azu serve](https://azutoolkit.org/docs/cli/command-reference/azu-serve): Compile and run the app with azu serve, restarting it when source or template files change. It is the older command beside azu dev. (`docs/command-reference/azu-serve.md`)
- [azu routes](https://azutoolkit.org/docs/cli/command-reference/azu-routes): List every route of the app with its method, path, endpoint, request and response types, as a card, a table or JSON. (`docs/command-reference/azu-routes.md`)
- [azu config](https://azutoolkit.org/docs/cli/command-reference/azu-config): Show the effective configuration of your app (server, TLS, templates, database, limits and more), with secrets masked. (`docs/command-reference/azu-config.md`)
- [azu console](https://azutoolkit.org/docs/cli/command-reference/azu-console): Open Crystal's interpreter with your app loaded, to run code against its models and configuration without starting the server. (`docs/command-reference/azu-console.md`)
- [azu doctor](https://azutoolkit.org/docs/cli/command-reference/azu-doctor): Check Crystal, shards, dependencies, the database, the environment, secrets and the port before you run the app. Read-only. (`docs/command-reference/azu-doctor.md`)
- [azu test](https://azutoolkit.org/docs/cli/command-reference/azu-test): Run the spec suite with crystal spec under the test environment, with a watch mode and name filters. (`docs/command-reference/azu-test.md`)
- [azu verify](https://azutoolkit.org/docs/cli/command-reference/azu-verify): Check that a change is done in one run - format, compile, contracts, models, verified types, lint and specs - with one JSON document for scripts and agents. (`docs/command-reference/azu-verify.md`)
- [azu db:*](https://azutoolkit.org/docs/cli/command-reference/azu-db): Create, migrate, roll back, reset, seed and inspect the database of a CQL project with the db:* commands. (`docs/command-reference/azu-db.md`)
- [azu jobs:*](https://azutoolkit.org/docs/cli/command-reference/azu-jobs): Run JoobQ workers and inspect or manage queues using the application's native JoobQ APIs. (`docs/command-reference/azu-jobs.md`)
- [azu mail:preview](https://azutoolkit.org/docs/cli/command-reference/azu-mail): List the application's mail previews (azu/mail), or build one in the terminal or to a file. (`docs/command-reference/azu-mail.md`)
- [azu storage:*](https://azutoolkit.org/docs/cli/command-reference/azu-storage): Add uploaded files to an application (azu/storage), see how many it keeps, and delete the ones no record has. (`docs/command-reference/azu-storage.md`)
- [azu mailbox:*](https://azutoolkit.org/docs/cli/command-reference/azu-mailbox): Take mail in an application (azu/mailbox), see what came and which mailbox took it, try a mail from a file, and delete old ones. (`docs/command-reference/azu-mailbox.md`)
- [azu runs:*](https://azutoolkit.org/docs/cli/command-reference/azu-runs): List, inspect, cancel and approve the application's durable runs (azu/runs) from the terminal. (`docs/command-reference/azu-runs.md`)
- [azu task](https://azutoolkit.org/docs/cli/command-reference/azu-task): List the tasks of your app and run one from the terminal. (`docs/command-reference/azu-task.md`)
- [azu native:build](https://azutoolkit.org/docs/cli/command-reference/azu-native-build): Build the installer of a desktop app with azu native:build, sign it, and choose which files it makes. (`docs/command-reference/azu-native-build.md`)
- [azu session:*](https://azutoolkit.org/docs/cli/command-reference/azu-session): Set up typed session storage with azu session:setup (cookie, Redis or memory), and clear Redis sessions with azu session:clear. (`docs/command-reference/azu-session.md`)
- [azu openapi:*](https://azutoolkit.org/docs/cli/command-reference/azu-openapi): Generate Crystal code from an OpenAPI 3.1 document with openapi:generate, and export the OpenAPI document of your app with openapi:export. (`docs/command-reference/azu-openapi.md`)
- [azu completion](https://azutoolkit.org/docs/cli/command-reference/azu-completion): Print a bash, zsh or fish completion script for azu, with its commands and generator names. (`docs/command-reference/azu-completion.md`)
- [azu update](https://azutoolkit.org/docs/cli/command-reference/azu-update): Update the Azu CLI in place to its latest release, or to a release you name, without cloning or building it yourself. (`docs/command-reference/azu-update.md`)
- [Scripts and AI agents](https://azutoolkit.org/docs/cli/command-reference/scripts-and-agents): Drive the Azu CLI from a script, a CI job or an AI agent with azu context, azu commands, the --json option and the exit codes. (`docs/command-reference/scripts-and-agents.md`)
- [Production Builds](https://azutoolkit.org/docs/cli/command-reference/building-for-production): Compile and package an Azu app for deployment. (`docs/command-reference/building-for-production.md`)

## Generators

- [Generators Overview](https://azutoolkit.org/docs/cli/generators/): What each azu generate type writes, how the files of one resource fit together, and where to read each generator in depth. (`docs/generators/README.md`)
- [Scaffold](https://azutoolkit.org/docs/cli/generators/scaffold): Generate a full CRUD resource in one command, with the model, migration, endpoints, requests, services, pages and templates. (`docs/generators/scaffold.md`)
- [Model](https://azutoolkit.org/docs/cli/generators/model): Generate CQL ActiveRecord models and their create-table migrations from name:type attributes, with the types, modifiers and references they accept. (`docs/generators/model.md`)
- [Endpoint](https://azutoolkit.org/docs/cli/generators/endpoint): Generate Azu endpoints for CRUD actions, web (pages and 303 redirects) or API (JSON), and see the Crystal they render to. (`docs/generators/endpoint.md`)
- [Request](https://azutoolkit.org/docs/cli/generators/request): Generate Azu::Request contracts per action, with the validations for create and update and the id for show, edit and destroy. (`docs/generators/request.md`)
- [Page](https://azutoolkit.org/docs/cli/generators/page): Generate the page response of a read action with its Jinja template, or a JSON response class in an API project. (`docs/generators/page.md`)
- [Service](https://azutoolkit.org/docs/cli/generators/service): Generate service classes for create, update and destroy, which save or delete the record a validated request describes. (`docs/generators/service.md`)
- [Middleware](https://azutoolkit.org/docs/cli/generators/middleware): Generate an HTTP::Handler for authentication, authorization, rate limiting, CORS, logging or your own logic, and what each one does as generated. (`docs/generators/middleware.md`)
- [Component](https://azutoolkit.org/docs/cli/generators/component): Generate an Azu::Component class with typed properties and a starter content block under src/components. (`docs/generators/component.md`)
- [Spark components and live scaffolds](https://azutoolkit.org/docs/cli/generators/spark): Generate typed Spark components and database-backed live CRUD with daisyUI, bounded paging, shared services and HTTP form fallbacks. (`docs/generators/spark.md`)
- [Custom Validator](https://azutoolkit.org/docs/cli/generators/custom-validator): Generate an Azu::Validator skeleton for a record, with a valid? method and the common checks to copy in. (`docs/generators/custom-validator.md`)
- [Migration](https://azutoolkit.org/docs/cli/generators/migration): Generate a CQL migration from its name, so create, add, remove, index and drop steps come out right, with the table registered in schema.cr. (`docs/generators/migration.md`)
- [Data Migration](https://azutoolkit.org/docs/cli/generators/data-migration): Generate a data migration that changes records rather than the schema, and run it with azu db:data:migrate. (`docs/generators/data-migration.md`)
- [Authentication](https://azutoolkit.org/docs/cli/generators/auth): Generate sign up, sign in, sign out and a protected account page for a web app, with an encrypted session cookie and login throttling. (`docs/generators/auth.md`)
- [Channel](https://azutoolkit.org/docs/cli/generators/channel): Generate an Azu::Channel, a WebSocket endpoint whose clients all receive every message any of them sends. (`docs/generators/channel.md`)
- [Mailer](https://azutoolkit.org/docs/cli/generators/mailer): Generate an Azu::Mailer with one method and a pair of Jinja templates per email. (`docs/generators/mailer.md`)
- [Mailbox](https://azutoolkit.org/docs/cli/generators/mailbox): Generate an Azu::Mailbox that processes the mail to an address, with its route and a spec. (`docs/generators/mailbox.md`)
- [Feature flag](https://azutoolkit.org/docs/cli/generators/feature): Define a feature flag in the project's features initializer. (`docs/generators/feature.md`)
- [JoobQ](https://azutoolkit.org/docs/cli/generators/joobq): Set up JoobQ background jobs in an existing project, and generate job classes with typed parameters that a worker runs. (`docs/generators/joobq.md`)
- [Policy](https://azutoolkit.org/docs/cli/generators/policy): Generate an Azu::Policy that says who may do what with one record, and answers no until you write a rule. (`docs/generators/policy.md`)
- [MCP tool](https://azutoolkit.org/docs/cli/generators/mcp-tool): Generate an endpoint that AI agents call as an MCP tool, behind a token. (`docs/generators/mcp-tool.md`)
- [Agents](https://azutoolkit.org/docs/cli/generators/agents): Generate a page where a signed-in person creates and revokes their own AI agents, each with a token of its own. (`docs/generators/agents.md`)
- [Model question](https://azutoolkit.org/docs/cli/generators/ai): Generate a question to a language model whose answer is checked before your code sees it. (`docs/generators/ai.md`)
- [Durable run](https://azutoolkit.org/docs/cli/generators/run): Generate a durable run - steps that survive a restart and can wait days for a person to decide. (`docs/generators/run.md`)
- [API Resource](https://azutoolkit.org/docs/cli/generators/api-resource): Generate a complete JSON API resource, with models, a migration, five endpoints, requests, services and response classes. (`docs/generators/api-resource.md`)
- [TypeScript client](https://azutoolkit.org/docs/cli/generators/client): Generate a TypeScript client of your app, with a typed method per endpoint, from the endpoints it declares. (`docs/generators/client.md`)

## Advanced

- [Configuration](https://azutoolkit.org/docs/cli/advanced/configuration): How your app is configured (.env files and environment variables) and the few variables the CLI itself reads. (`docs/advanced/configuration.md`)
- [Custom Tasks](https://azutoolkit.org/docs/cli/advanced/custom-tasks): Define tasks in src/tasks and run them from the terminal, the dashboard or a server. (`docs/advanced/custom-tasks.md`)
- [Mission-control architecture](https://azutoolkit.org/docs/cli/architecture/mission-control): How Azu's browser dashboard and terminal workspace share telemetry without sharing a process. (`docs/architecture/mission-control.md`)

## Help

- [Troubleshooting](https://azutoolkit.org/docs/cli/troubleshooting/): The errors azu prints most often, grouped by symptom, with the cause and the fix for each. (`docs/troubleshooting/README.md`)

