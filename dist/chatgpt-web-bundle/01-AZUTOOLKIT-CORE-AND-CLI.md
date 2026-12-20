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
- To query any of the 6 official Azu Toolkit GitBook documentation sites (`azu`, `azu-cli`, `cql`, `session`, `joobq`, `authly`) dynamically or fetch any `.md` page, run [scripts/ask_gitbook.sh](./scripts/ask_gitbook.sh).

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
- **Complete GitBook `.md` Sitemap & Live `?ask=` Querying**: Read [references/llms-sitemap.md](./references/llms-sitemap.md).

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


### Reference (azu/llms-sitemap.md)

# Azu

## Azu

- [Overview](https://azutopia.gitbook.io/azu/overview.md): Typed request and response contracts, segment-tree routing and built-in real-time for Crystal web apps.
- [Getting started](https://azutopia.gitbook.io/azu/start-here/getting-started.md): Build a small Azu app in about 15 minutes: a validated endpoint, an HTML page, a test and the development dashboard.
- [Examples](https://azutopia.gitbook.io/azu/start-here/examples.md): The runnable apps in the repository's playground folder, what each one shows, and the command that starts it.
- [Everything in the box](https://azutopia.gitbook.io/azu/start-here/features.md): What Azu ships today, grouped by what you are trying to do, with a link to the guide or reference for each.
- [FAQ and troubleshooting](https://azutopia.gitbook.io/azu/start-here/faq.md): Common questions, issues, and solutions when working with Azu.
- [Migrate to 0.6](https://azutopia.gitbook.io/azu/start-here/migrate-to-0.6.md): 0.6 makes an application a value: \`Azu::App\` owns a configuration and a router, and nothing starts when you \`require "azu"\`.
- [Building a user API](https://azutopia.gitbook.io/azu/tutorials/building-a-user-api.md): Build a complete RESTful API for user management with type-safe endpoints, validation, and proper error handling.
- [Working with databases](https://azutopia.gitbook.io/azu/tutorials/working-with-databases.md): Store the users of an API in SQLite with CQL, in the files azu new generates, with one transaction per request.
- [Adding WebSockets](https://azutopia.gitbook.io/azu/tutorials/adding-websockets.md): Add real-time features to your Azu application using WebSocket channels.
- [Building live components](https://azutopia.gitbook.io/azu/tutorials/building-live-components.md): Create real-time, interactive UI with Azu's live components, called Spark components.
- [Testing your app](https://azutopia.gitbook.io/azu/tutorials/testing-your-app.md): Write tests for an Azu application: endpoints, request contracts, WebSocket channels and live components.
- [Deploying to production](https://azutopia.gitbook.io/azu/tutorials/deploying-to-production.md): Deploy an Azu application to a production environment.
- [Create an endpoint](https://azutopia.gitbook.io/azu/how-to-guides/create-endpoint.md): Create type-safe HTTP endpoints in Azu.
- [Handle parameters](https://azutopia.gitbook.io/azu/how-to-guides/handle-parameters.md): Extract and work with request parameters.
- [Return different formats](https://azutopia.gitbook.io/azu/how-to-guides/return-different-formats.md): Return JSON, HTML, text, and other response formats.
- [Publish your OpenAPI document](https://azutopia.gitbook.io/azu/how-to-guides/publish-openapi.md): Serve your app's OpenAPI document, show it in Swagger UI, keep a copy in git that CI checks, and add what Azu cannot infer.
- [Mount an app under a prefix](https://azutopia.gitbook.io/azu/how-to-guides/mount-an-app.md): Serve a second Azu::App below a path of your app, link into it, guard it with middleware and test it.
- [Run several apps in one process](https://azutopia.gitbook.io/azu/how-to-guides/run-several-apps.md): Serve two Azu::App values on two ports from one program, stop one of them, and combine them with the include Azu facade.
- [Validate requests](https://azutopia.gitbook.io/azu/how-to-guides/validate-requests.md): Add validation to your request contracts.
- [Handle validation errors](https://azutopia.gitbook.io/azu/how-to-guides/handle-validation-errors.md): Handle and respond to validation errors in your Azu application.
- [Handle file uploads](https://azutopia.gitbook.io/azu/how-to-guides/handle-file-uploads.md): Accept and process file uploads in Azu.
- [Validate file types](https://azutopia.gitbook.io/azu/how-to-guides/validate-file-types.md): Validate uploaded file types for security.
- [Handle errors gracefully](https://azutopia.gitbook.io/azu/how-to-guides/handle-errors-gracefully.md): Catch, format, log and report errors in your Azu application.
- [Create custom errors](https://azutopia.gitbook.io/azu/how-to-guides/create-custom-errors.md): Create custom error types for your Azu application.
- [Debug exceptions](https://azutopia.gitbook.io/azu/how-to-guides/debug-exceptions.md): Read Azu's development exception page, open frames in your editor, find every error in the dev dashboard, and add likely causes and signals of your own.
- [Create custom middleware](https://azutopia.gitbook.io/azu/how-to-guides/create-custom-middleware.md): Write your own handlers.
- [Add logging](https://azutopia.gitbook.io/azu/how-to-guides/add-logging.md): Log requests and your own events in an Azu application.
- [Use sessions](https://azutopia.gitbook.io/azu/how-to-guides/use-sessions.md): Azu reads sessions through \`Azu::SessionAdapter\`, which the \`session\` shard fills.
- [Authenticate and authorize requests](https://azutopia.gitbook.io/azu/how-to-guides/authenticate-and-authorize.md): Set up JWT, Bearer, or Authly authentication, declare role and scope rules on endpoints, and audit state-changing requests.
- [Protect forms and APIs](https://azutopia.gitbook.io/azu/how-to-guides/protect-forms-and-apis.md): Add CSRF protection to forms and JavaScript calls, CORS to an API, a rate limit to the login, and the headers that matter behind a proxy.
- [Render HTML templates](https://azutopia.gitbook.io/azu/how-to-guides/render-html-templates.md): Render HTML templates with Azu's Crinja template engine (Jinja2 syntax).
- [Enable hot reload](https://azutopia.gitbook.io/azu/how-to-guides/enable-hot-reload.md): See template changes without restarting the server during development.
- [Localize your app](https://azutopia.gitbook.io/azu/how-to-guides/localize-your-app.md): Translate pages and messages into several languages and serve each visitor in the one their browser asks for.
- [Create a WebSocket channel](https://azutopia.gitbook.io/azu/how-to-guides/create-websocket-channel.md): Accept WebSocket connections with \`Azu::Channel\`.
- [Broadcast messages](https://azutopia.gitbook.io/azu/how-to-guides/broadcast-messages.md): Channels and Spark components exchange messages through topics of \`Azu::PubSub\`.
- [Build a live component](https://azutopia.gitbook.io/azu/how-to-guides/build-live-component.md): A live component keeps its state on the server.
- [Stream server-sent events](https://azutopia.gitbook.io/azu/how-to-guides/stream-server-sent-events.md): Push a live feed from an endpoint to the browser with server-sent events, fed by \`Azu::PubSub\` and resumed after a reconnect.
- [Define a schema](https://azutopia.gitbook.io/azu/how-to-guides/define-schema.md): Describe your database with CQL's schema DSL.
- [Create models](https://azutopia.gitbook.io/azu/how-to-guides/create-models.md): Create CQL models that map to your database tables.
- [Run migrations](https://azutopia.gitbook.io/azu/how-to-guides/run-migrations.md): Create and run database migrations with CQL.
- [Query data](https://azutopia.gitbook.io/azu/how-to-guides/query-data.md): Query data with CQL models.
- [Handle transactions](https://azutopia.gitbook.io/azu/how-to-guides/handle-transactions.md): Use database transactions with CQL for atomic operations.
- [Set up a memory cache](https://azutopia.gitbook.io/azu/how-to-guides/setup-memory-cache.md): The memory store is the default: with no configuration \`Azu.cache\` already stores up to 1000 entries for an hour each, evicting the least recently used.
- [Set up a Redis cache](https://azutopia.gitbook.io/azu/how-to-guides/setup-redis-cache.md): Make \`Azu.cache\` use Redis, so several processes or servers share one cache that survives restarts.
- [Run background jobs](https://azutopia.gitbook.io/azu/how-to-guides/background-jobs.md): Enqueue work from an endpoint and process it in a separate worker process.
- [Test endpoints](https://azutopia.gitbook.io/azu/how-to-guides/test-endpoints.md): Write specs for Azu endpoints with \`Azu::Testing::Client\`: requests, contracts, authentication, CSRF, redirects and time.
- [Test WebSockets](https://azutopia.gitbook.io/azu/how-to-guides/test-websockets.md): Test \`Azu::Channel\`s and Spark live components with \`Azu::Testing\`: messages, broadcasts, refusals and the Spark wire protocol.
- [Optimize endpoints](https://azutopia.gitbook.io/azu/how-to-guides/optimize-endpoints.md): Make Azu endpoints faster.
- [Optimize database queries](https://azutopia.gitbook.io/azu/how-to-guides/optimize-database-queries.md): Improve database performance in an Azu application that uses CQL.
- [Monitor performance in development](https://azutopia.gitbook.io/azu/how-to-guides/monitor-performance.md): Record request, cache and component metrics with the performance monitor, and read them from code or as a report.
- [Use the dev dashboard](https://azutopia.gitbook.io/azu/how-to-guides/use-dev-dashboard.md): Mount the development dashboard with the performance monitor that fills it, open it, and find what each tab shows.
- [Configure production](https://azutopia.gitbook.io/azu/how-to-guides/configure-production.md): Configure your Azu application for production deployment.
- [Deploy with Docker](https://azutopia.gitbook.io/azu/how-to-guides/deploy-with-docker.md): Containerize your Azu application and run it with Docker.
- [Scale horizontally](https://azutopia.gitbook.io/azu/how-to-guides/scale-horizontally.md): Run several Azu processes behind one load balancer: keep shared state out of the process, give every process the same secrets, and let real-time traffic cross processes through Redis.
- [Shut down gracefully](https://azutopia.gitbook.io/azu/how-to-guides/graceful-shutdown.md): See what happens to requests, streams and WebSockets when an Azu app is told to stop, and make a long-lived response cooperate.
- [App](https://azutopia.gitbook.io/azu/reference/app.md): \`Azu::App\`: an application as a value, with its configuration, router, handler chain and lifecycle; the \`include Azu\` facade and the \`Azu\` module functions.
- [Router](https://azutopia.gitbook.io/azu/reference/router.md): \`Azu::Router\`: declare routes (verbs, \`endpoint\`, \`ws\`, \`scope\`, \`mount\`), how requests are matched, and what a request that matches no route gets.
- [Endpoint](https://azutopia.gitbook.io/azu/reference/endpoint.md): Endpoints handle HTTP requests with type-safe request and response contracts: route macros, the helpers of \`call\`, request access and redirects.
- [Authentication and authorization](https://azutopia.gitbook.io/azu/reference/auth.md): \`Azu::Auth\`, \`Azu::Access\`, \`Azu::RouteOptions\`, and \`Azu::Handler::Authentication\`: principals, authenticators, role hierarchies, permissions, OAuth 2.0 scopes, and check-order guarantees.
- [Request](https://azutopia.gitbook.io/azu/reference/request.md): Request contracts define the expected shape of incoming request data and the validation rules it must pass.
- [Response](https://azutopia.gitbook.io/azu/reference/response.md): Response objects define how endpoint results are rendered to clients: built-in types, errors, headers and status.
- [Content negotiation](https://azutopia.gitbook.io/azu/reference/content-negotiation.md): One response type renders itself as HTML, JSON, XML or plain text, and the request's \`Accept\` header picks the format.
- [Streaming and server-sent events](https://azutopia.gitbook.io/azu/reference/streaming.md): Keep the connection open and write the body in pieces, as a chunked stream or as server-sent events.
- [Error types](https://azutopia.gitbook.io/azu/reference/error-types.md): Azu's built-in error types, the status each one answers with, and the body it is written as.
- [Built-in handlers](https://azutopia.gitbook.io/azu/reference/built-in.md): Every middleware handler Azu ships in \`Azu::Handler\`: what it does, its options and where it goes in the chain.
- [Handler pipeline](https://azutopia.gitbook.io/azu/reference/handler-pipeline.md): Compose a chain of HTTP handlers with \`Azu::HandlerPipeline\`, and how it differs from the handler array an app starts with.
- [Session adapter](https://azutopia.gitbook.io/azu/reference/session-adapter.md): The seam through which templates, the CSRF session token store and the test client reach your session library.
- [OpenAPI](https://azutopia.gitbook.io/azu/reference/openapi.md): Generate an OpenAPI 3.1 document from your endpoint contracts, serve it, and know what it cannot describe.
- [Testing](https://azutopia.gitbook.io/azu/reference/testing.md): Drive an \`Azu::App\` in process from a spec: HTTP requests, typed calls, cookies, sessions, CSRF, time and WebSockets, with no socket.
- [Channel](https://azutopia.gitbook.io/azu/reference/channel.md): Handle a WebSocket connection with \`Azu::Channel\`: callbacks, instance methods, origin checks, topics and shutdown.
- [PubSub](https://azutopia.gitbook.io/azu/reference/pubsub.md): The topic bus channels, Spark components and Presence share: subscribe, broadcast, the in-memory and Redis backends, and writing a backend of your own.
- [Presence](https://azutopia.gitbook.io/azu/reference/presence.md): Track who is in a topic across processes with \`Azu::Presence\`, and receive join and leave diffs.
- [Component](https://azutopia.gitbook.io/azu/reference/component.md): Static HTML with \`Azu::Component\` and live, server-rendered views with \`Azu::Spark::Component\`: declarations, lifecycle, socket, bindings and testing.
- [Spark JavaScript client](https://azutopia.gitbook.io/azu/reference/spark-client.md): The browser half of Spark: serving the script, the connection lifecycle, event delivery, compressed frames, the client API, accessibility, patches, CSP and rehydration.
- [Spark benchmarks](https://azutopia.gitbook.io/azu/reference/spark-benchmarks.md): The Spark benchmark suite in \`benchmark/spark/\`: how to run it, what it measures and how to read and compare its results.
- [Configuration options](https://azutopia.gitbook.io/azu/reference/options.md): Every option of \`Azu::Configuration\`, with its type, default and environment variable.
- [Spark configuration](https://azutopia.gitbook.io/azu/reference/spark.md): Every setting of Spark live views: its type, default, environment variable and meaning, and the signing secret rule.
- [Environments](https://azutopia.gitbook.io/azu/reference/environments.md): Exactly which Azu behaviours depend on the environment, and how to set and check it.
- [Azu::Env](https://azutopia.gitbook.io/azu/reference/env.md): The one place an application reads its environment: \`.env\` files, typed accessors and secrets.
- [Templates and Renderable](https://azutopia.gitbook.io/azu/reference/renderable.md): How \`Azu::Templates\` finds, compiles, reloads and escapes templates, and how \`Azu::Templates::Renderable#view\` renders one with the request's variables.
- [Template engine](https://azutopia.gitbook.io/azu/reference/engine.md): The syntax of Crinja, Azu's Jinja2-compatible template engine: variables, tags, inheritance, includes, macros, filters, tests and operators.
- [Template helpers](https://azutopia.gitbook.io/azu/reference/helpers.md): Azu's built-in template helpers: forms, links, endpoint URLs, assets, dates, numbers, HTML and internationalization.
- [Cache](https://azutopia.gitbook.io/azu/reference/cache.md): The application cache: string values under keys, with a TTL, in memory or in Redis.
- [Redis](https://azutopia.gitbook.io/azu/reference/redis.md): The one Redis layer the cache, PubSub and Presence share: its config, pool, retries, health check and shutdown.
- [Instrumentation](https://azutopia.gitbook.io/azu/reference/instrumentation.md): Subscribe to cache operations, Redis calls and Spark component steps, and hook into an app's start, through \`Azu::Instrumentation\`.
- [Clock](https://azutopia.gitbook.io/azu/reference/clock.md): The time source behind every TTL, window and token lifetime in Azu, and the fake clock that lets a spec move time instead of sleeping.
- [CQL bridge](https://azutopia.gitbook.io/azu/reference/cql-bridge.md): Build CQL models from request contracts, responses from models, and run each request in a CQL transaction.
- [Dev tools](https://azutopia.gitbook.io/azu/reference/azu-dev.md): What \`require "azu/dev"\` adds: the dev dashboard and performance monitor handlers, the metrics they share, the reporters, and the profiler, memory leak detector and benchmark helpers.
- [Database dashboard](https://azutopia.gitbook.io/azu/reference/database-dashboard.md): How the dev dashboard's Database tab records every SQL statement an Azu app runs, how to set it up with CQL, and how another ORM can feed it.
- [CQL API](https://azutopia.gitbook.io/azu/reference/cql-api.md): The CQL ORM as Azu apps use it: schemas, adapters, tables, models, CRUD, associations, callbacks, scopes, transactions and errors.
- [Query methods](https://azutopia.gitbook.io/azu/reference/query-methods.md): Every CQL model query method: retrieval, filtering, ordering, limits, selection, aggregates, joins, batches, bulk writes, locking and raw SQL.
- [Database validations](https://azutopia.gitbook.io/azu/reference/validations.md): The rules, messages, custom validators and lifecycle of CQL model validations (\`CQL::ActiveRecord::Validations\`).
- [Breaking changes](https://azutopia.gitbook.io/azu/reference/breaking-changes.md): The breaking changes between Azu versions, and how to migrate across each one.
- [Architecture overview](https://azutopia.gitbook.io/azu/concepts/overview.md): How the parts of Azu fit together: the app, the handler chain, the router, endpoints and the real-time layer.
- [Apps, configuration and scope](https://azutopia.gitbook.io/azu/concepts/apps-and-scope.md): Why an Azu app is a value, how code finds the configuration of the app serving it, what each app owns and what the process shares, and what a mount is.
- [Request lifecycle](https://azutopia.gitbook.io/azu/concepts/request-lifecycle.md): An HTTP request passes through an Azu application in eight stages, from the socket to the response.
- [Endpoints](https://azutopia.gitbook.io/azu/concepts/endpoints.md): The concept of endpoints in Azu and how they provide a structured approach to handling HTTP requests.
- [Contracts](https://azutopia.gitbook.io/azu/concepts/contracts.md): A contract is a type that states the shape of the data an endpoint takes or returns, so the compiler can check every use of it.
- [Middleware](https://azutopia.gitbook.io/azu/concepts/middleware.md): Azu's middleware, called handlers, and how they enable cross-cutting concerns.
- [Real-time](https://azutopia.gitbook.io/azu/concepts/real-time.md): How Azu does real-time communication: WebSocket channels for your own message protocol, the PubSub bus that connects them, and Spark live components for server-rendered UI.
- [Components](https://azutopia.gitbook.io/azu/concepts/components.md): The ideas behind Azu's components.
- [Spark live views](https://azutopia.gitbook.io/azu/concepts/spark-live-views.md): Spark keeps server-rendered components in sync with the browser over a WebSocket, in the spirit of Phoenix LiveView.
- [Type safety](https://azutopia.gitbook.io/azu/concepts/type-safety.md): Azu uses Crystal's type system so that the shape of every request, response and endpoint is checked when the application compiles.
- [Performance design](https://azutopia.gitbook.io/azu/concepts/performance-design.md): What Azu does to keep the work per request small, what it does not do, and how to measure your own application.
- [Request-path performance and concurrency](https://azutopia.gitbook.io/azu/concepts/request-path-performance.md)
- [Development setup](https://azutopia.gitbook.io/azu/contributing/setup.md): How to get a working checkout of Azu, run its specs and checks, and try a change.
- [Code standards](https://azutopia.gitbook.io/azu/contributing/standards.md): The conventions used in the Azu source.
- [Documentation style](https://azutopia.gitbook.io/azu/contributing/docs-style.md): The rules every page under docs/ follows, and which GitBook block to use for what.
- [Development roadmap](https://azutopia.gitbook.io/azu/contributing/roadmap.md): Where Azu is heading and where contributions help most.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/azu/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.


## Skill: `azu-cli`

---
name: azu-cli
description: >-
  Create, generate, run, inspect, migrate, and manage Azu applications using the Azu CLI
  (azu new, azu init, azu generate, azu undo, azu dev, azu serve, azu routes, azu config,
  azu console, azu doctor, azu test, azu verify, azu context, azu commands,
  azu agents:init, azu mcp, azu db:*, azu jobs:*, azu joobq, azu session:*,
  azu openapi:*). Activate when running or troubleshooting azu CLI commands or code
  generators.
metadata:
  short-description: Scaffold, run, migrate, and inspect Azu apps via CLI
---

# Azu CLI (`azu`) Reference & Agent Guide

The `azu` CLI scaffolds projects, generates contract-aligned layers (models, migrations, endpoints, requests, services, pages, Spark live components, Auth, JoobQ jobs), manages CQL databases and JoobQ workers, exports/imports OpenAPI 3.1 specs, and provides a live terminal HUD.

- **All CLI Commands, Flags & Generators Reference**: Read [references/commands-and-generators.md](./references/commands-and-generators.md).
- **Complete GitBook `.md` Sitemap & Live `?ask=` Querying**: Read [references/llms-sitemap.md](./references/llms-sitemap.md).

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
4. **Finish with `azu verify --json`** (azu CLI v0.1.76 or later): format, type check, lint (when ameba is installed) and specs, stopping at the
   first failure. `failed_step` names the step and that step carries the files, the compiler's file/line/message,
   the lint issues or the failing examples. Then `shards build`.
5. **Use `azu version` and `azu help [command]`** (or `azu <command> --help`, which never runs the command):
   `azu --version` exits with code 2.
6. **Do not start `azu dev`, `azu console`, `azu joobq` or `azu connect` from a script**: they are screens for a person.
7. **Run commands from the project root** (where `shard.yml` lives).

---

## 2. Core Commands Quick Table

| Command | Purpose | Agent-Safe Invocation Example |
| :--- | :--- | :--- |
| `azu context` | The project from its files: versions, database, models, routes, jobs, env names | `azu context --json` |
| `azu commands` | Every command with its options, the generator and field types, the exit codes | `azu commands --json` |
| `azu new <name>` | Create `web`, `api`, or `cli` project (writes `AGENTS.md` and `CLAUDE.md`) | `azu new my_app --type web --db postgresql --yes --json` |
| `azu init` | Initialize generator directories in an existing project | `azu init --json` |
| `azu agents:init` | Write `AGENTS.md` and `CLAUDE.md` into an existing project; `--mcp` adds `.mcp.json` | `azu agents:init --dry-run --json` |
| `azu generate <type> <name>` (`g`) | Generate model, endpoint, request, service, page, spark, scaffold, etc. | `azu g scaffold post title:string body:text --check --yes --json` |
| `azu undo` | Revert the files created by the last `azu generate` | `azu undo --dry-run --json` |
| `azu verify` | Format, type check, lint and specs in one run, stopping at the first failure | `azu verify --json` |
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
```

| Flag | Values / Default | Notes |
| :--- | :--- | :--- |
| `--type TYPE` | `web` (default), `api`, `cli` | `--api` is shorthand for `--type api`. `cli` has no server/DB/jobs/Docker |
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
| `joobq` | `azu g joobq [--redis URL] [--queue NAME] [--workers N]` | JoobQ setup: initializer, configuration, worker |

### Spark Generator Constraints (`azu g spark` & `--spark`)
- Supported field types for `spark` / `--spark` are **required scalars**: `string`, `text`, `email`, `url`, `int32`/`integer`, `int64`, `float32`, `float64`/`float`, and `bool`/`boolean`.
- Nullable fields, dates, JSON, UUID, and relationships are rejected by `--spark`; generate a standard scaffold first and adapt the live component explicitly for complex types.


### Reference (azu-cli/llms-sitemap.md)

# Azu CLI

## Azu CLI

- [Azu CLI](https://azutopia.gitbook.io/azu-cli/readme.md): Build, inspect, and improve Azu applications from one terminal workspace.
- [Installation](https://azutopia.gitbook.io/azu-cli/getting-started/installation.md): Build Azu CLI from source, check it, and add shell completion.
- [Quickstart](https://azutopia.gitbook.io/azu-cli/getting-started/quickstart.md): Create, run and extend your first Azu app in about 60 seconds.
- [Project Structure](https://azutopia.gitbook.io/azu-cli/getting-started/project-structure.md): Where everything lives in a generated Azu project, and the naming scheme the generators follow.
- [Generated UI and Navigation](https://azutopia.gitbook.io/azu-cli/getting-started/ui.md): Build and customize generated daisyUI pages with automatic application navigation.
- [Terminal UI](https://azutopia.gitbook.io/azu-cli/getting-started/terminal-ui.md): Navigate Azu's development dashboard, inspect live data, and keep your terminal under control.
- [Overview](https://azutopia.gitbook.io/azu-cli/command-reference/command-reference.md): Index of every Azu CLI command with a link to its page, the global options, environment variables and exit codes.
- [azu new](https://azutopia.gitbook.io/azu-cli/command-reference/azu-new.md): Create a new Azu project with the wizard or flags, covering project types, databases, Docker and CI, and the files it writes.
- [azu init](https://azutopia.gitbook.io/azu-cli/command-reference/azu-init.md): Prepare an existing Crystal project for the Azu CLI by creating the directories the generators write to.
- [azu generate](https://azutopia.gitbook.io/azu-cli/command-reference/azu-generate.md): Generate models, endpoints, requests, pages, services, migrations and whole CRUD scaffolds, previewed on a terminal and undoable with azu undo.
- [azu dev](https://azutopia.gitbook.io/azu-cli/command-reference/azu-dev.md): Run your app in development, rebuilding and restarting it on every source change, with a dashboard for builds, the CLI's commands, a console, requests, SQL, jobs and logs.
- [azu connect](https://azutopia.gitbook.io/azu-cli/command-reference/azu-connect.md): Monitor production from a local read-only HUD using verified SSH and sanitized metric snapshots.
- [azu joobq](https://azutopia.gitbook.io/azu-cli/command-reference/azu-joobq.md): Inspect JoobQ queues, workflow steps, retries and dead letters from a bounded terminal dashboard.
- [azu serve](https://azutopia.gitbook.io/azu-cli/command-reference/azu-serve.md): Compile and run the app with azu serve, restarting it when source or template files change. It is the older command beside azu dev.
- [azu routes](https://azutopia.gitbook.io/azu-cli/command-reference/azu-routes.md): List every route of the app with its method, path, endpoint, request and response types, as a card, a table or JSON.
- [azu config](https://azutopia.gitbook.io/azu-cli/command-reference/azu-config.md): Show the effective configuration of your app (server, TLS, templates, database, limits and more), with secrets masked.
- [azu console](https://azutopia.gitbook.io/azu-cli/command-reference/azu-console.md): Open Crystal's interpreter with your app loaded, to run code against its models and configuration without starting the server.
- [azu doctor](https://azutopia.gitbook.io/azu-cli/command-reference/azu-doctor.md): Check Crystal, shards, dependencies, the database, the environment, secrets and the port before you run the app. Read-only.
- [azu test](https://azutopia.gitbook.io/azu-cli/command-reference/azu-test.md): Run the spec suite with crystal spec under the test environment, with a watch mode and name filters.
- [azu db:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-db.md): Create, migrate, roll back, reset, seed and inspect the database of a CQL project with the db:\* commands.
- [azu jobs:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-jobs.md): Run JoobQ workers and inspect or manage queues using the application's native JoobQ APIs.
- [azu session:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-session.md): Set up typed session storage with azu session:setup (cookie, Redis or memory), and clear Redis sessions with azu session:clear.
- [azu openapi:\*](https://azutopia.gitbook.io/azu-cli/command-reference/azu-openapi.md): Generate Crystal code from an OpenAPI 3.1 document with openapi:generate, and export the OpenAPI document of your app with openapi:export.
- [azu completion](https://azutopia.gitbook.io/azu-cli/command-reference/azu-completion.md): Print a bash, zsh or fish completion script for azu, with its commands and generator names.
- [Production Builds](https://azutopia.gitbook.io/azu-cli/command-reference/building-for-production.md): Compile and package an Azu app for deployment.
- [Generators Overview](https://azutopia.gitbook.io/azu-cli/generators/generators.md): What each azu generate type writes, how the files of one resource fit together, and where to read each generator in depth.
- [Scaffold](https://azutopia.gitbook.io/azu-cli/generators/scaffold.md): Generate a full CRUD resource in one command, with the model, migration, endpoints, requests, services, pages and templates.
- [Model](https://azutopia.gitbook.io/azu-cli/generators/model.md): Generate CQL ActiveRecord models and their create-table migrations from name:type attributes, with the types, modifiers and references they accept.
- [Endpoint](https://azutopia.gitbook.io/azu-cli/generators/endpoint.md): Generate Azu endpoints for CRUD actions, web (pages and 303 redirects) or API (JSON), and see the Crystal they render to.
- [Request](https://azutopia.gitbook.io/azu-cli/generators/request.md): Generate Azu::Request contracts per action, with the validations for create and update and the id for show, edit and destroy.
- [Page](https://azutopia.gitbook.io/azu-cli/generators/page.md): Generate the page response of a read action with its Jinja template, or a JSON response class in an API project.
- [Service](https://azutopia.gitbook.io/azu-cli/generators/service.md): Generate service classes for create, update and destroy, which save or delete the record a validated request describes.
- [Middleware](https://azutopia.gitbook.io/azu-cli/generators/middleware.md): Generate an HTTP::Handler skeleton for authentication, authorization, rate limiting, CORS or logging, and what it does before you edit it.
- [Component](https://azutopia.gitbook.io/azu-cli/generators/component.md): Generate an Azu::Component class with typed properties and a starter content block under src/components.
- [Spark components and live scaffolds](https://azutopia.gitbook.io/azu-cli/generators/spark.md): Generate typed Spark components and database-backed live CRUD with daisyUI, bounded paging, shared services and HTTP form fallbacks.
- [Custom Validator](https://azutopia.gitbook.io/azu-cli/generators/custom-validator.md): Generate an Azu::Validator skeleton for a record, with a valid? method and the common checks to copy in.
- [Migration](https://azutopia.gitbook.io/azu-cli/generators/migration.md): Generate a CQL migration from its name, so create, add, remove, index and drop steps come out right, with the table registered in schema.cr.
- [Data Migration](https://azutopia.gitbook.io/azu-cli/generators/data-migration.md): Generate a data migration that changes records rather than the schema, and run it with azu db:data:migrate.
- [Authentication](https://azutopia.gitbook.io/azu-cli/generators/auth.md): Generate sign up, sign in, sign out and a protected account page for a web app, with an encrypted session cookie and login throttling.
- [Channel](https://azutopia.gitbook.io/azu-cli/generators/channel.md): Generate an Azu::Channel, a WebSocket endpoint whose clients all receive every message any of them sends.
- [Mailer](https://azutopia.gitbook.io/azu-cli/generators/mailer.md): Generate a Carbon message factory and an optional JoobQ delivery job with typed, serializable parameters.
- [JoobQ](https://azutopia.gitbook.io/azu-cli/generators/joobq.md): Set up JoobQ background jobs in an existing project, and generate job classes with typed parameters that a worker runs.
- [API Resource](https://azutopia.gitbook.io/azu-cli/generators/api-resource.md): Generate a complete JSON API resource, with models, a migration, five endpoints, requests, services and response classes.
- [Configuration](https://azutopia.gitbook.io/azu-cli/advanced/configuration.md): How your app is configured (.env files and environment variables) and the few variables the CLI itself reads.
- [Custom Tasks](https://azutopia.gitbook.io/azu-cli/advanced/custom-tasks.md): Add your own tasks to a generated project and run them with bin/tasks.
- [Mission-control architecture](https://azutopia.gitbook.io/azu-cli/advanced/mission-control.md): How Azu's browser dashboard and terminal workspace share telemetry without sharing a process.
- [Troubleshooting](https://azutopia.gitbook.io/azu-cli/help/troubleshooting.md): The errors azu prints most often, grouped by symptom, with the cause and the fix for each.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/azu-cli/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

