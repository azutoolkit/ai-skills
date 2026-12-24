# Azu CLI Commands & Generators Reference

## 1. `azu new <name>` Options

```bash
azu new blog --type web --db sqlite --yes --json
azu new shop --api --db postgresql --docker --yes --json
azu new tool --type cli --yes --json
azu new support --type agentic --yes --json
```

| Flag | Values / Default | Notes |
| :--- | :--- | :--- |
| `--type TYPE` | `web` (default), `api`, `cli`, `agentic` | `--api` is shorthand for `--type api`. `cli` has no server/DB/jobs/Docker. `agentic` (CLI 0.4.0) is a web app AI agents use for the people who sign in; see below |
| `--example` / `--no-example` | `on` (default) | `agentic`: the refunds example. `--no-example` leaves it out |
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

### The `agentic` project type
Sign-in, a page where a person adds and revokes their AI agents (`/account/agents`), an MCP server at `/mcp`, durable
runs, and a working example: an agent asks for a refund, a model assesses it, the agent's person approves, a run issues it.
It needs Redis and a second process, `azu jobs:worker`. In production the example does not boot without `AI_API_KEY`.
`--no-joobq`, `--test minitest` and the Inertia frontends are refused.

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
| `policy` | `azu g policy Post update destroy --owner user_id` | `src/policies/post_policy.cr` + spec: one question per name (`update?`). Every answer is no until its rule is written; `--owner` says yes to the person whose id is in that column |
| `ai` | `azu g ai TicketTriage severity:int32 summary:string` | `src/ai/ticket_triage.cr`: a question to a language model with a typed, checked answer; a spec that needs no key; `src/initializers/ai.cr` once |
| `run` | `azu g run Refund prepare confirm:approval issue` | `src/runs/refund_run.cr` + spec: a durable run; `name:approval` waits for a person; the runs worker in `src/worker.cr` once |
| `mcp_tool` | `azu g mcp_tool SearchPosts query:string --read-only` | An endpoint agents call as an MCP tool, with request, response and spec; the first one adds `/mcp`, the gate and one `AGENT_TOKEN` in `.env` |
| `agents` | `azu g agents` (no name) | `/account/agents`: people add and revoke their own agents, each with a token of its own; the `agents` table keeps digests only. Then `azu db:migrate` |
| `joobq` | `azu g joobq [--redis URL] [--queue NAME] [--workers N]` | JoobQ setup: initializer, configuration, worker |

### Spark Generator Constraints (`azu g spark` & `--spark`)
- Supported field types for `spark` / `--spark` are **required scalars**: `string`, `text`, `email`, `url`, `int32`/`integer`, `int64`, `float32`, `float64`/`float`, and `bool`/`boolean`.
- Nullable fields, dates, JSON, UUID, and relationships are rejected by `--spark`; generate a standard scaffold first and adapt the live component explicitly for complex types.

### Generators for Agents and Models (CLI 0.3.0; `agents` 0.4.0)
A refused generator writes nothing and says what to do first:
- `ai`, `run`, `mcp_tool`, `agents` and `--type agentic` need azu 1.25 or later (`version: ">= 1.25.0, < 2.0"`, then
  `shards update azu`); `run` also needs joobq 0.9 and the project's JoobQ setup (`azu g joobq`).
- `policy` needs a model of that name in `src/models/`. `--owner` must name one of its columns.
- `agents` is for a `web` project with sign-in: run `azu g auth` first.
- After `azu g agents`, the token of `mcp_tool` (`AGENT_TOKEN`) opens nothing: each person's agent has its own. An edited
  `src/initializers/agents.cr` is left alone, and the command says what to change.

**Never print, log or commit an agent's token.** `AGENT_TOKEN` stays in the git-ignored `.env`; do not read it back into a
chat, a spec or `.mcp.json`. The page of `azu g agents` shows a token once, to the person who created the agent. The specs
use an agent of their own (`spec/support/spec_agent.cr`).

In a project made with 0.3.0 or 0.3.1, check `PATHS` in `src/initializers/agents.cr`: it must hold `"/mcp/"` beside `"/mcp"`.
