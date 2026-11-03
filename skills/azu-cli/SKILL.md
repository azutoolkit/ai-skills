---
name: azu-cli
description: >-
  Create, generate, run, inspect, migrate, and manage Azu applications using the Azu CLI
  (azu new, azu init, azu generate, azu undo, azu dev, azu serve, azu routes, azu config,
  azu console, azu doctor, azu test, azu db:*, azu jobs:*, azu joobq, azu session:*,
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

## 1. AI-Agent Non-Interactive Rules (Mandatory)

1. **Always pass `--yes` and `--ui json` (or `--ui plain`)** when running `azu new` or `azu generate` from an AI agent or script so the CLI never waits on an interactive terminal wizard.
2. **Use `--dry-run` to preview files/diffs and `--check` to verify compilation** (`crystal build --no-codegen`) before writing generated files.
3. **Use `azu version` and `azu help [topic]`** — `azu --version` and `azu --help` are not supported and exit with an error.
4. **Use `azu routes --format json`** when inspecting routes programmatically.
5. **Run commands from the project root** (where `shard.yml` lives).

---

## 2. Core Commands Quick Table

| Command | Purpose | Agent-Safe Invocation Example |
| :--- | :--- | :--- |
| `azu new <name>` | Create `web`, `api`, or `cli` project | `azu new my_app --type web --db postgresql --yes --ui json` |
| `azu init` | Initialize generator directories in an existing project | `azu init --ui plain` |
| `azu generate <type> <name>` (`g`) | Generate model, endpoint, request, service, page, spark, scaffold, etc. | `azu g scaffold post title:string body:text --check --yes --ui json` |
| `azu undo` | Revert the files created by the last `azu generate` | `azu undo --ui plain` |
| `azu dev` | Rebuild and restart on change with live Mission Control HUD | `azu dev` (interactive terminal) |
| `azu serve` (`s`) | Compile and run server, restarting on source/template changes | `azu serve` |
| `azu routes` | List all routes, methods, endpoints, request & response types | `azu routes --format json` |
| `azu config` | Print effective app configuration with secrets masked | `azu config --ui plain` |
| `azu doctor` | Read-only preflight check (Crystal, shards, DB, env, secrets, port) | `azu doctor --ui json` |
| `azu test` (`t`) | Run `crystal spec` under the `test` environment | `azu test --ui plain` |
| `azu db:*` | `db:create`, `db:migrate`, `db:rollback`, `db:reset`, `db:seed`, `db:setup`, `db:status`, `db:data:migrate` | `azu db:migrate --ui plain` |
| `azu jobs:*` | `jobs:worker`, `jobs:status`, `jobs:clear`, `jobs:retry`, `jobs:ui` | `azu jobs:status --ui json` |
| `azu joobq` | Bounded terminal dashboard for queues, workflows, retries, DLQ | `azu joobq` |
| `azu connect` | Read-only SSH production HUD with sanitized metric snapshots | `azu connect user@host` |
| `azu session:*` | `session:setup` (`cookie`, `redis`, `memory`), `session:clear` | `azu session:setup --store redis --yes` |
| `azu openapi:*` | `openapi:export` (app -> JSON/YAML), `openapi:generate` (spec -> Crystal code) | `azu openapi:export --output openapi.json` |
