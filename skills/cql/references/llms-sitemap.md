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
