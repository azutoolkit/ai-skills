# CQL ORM, Active Record, Data Mapper, Migrations & Postgres AsyncEngine

## Skill: `cql`

---
name: cql
description: >-
  Define database schemas, struct or class ActiveRecord models, type-safe queries,
  migrations, and PostgreSQL AsyncEngine connection pools with the CQL ORM (SQLite,
  PostgreSQL, MySQL, CockroachDB). Activate when working with CQL::Schema, CQL::Model,
  CQL::Query (where, joins, CTEs, window functions, upserts, row locks), CQL::Migrator,
  or CQL::Postgres::AsyncEngine.
metadata:
  short-description: CQL ORM models, typed queries, migrations, and Postgres
---

# CQL ORM & Native PostgreSQL Driver

CQL (`lib/cql`) is a multi-adapter (`Postgres`, `CockroachDB`, `SQLite`, `MySql`) Active Record ORM and type-safe query builder for Crystal that ships with a built-in, zero-dependency PostgreSQL v3.0/v3.2 wire-protocol driver (`CQL::Postgres::AsyncEngine`).

- **Models, Query DSL, Associations, Validations & Migrations**: Read [references/models-queries-migrations.md](./references/models-queries-migrations.md).
- **Native PostgreSQL Driver, `AsyncEngine`, `StatementCache`, Streaming, Pipelining & `COPY`**: Read [references/postgres-async-engine.md](./references/postgres-async-engine.md).
- **Complete GitBook `.md` Sitemap & Live `?ask=` Querying**: Read [references/llms-sitemap.md](./references/llms-sitemap.md).

---

## 1. Key Distinctions & Terminology

| Concept | API Entrypoint | Capabilities |
| :--- | :--- | :--- |
| `QueryBuilder(T)` | `Model.query` / `Model.where` | Typed model queries (`where { age >= 18 }`), `preload` / `includes`, scopes, `paginate`, `cursor_paginate`, `select_rows` (`Model::Row`) |
| `CQL::Query` | `AppDB.query` | Table-level SQL builder supporting CTEs (`with`, `with_recursive`), window functions (`window`), set operations (`union`, `intersect`, `except`), `full`/`cross` joins, and `lock(:update, skip_locked: true)` |
| `CQL::Model(Pk)` | `include CQL::ActiveRecord::Model(Int64)` | Struct or class mapping to a table (`Pk` in `Int32 \| Int64 \| UUID \| String`). Prefer **`struct`** for zero heap allocation |

---

## 2. Four Non-Negotiable CQL Guardrails

1. **`record.save!` vs `record.update!`**:
   On a `CQL::Model` instance, `record.update!(**attrs)` writes columns directly to the database **without** running validations, lifecycle callbacks, or optimistic locking! When validations, callbacks, or optimistic locking are required, mutate the properties and call `record.save!` (or `record.update_with_optimistic_lock!`).
2. **Partial Column Projections (`select_rows` -> `Model::Row`)**:
   Calling `Model.select(:id, :email).all` fails `DB::Serializable` when other non-nilable properties exist on a `struct` model. Always call `Model.select(:id, :email).select_rows`, which deserializes into the auto-generated nil-safe `Model::Row` struct (`DB::Serializable::NonStrict`).
3. **Column Nullability Defaults (`schema.table` vs `schema.alter`)**:
   - Inside `schema.table :users`, `column :name, String` defaults to **`null: false`**.
   - Inside `schema.alter :users`, `add_column :bio, String` defaults to **`null: true`**.
   Always pass `null: false` or `null: true` explicitly in `alter` migrations when required.
4. **Multi-Schema Migrator Isolation (`auto_sync: false` & `migration_namespace`)**:
   In production or multi-schema repositories, set `auto_sync: false` on `CQL::MigratorConfig` so runtime migrations do not rewrite schema `.cr` files on disk, and set `migration_namespace` to isolate migrations per database schema.


