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
