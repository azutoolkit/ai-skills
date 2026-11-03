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
