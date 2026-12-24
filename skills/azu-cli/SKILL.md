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
