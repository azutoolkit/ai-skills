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