### Reference (cql/llms-sitemap.md)

# CQL

## Cql&#x20;

- [CQL Documentation](https://azutopia.gitbook.io/cql/readme.md): A type-safe query builder and Active Record ORM for Crystal on SQLite, PostgreSQL, MySQL and CockroachDB.
- [Installation](https://azutopia.gitbook.io/cql/installation.md): Add CQL and your database's driver to a Crystal project, then check that it connects.
- [Tutorials Overview](https://azutopia.gitbook.io/cql/tutorials/tutorials.md): Step-by-step lessons that build working projects, with the code and the output to expect at each step.
- [Your First CQL App](https://azutopia.gitbook.io/cql/getting-started/your-first-cql-app.md): Build a small SQLite app: connect, migrate, define models, query, validate and use a transaction.
- [Adding CQL to an Existing Project](https://azutopia.gitbook.io/cql/getting-started/adding-cql-to-existing-project.md): Add CQL to an app whose PostgreSQL database already has users and products tables, then move code over one query at a time.
- [Part 1: Project Setup](https://azutopia.gitbook.io/cql/building-a-blog/01-project-setup.md): Create the blog\_engine project, add CQL and connect it to SQLite.
- [Part 2: Database Schema](https://azutopia.gitbook.io/cql/building-a-blog/02-database-schema.md): Write the four migrations for users, categories, posts and comments, run them, and look at the schema file the migrator generates.
- [Part 3: Models and Relationships](https://azutopia.gitbook.io/cql/building-a-blog/03-models-and-relationships.md): Map the four tables to model classes, connect them with associations, and try them out.
- [Part 4: CRUD Operations](https://azutopia.gitbook.io/cql/building-a-blog/04-crud-operations.md): Build one script that creates, queries, updates and deletes blog records.
- [Part 5: Adding Features](https://azutopia.gitbook.io/cql/building-a-blog/05-adding-features.md): Add validations, callbacks and transactions, seed sample data, print statistics, and prepare for production.
- [How-to Overview](https://azutopia.gitbook.io/cql/how-to-guides/how-to.md): One task per page, with code you can copy.
- [Define a Model](https://azutopia.gitbook.io/cql/models/define-model.md): Map a class to a table by including CQL::ActiveRecord::Model(Pk), where Pk is the primary key type.
- [Add Validations](https://azutopia.gitbook.io/cql/models/add-validations.md): Declare rules with validate so CQL checks a record before it saves it.
- [Use Callbacks](https://azutopia.gitbook.io/cql/models/use-callbacks.md): Register methods that CQL runs before or after a record is validated, saved or deleted.
- [Use Timestamps](https://azutopia.gitbook.io/cql/models/timestamps.md): Record when each row was created and last updated with created\_at and updated\_at.
- [Implement Soft Deletes](https://azutopia.gitbook.io/cql/models/soft-delete.md): Mark records as deleted with a deleted\_at timestamp instead of removing their rows.
- [Add Optimistic Locking](https://azutopia.gitbook.io/cql/models/optimistic-locking.md): Stop a stale copy of a record from overwriting a newer update by checking a version column on every update.
- [Track Changes and Update Only Changed Columns](https://azutopia.gitbook.io/cql/models/dirty-tracking.md): Make a model remember its saved values, so it reports what changed and update! and save send only those columns.
- [Use UUID and ULID Primary Keys](https://azutopia.gitbook.io/cql/models/uuid-ulid-primary-keys.md): Key a model on a UUID or a ULID that CQL generates in your application before the INSERT.
- [Set Up Belongs To](https://azutopia.gitbook.io/cql/relationships/belongs-to.md): Declare belongs\_to on the model that holds the foreign key, such as a Comment with a post\_id.
- [Set Up Has One](https://azutopia.gitbook.io/cql/relationships/has-one.md): Declare has\_one on the model whose single related record holds the foreign key, such as a User with one Profile.
- [Set Up Has Many](https://azutopia.gitbook.io/cql/relationships/has-many.md): Declare has\_many on the model whose related records hold the foreign key, such as a User with many posts.
- [Set Up Many-to-Many](https://azutopia.gitbook.io/cql/relationships/many-to-many.md): Link two models through a join table, such as posts that have many tags and tags that have many posts.
- [Find Records](https://azutopia.gitbook.io/cql/querying/find-records.md): Look up model records by primary key or by attributes, and read single values without loading records.
- [Filter with Where Clauses](https://azutopia.gitbook.io/cql/querying/filter-records.md): Filter model queries with hash conditions, typed blocks and SQL fragments; every value is bound as a parameter.
- [Write Typed Queries](https://azutopia.gitbook.io/cql/querying/typed-where-dsl.md): Filter, order and join model queries with bare column names that the compiler checks.
- [Build Complex Queries](https://azutopia.gitbook.io/cql/querying/complex-queries.md): Combine conditions, subqueries, aggregates, grouping, joins and raw SQL in one query.
- [Create Query Scopes](https://azutopia.gitbook.io/cql/querying/scopes.md): Name reusable query fragments on a model with scope, then chain them like any query method.
- [Paginate Results](https://azutopia.gitbook.io/cql/querying/pagination.md): Split results into numbered pages with limit and offset, or with the built-in page helpers.
- [Use Cursor Pagination](https://azutopia.gitbook.io/cql/querying/cursor-pagination.md): Page through large or changing result sets by filtering past the last row seen instead of skipping rows with OFFSET.
- [Inspect Queries with to\_sql and explain](https://azutopia.gitbook.io/cql/querying/explain-and-to-sql.md): See the SQL and parameters a query will run, render it for another database, and ask the database for its execution plan.
- [Use CTEs and Recursive CTEs](https://azutopia.gitbook.io/cql/advanced-sql/ctes.md): Build WITH queries, recursive CTEs and subqueries in FROM on CQL::Query (AppDB.query); QueryBuilder and model classes do not have them.
- [Use Window Functions](https://azutopia.gitbook.io/cql/advanced-sql/window-functions.md): Add ROW\_NUMBER, running totals, LAG and other window functions to a CQL::Query (AppDB.query) with window; QueryBuilder and model classes do not have it.
- [Combine Queries with Set Operations](https://azutopia.gitbook.io/cql/advanced-sql/set-operations.md): Combine two CQL::Query objects with UNION, UNION ALL, INTERSECT and EXCEPT; the result is a CQL::CompoundQuery that runs like a query.
- [Use FULL and CROSS Joins](https://azutopia.gitbook.io/cql/advanced-sql/joins-full-cross.md): Add FULL JOIN and CROSS JOIN clauses to a CQL::Query (AppDB.query) with full and cross; on a QueryBuilder, reach them through with\_query.
- [Use Raw SQL Fragments Safely](https://azutopia.gitbook.io/cql/advanced-sql/raw-fragments.md): Write a piece of SQL by hand inside a query, such as a database function or a JSON operator, while every value stays a bound parameter.
- [Query JSON and Geospatial Columns](https://azutopia.gitbook.io/cql/advanced-sql/json-and-geo-predicates.md): Filter on values inside a JSON column and on distance from a point; every path, value and coordinate is bound as a parameter.
- [Create Records](https://azutopia.gitbook.io/cql/data-operations/create.md): Insert rows with save, create! or insert\_all, and know which of them validate.
- [Update Records](https://azutopia.gitbook.io/cql/data-operations/update.md): Change one record with save, write columns directly with update!, or update many rows with one statement.
- [Delete Records](https://azutopia.gitbook.io/cql/data-operations/delete.md): Delete one record with its callbacks, or many rows with one statement.
- [Upsert Records](https://azutopia.gitbook.io/cql/data-operations/upsert.md): Insert a row, or update the existing one when it collides with a unique key, with Insert#on\_conflict and Insert#upsert.
- [Use Transactions](https://azutopia.gitbook.io/cql/data-operations/transactions.md): Make several writes succeed or fail together, and nest savepoints.
- [Lock Rows](https://azutopia.gitbook.io/cql/data-operations/row-locking.md): Lock the rows a query reads with CQL::Query#lock, to claim jobs from a queue or to update a balance safely.
- [Create a Migration](https://azutopia.gitbook.io/cql/migrations/create-migration.md): Write a CQL::Migration(version) subclass with up and down; defining the class registers it with CQL::Migrator.
- [Run Migrations](https://azutopia.gitbook.io/cql/migrations/run-migrations.md): Build a migrator for your schema, apply the pending migrations, and check what has run.
- [Rollback Migrations](https://azutopia.gitbook.io/cql/migrations/rollback.md): Undo applied migrations by naming the version to go back to.
- [Add Columns](https://azutopia.gitbook.io/cql/migrations/add-columns.md): Add columns to an existing table with schema.alter, and give them defaults with a backfill or raw DDL.
- [Create Indexes](https://azutopia.gitbook.io/cql/migrations/indexes.md): Declare indexes with a new table, add them to existing tables in migrations, and check that queries use them.
- [Dump and Validate Your Schema](https://azutopia.gitbook.io/cql/migrations/schema-dump-and-validation.md): Generate a schema file from a live database, keep it in sync with migrations, and check that models still match it.
- [Configure CQL](https://azutopia.gitbook.io/cql/configuration/configure-cql.md): Configure CQL once, build the schema from that configuration, point models at the schema, then build the migrator.
- [Configure Database Connection](https://azutopia.gitbook.io/cql/configuration/database-connection.md): Point CQL at a database with a URL in CQL.configure; the URL scheme picks the adapter.
- [Set Up Connection Pooling](https://azutopia.gitbook.io/cql/configuration/connection-pooling.md): Size the pool each schema opens, watch it, and fix checkouts that time out.
- [Configure Multiple Environments](https://azutopia.gitbook.io/cql/configuration/environments.md): Run the same app against different databases and defaults in development, test and production.
- [Enable SSL Connections](https://azutopia.gitbook.io/cql/configuration/ssl.md): Encrypt and verify PostgreSQL and CockroachDB connections with config.ssl or sslmode in the URL.
- [Use CockroachDB](https://azutopia.gitbook.io/cql/configuration/cockroachdb.md): Connect CQL to CockroachDB through its PostgreSQL wire driver, and know what behaves differently from PostgreSQL.
- [Native PostgreSQL Driver](https://azutopia.gitbook.io/cql/native-postgresql-driver/postgres-native.md): CQL ships its own PostgreSQL wire-protocol driver; these guides use it for pooling, streaming, pipelining, COPY, TLS and connection poolers.
- [Use AsyncEngine and Its Connection Pool](https://azutopia.gitbook.io/cql/native-postgresql-driver/async-engine.md): CQL::Postgres::AsyncEngine runs CQL statements over the native driver on its own fiber-safe connection pool.
- [Run a Schema on the AsyncEngine's Pool](https://azutopia.gitbook.io/cql/native-postgresql-driver/schema-on-engine.md): Give a CQL::Schema a CQL::Postgres::EngineSource so models, queries, migrations, schema.transaction and schema.with\_connection use the AsyncEngine's pool without using(engine) on every statement.
- [Stream Large Results and Pipeline Statements](https://azutopia.gitbook.io/cql/native-postgresql-driver/streaming-and-pipelining.md): Stream big results a batch at a time instead of holding them in memory, and pipeline many small statements into one network round trip.
- [Bulk Load with COPY and Send Binary Parameters](https://azutopia.gitbook.io/cql/native-postgresql-driver/copy-and-binary-params.md): Load or export many rows with one COPY, and send the values of array and many-parameter statements in binary.
- [Configure TLS, Poolers, Timeouts and Transactions](https://azutopia.gitbook.io/cql/native-postgresql-driver/tls-and-poolers.md): Secure the connection, run behind a pooler such as PgBouncer, bound statement time, listen for notifications and tune transactions.
- [Enable Query Caching](https://azutopia.gitbook.io/cql/caching/query-cache.md): Cache expensive results and rendered fragments in a memory or Redis store, and drop them by key or by tag.
- [Configure Redis Cache](https://azutopia.gitbook.io/cql/caching/redis.md): Use Redis as the cache store so that every process shares the cached values.
- [Use Per-Request Caching](https://azutopia.gitbook.io/cql/caching/per-request.md): Count the statements each HTTP request runs so that repeated queries within one request show up.
- [Optimizing Queries in CQL](https://azutopia.gitbook.io/cql/performance/optimize-queries.md): Cut round trips, allocations and in-memory work: preload associations, select only the columns you need, and let the database count.
- [Avoid N+1 Queries](https://azutopia.gitbook.io/cql/performance/n-plus-one.md): Load associations and counts for a whole collection in a fixed number of queries, not one query per record.
- [Telemetry](https://azutopia.gitbook.io/cql/observability/telemetry.md): Subscribe to an event for every statement CQL runs, alert on slow ones, trace them, and watch transactions and the connection pool.
- [Profile Queries and Detect N+1](https://azutopia.gitbook.io/cql/observability/query-profiler.md): Turn on the CQL::Performance monitor to profile statements, find N+1 patterns, log SQL, and read health metrics and reports.
- [Monitor Performance](https://azutopia.gitbook.io/cql/observability/monitoring.md): Wire telemetry and the performance monitor into a production app: export metrics, count queries per request and expose a health check.
- [Set Up Test Databases and Factories](https://azutopia.gitbook.io/cql/testing/test-database.md): Point CQL at a separate database for specs, create its tables, clean it between examples, and build records with factories.
- [Fix Connection Errors](https://azutopia.gitbook.io/cql/troubleshooting/connection-errors.md): Find the connection error CQL printed, then apply its fix.
- [Fix Migration Errors](https://azutopia.gitbook.io/cql/troubleshooting/migration-errors.md): Find the error your migration raised, then apply its fix.
- [Fix Schema Mapping Errors](https://azutopia.gitbook.io/cql/troubleshooting/schema-mapping-errors.md): Run CQL's check that model getter types match the schema's columns, then fix each SchemaMappingError it raises.
- [Fix Validation Errors](https://azutopia.gitbook.io/cql/troubleshooting/validation-errors.md): Read why a record is invalid, handle the exception save raises, and fix validations that do not compile or do not run.
- [Reference Overview](https://azutopia.gitbook.io/cql/reference/reference.md): Exact signatures, options, defaults and error classes.
- [Quick Reference](https://azutopia.gitbook.io/cql/reference/quick-reference.md): The most used CQL calls, one line each, and the CQL-specific terms they use.
- [Configuration Reference](https://azutopia.gitbook.io/cql/reference/configuration.md): Every setting on CQL::Configure::Config, its default in each environment, its validation message and the URL parameter it becomes, plus the environment variables CQL reads.
- [Database Support](https://azutopia.gitbook.io/cql/reference/database-support.md): What each adapter supports and the SQL it generates, from the dialects in src/dialects/.
- [Error Codes](https://azutopia.gitbook.io/cql/reference/error-codes.md): Every error class CQL defines, what raises it, and its message.
- [Migration DSL Reference](https://azutopia.gitbook.io/cql/api-reference/migration-dsl.md): Every method of the migration class, the table builder, the alter-table builder, the migrator and its config, with defaults and the SQL they produce.
- [Validation Options Reference](https://azutopia.gitbook.io/cql/api-reference/validation-options.md): Every predicate the validate macro accepts, the value it takes, when it passes and its default message.
- [Callback Hooks Reference](https://azutopia.gitbook.io/cql/api-reference/callback-hooks.md): The ten lifecycle callback macros, the order they run in, and which persistence calls run them.
- [Explanation Overview](https://azutopia.gitbook.io/cql/explanation/explanation.md): How CQL works and why it is designed the way it is.
- [Active Record Pattern](https://azutopia.gitbook.io/cql/explanation/active-record-pattern.md): In the Active Record pattern a class wraps a table and each instance wraps one row, carrying both the data and the code that saves it. CQL's models follow it.
- [Repository Pattern](https://azutopia.gitbook.io/cql/explanation/repository-pattern.md): A repository puts all database access for one kind of record behind one object, so domain code works with plain objects that know nothing about storage.
- [Safety Guardrails](https://azutopia.gitbook.io/cql/explanation/safety-guardrails.md): How CQL makes the unsafe version of a query hard to write, and where the responsibility passes back to you.
- [How CQL Keeps Queries Fast](https://azutopia.gitbook.io/cql/explanation/performance-design.md): CQL keeps the work it adds to a query small: per-statement diagnostics are opt-in, results that never change are computed once, and the ActiveRecord layer reads the fewest rows.
- [Resources Overview](https://azutopia.gitbook.io/cql/resources/resources.md): Answers to common questions and how to contribute to CQL.
- [Frequently Asked Questions](https://azutopia.gitbook.io/cql/resources/faq.md): Short answers, each linking to the page that covers the task.
- [Contributing](https://azutopia.gitbook.io/cql/resources/contributing.md): How to report a bug, the checks CI runs, and the conventions a pull request is reviewed against.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
This site has an agentic ask interface you may use to query the documentation dynamically by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://azutopia.gitbook.io/cql/index.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.


### Reference (cql/models-queries-migrations.md)

# CQL Models, Query DSL, Associations & Migrations Reference

## 1. Schema & Struct Model Definition

```crystal
require "cql"

AppDB = CQL::Schema.define(:app_db, adapter: CQL::Adapter::Postgres, uri: ENV["DATABASE_URL"]) do
  table :accounts do
    primary :id, Int64, auto_increment: true
    column :email, String
    column :username, String
    column :role, String, default: "viewer"
    column :active, Bool, default: true
    timestamps
    index [:email], unique: true
  end
end

struct AccountRecord
  include CQL::Model(Int64)
  db_context schema: AppDB, table: :accounts

  property id : Int64?
  property email : String = ""
  property username : String = ""
  property role : String = "viewer"
  property active : Bool = true
  property created_at : Time = Time.utc
  property updated_at : Time = Time.utc

  validate :email, presence: true, match: /@/
  validate :username, presence: true, size: 3..30
end
```

### Model Features & Mixins
- **Associations**: `belongs_to :user, User, :user_id`, `has_one :profile, Profile, :user_id`, `has_many :posts, Post, :user_id`, `many_to_many :tags, Tag, join_through: PostTag`. Eager load with `User.preload(:posts)` or `User.includes(:posts)` to prevent N+1 queries.
- **Optimistic Locking**: `include CQL::ActiveRecord::OptimisticLocking` (uses `lock_version : Int32 = 1`).
- **Soft Deletes**: `include CQL::ActiveRecord::SoftDeletable` (uses `deleted_at : Time?`).
- **Dirty Tracking**: Automatically tracks changed attributes on `save` / `save!` so only modified columns are sent in `UPDATE`.
- **Azu Bridge**: `model.valid_or_422!` raises an Azu `422` validation error if `model.valid?` is false.

---

## 2. Typed Query DSL (`QueryBuilder` & `CQL::Query`)

```crystal
# Typed block filter on Model (uses generated AccountRecord::Columns):
admins = AccountRecord.where { (role == "admin") & (active == true) }
                      .order(created_at: :desc)
                      .limit(50)
                      .all

# Partial column projection into nil-safe AccountRecord::Row:
rows = AccountRecord.select(:id, :email).where(active: true).select_rows

# Cursor pagination (no OFFSET scan):
page = AccountRecord.where(active: true).cursor_paginate(after: cursor_id, limit: 50)

# Table-level CQL::Query for CTEs, Window Functions, Upserts & Row Locks:
locked = AppDB.query
  .from(:jobs)
  .where(status: "queued")
  .order(id: :asc)
  .limit(10)
  .lock(:update, skip_locked: true)
  .all(as: JobRecord)

# Upsert (ON CONFLICT DO UPDATE):
AppDB.insert
  .into(:accounts)
  .values(email: "ada@example.com", username: "ada", role: "admin")
  .on_conflict(:email)
  .do_update(role: "admin", updated_at: Time.utc)
  .commit
```

---

## 3. Migrations (`CQL::Migration(Version)` & `CQL::Migrator`)

```crystal
class AddMfaToAccounts < CQL::Migration(20261103010000_i64)
  def up
    schema.alter :accounts do
      add_column :mfa_enabled, Bool, null: false, default: false
      add_column :totp_secret, String, null: true
      create_index :idx_accounts_mfa, [:mfa_enabled]
    end
  end

  def down
    schema.alter :accounts do
      drop_index :idx_accounts_mfa
      drop_column :totp_secret
      drop_column :mfa_enabled
    end
  end
end
```

- Uses PostgreSQL `pg_advisory_xact_lock` (`MigrationLock`) and DDL transactions (unless `disable_ddl_transaction!` is called, e.g. for `CREATE INDEX CONCURRENTLY`).
- `schema.alter` snapshots in-memory table metadata via `on_rollback` so failed DDL restores in-memory schema state cleanly.
- Check migration readiness at boot with `migrator.ready?` (or `CQL::Migrator.ready?`).


### Reference (cql/postgres-async-engine.md)

# CQL Native PostgreSQL Wire Driver & `AsyncEngine`

CQL ships a built-in, dependency-free PostgreSQL v3.0/v3.2 wire-protocol driver (`CQL::Postgres::AsyncEngine`) alongside standard `crystal-db` pool support.

## 1. Running a Schema on `CQL::Postgres::AsyncEngine`

```crystal
engine = CQL::Postgres::AsyncEngine.new(
  uri: ENV["DATABASE_URL"],
  max_pool_size: 20,
  statement_cache_capacity: 128
)

AppDB.use_engine(engine) # Wraps engine in CQL::Postgres::EngineSource
```

- **Per-Session LRU Prepared Statement Cache (`StatementCache`)**: Caches server-prepared statements per connection and automatically evicts `CLOSE`d statements on capacity overflow.
- **Pool Sizing Guardrail**: `crystal-db`'s default pool is unbounded! Always set `max_pool_size` (e.g. `20`), `max_idle_pool_size` (e.g. `5..10`), `initial_pool_size=1`, `checkout_timeout=5.0`, and `connect_timeout=5.0`.

---

## 2. Streaming, Pipelining & Bulk `COPY`

### Cursor Row Streaming (`engine.stream`)
Streams large result sets in batches over a server portal without materializing the entire result in memory:
```crystal
engine.stream("SELECT id, payload FROM audit_events WHERE created_at < $1", [cutoff], batch_size: 500) do |row|
  # Process row by row with bounded memory
end
```

### Query Pipelining (`engine.pipeline`)
Batches multiple statements into a single network round-trip before flushing with `Sync`:
```crystal
results = engine.pipeline do |pipe|
  pipe.exec("UPDATE queues SET paused = true WHERE name = $1", ["default"])
  pipe.exec("INSERT INTO audit_events(action) VALUES ($1)", ["queue.pause"])
end
```

### Bulk `COPY` (`engine.copy_in` / `engine.copy_out`)
Loads or exports thousands of rows in a single `COPY ... FROM STDIN` / `TO STDOUT` stream.

