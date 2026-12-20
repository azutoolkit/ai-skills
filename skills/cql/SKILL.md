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
- **Every documentation page**, generated from the repository's `docs/`: read [references/docs-index.md](./references/docs-index.md). Each entry links the page on https://azutoolkit.org/docs/ and names its `docs/` path, which is in `lib/cql/docs/` of a project at the installed version.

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
