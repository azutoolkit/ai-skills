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
