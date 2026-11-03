# Azu CLI Commands & Generators Reference

## 1. `azu new <name>` Options

```bash
azu new blog --type web --db sqlite --yes --ui json
azu new shop --api --db postgresql --docker --yes --ui json
azu new tool --type cli --yes --ui json
```

| Flag | Values / Default | Notes |
| :--- | :--- | :--- |
| `--type TYPE` | `web` (default), `api`, `cli` | `--api` is shorthand for `--type api`. `cli` has no server/DB/jobs/Docker |
| `--db DATABASE` | `sqlite` (default), `postgresql` (`postgres`/`pg`), `mysql` | Start PostgreSQL/MySQL before running `azu db:setup` |
| `--test TEST` | `spec` (default), `minitest` | Test framework |
| `--docker` / `--no-docker` | `off` (default) | Generates `Dockerfile` and `.dockerignore` (`web` and `api` only) |
| `--ci CI` / `--no-ci` | `"GitHub Actions"` (default) or `"None"` | CI workflow |
| `--joobq` / `--no-joobq` | `on` (default for `web`/`api`) | Includes JoobQ background job setup |
| `--module MODULE` | PascalCase of `<name>` | Root Crystal module name |
| `--yes` | `off` | Skip interactive prompts |
| `--ui MODE` | `rich`, `plain`, `json` | Also controlled by `AZU_UI`, `NO_COLOR`, `CI` |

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
| `mailer` | `azu g mailer welcome user_email:string` | Carbon mailer + optional JoobQ delivery job |
| `joobq` | `azu g joobq email_delivery recipient:string` | Typed `JoobQ::Job` struct and queue wiring |

### Spark Generator Constraints (`azu g spark` & `--spark`)
- Supported field types for `spark` / `--spark` are **required scalars**: `string`, `text`, `email`, `url`, `int32`/`integer`, `int64`, `float32`, `float64`/`float`, and `bool`/`boolean`.
- Nullable fields, dates, JSON, UUID, and relationships are rejected by `--spark`; generate a standard scaffold first and adapt the live component explicitly for complex types.
