# Azu Toolkit AI Skills (`azutoolkit/ai-skills`)

Official multi-agent AI skills, architectural blueprints, documentation indexes generated from each project's repository, and production guardrails for the **Crystal & Azu Toolkit Ecosystem**.

Compatible out of the box with:
- **Claude Code** (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `~/.claude/skills/`)
- **OpenAI Codex CLI & ChatGPT Desktop/App** (`.codex-plugin/plugin.json`, `agents/openai.yaml`, `~/.codex/skills/`)
- **ChatGPT Web Projects & Custom GPTs** (`dist/chatgpt-web-bundle/`)
- **Google Antigravity** (`plugin.json`, `~/.gemini/config/skills/`)
- **Cursor, Windsurf & GitHub Copilot** (`rules/AGENTS.md`)

---

## 📦 Included Skills (15 Skills)

### Tier 1: Ecosystem Router & Live Documentation
| Skill | Description |
|-------|-------------|
| [`azutoolkit`](skills/azutoolkit/SKILL.md) | Master router across all 6 Azu libraries, Crystal concurrency/type/macro idioms, `Schema` validation & definition rules, and the documentation reader (`scripts/read_docs.sh`). |

### Tier 2: Core Library Skills (1:1 with Official Documentation)
| Skill | Documentation Site | Description |
|-------|--------------------|-------------|
| [`azu`](skills/azu/SKILL.md) | [azutoolkit.org/docs/azu](https://azutoolkit.org/docs/azu/) | Type-safe HTTP `Endpoint(Request, Response)` structs, middleware pipeline, `Azu::Auth` RBAC/scopes/MFA/challenge-response, `Azu::Spark` LiveView, `Azu::Channel` WebSockets, OpenAPI 3.1, AI agents (`Handler::AgentGate`, MCP tools, delegation), runtime contracts, and `azu/verify`. |
| [`azu-cli`](skills/azu-cli/SKILL.md) | [azutoolkit.org/docs/cli](https://azutoolkit.org/docs/cli/) | Non-interactive project scaffolding (`azu new`), code generators (`azu generate`), database migrations (`azu db:*`), OpenAPI export, `azu verify --json` (contracts, models, verified steps), `azu runs:*`, `azu contracts:accept`, and live process inspection (`--yes --ui json`). |
| [`cql`](skills/cql/SKILL.md) | [azutoolkit.org/docs/cql](https://azutoolkit.org/docs/cql/) | Crystal Query Language ORM: Active Record, Data Mapper, Repository, `select_rows` -> `Model::Row`, migrations (`auto_sync: false`), transactions, and PostgreSQL `AsyncEngine`. |
| [`session`](skills/session/SKILL.md) | [azutoolkit.org/docs/session](https://azutoolkit.org/docs/session/) | Strongly-typed `Session::Base` contracts, AES-256-CBC + HMAC-SHA256 CookieStore, RedisStore, `ClusteredRedisStore` (L1 + Redis PubSub), circuit breaker, client binding, and `regenerate_id` rotation. |
| [`joobq`](skills/joobq/SKILL.md) | [azutoolkit.org/docs/joobq](https://azutoolkit.org/docs/joobq/) | High-throughput Redis background jobs (`JoobQ::Job`) and `JoobQPro` (`@[JoobQ::Encrypted]`, `@[JoobQ::Secret]`, batches, outbox, and deterministic `JoobQPro::Workflows::DSL`). |
| [`authly`](skills/authly/SKILL.md) | [azutoolkit.org/docs/authly](https://azutoolkit.org/docs/authly/) | OAuth 2.0, OpenID Connect, PKCE `S256`, Refresh Token family rotation, Device Code (RFC 8628), Challenge-Response, PAR, JARM, mTLS, JWKS rotation, and social sign-in. |

### Tier 3: Developer & AI Agent Workflow Skills (Task-Oriented Builders)
| Skill | Description |
|-------|-------------|
| [`azu-webapp-builder`](skills/azu-webapp-builder/SKILL.md) | Build full-stack server-rendered Crinja (Jinja2) + daisyUI web apps and real-time `Azu::Spark::Component` LiveViews with CSRF and session flash support. |
| [`azu-api-and-spa-builder`](skills/azu-api-and-spa-builder/SKILL.md) | Build contract-first JSON REST APIs, OpenAPI 3.1 specs, WebSocket streams, `StaticUi` SPA hosting, and Nuxt/Vue/React dual-driver frontends (`contract.ts` + `liveDriver` + `mockDriver`). |
| [`azu-native-and-cli-builder`](skills/azu-native-and-cli-builder/SKILL.md) | Build native mobile/desktop backends (PKCE, Device Code, Ed25519 Challenge-Response), embedded single-binary Tauri/WebView + local Azu + SQLite desktop apps, and Crystal CLIs. |
| [`azu-workflow-and-jobs-architect`](skills/azu-workflow-and-jobs-architect/SKILL.md) | Architect idempotent background jobs, CQL-to-Redis transactional outboxes, distributed sagas (`compensate:`), human-in-the-loop signals (`wait_for`), Azu durable runs (`approval`, `Runs.memo`, `Azu::LLM.call`), and replay tests. |
| [`azu-auth-and-multitenancy`](skills/azu-auth-and-multitenancy/SKILL.md) | Implement 3-layer authorization (`scope ▷ endpoint ▷ call-site`), hierarchical RBAC, Authly OIDC/FAPI 2.0, MFA/hardware key step-up, `pg_advisory_xact_lock` tenancy, AI agents as principals (RFC 8693 delegation, `require_delegation`, DPoP), and `audit!`. |
| [`azu-testing-and-verification`](skills/azu-testing-and-verification/SKILL.md) | Write fast socket-free `Azu::Testing::Client` specs, `Azu::Clock::Fake` time-travel tests, Golden OpenAPI contract snapshots, `Contract.check` property cases, `azu/verify` model checks, `azu/sim` simulations, Flight Recorder replays, and zero-allocation `Benchmark.memory` tests. |
| [`azu-agentic-app-builder`](skills/azu-agentic-app-builder/SKILL.md) | Build apps AI agents use safely: endpoints as MCP tools behind `Handler::AgentGate`, `require_delegation` and `humans_only!`, durable `Azu::Runs` with a person's `approval`, compensations and an `Azu::LLM.call` model step, then `Contract.check`, `azu/verify` and a simulation of the races. |
| [`azu-production-ops`](skills/azu-production-ops/SKILL.md) | Harden, containerize, deploy, and monitor production Azu services: `check_boot` secret files (`*_FILE`), graceful shutdown ordering, Redis leader leases, Dockerfiles, and Prometheus `/metrics`. |

---

## 🚀 Quick Installation

### Option 1: Install for All Local Agents (Claude Code, OpenAI Codex/ChatGPT & Antigravity)

```bash
git clone https://github.com/azutoolkit/ai-skills.git
cd ai-skills
bash scripts/install.sh --target all
```

You can also target a single agent or copy files instead of symlinking:

```bash
bash scripts/install.sh --target claude       # -> ~/.claude/skills/
bash scripts/install.sh --target codex        # -> ~/.codex/skills/
bash scripts/install.sh --target antigravity  # -> ~/.gemini/config/skills/
bash scripts/install.sh --target all --copy   # Copy directories instead of symlinks
```

### Option 2: Claude Code Plugin Marketplace

Inside Claude Code:

```text
/plugin marketplace add azutoolkit/ai-skills
/plugin install azutoolkit@azutoolkit-ai-skills
```

### Option 3: ChatGPT Web Projects & Custom GPTs

ChatGPT Web Projects and Custom GPTs support up to 20 uploaded Knowledge files. We pre-compile all 15 skills and their reference manuals into **6 consolidated Knowledge files** in [`dist/chatgpt-web-bundle/`](dist/chatgpt-web-bundle/):

1. Copy the instructions from [`dist/chatgpt-web-bundle/CHATGPT_INSTRUCTIONS.md`](dist/chatgpt-web-bundle/CHATGPT_INSTRUCTIONS.md) into your **ChatGPT Project Instructions** or **Custom GPT Instructions**.
2. Upload the 6 numbered Markdown files (`01-AZUTOOLKIT-CORE-AND-CLI.md` through `06-TESTING-AND-PRODUCTION-OPS.md`) from `dist/chatgpt-web-bundle/` into your Project Files / Knowledge.

### Option 4: Project-Level `AGENTS.md` / `CLAUDE.md` Guardrails

Copy [`rules/AGENTS.md`](rules/AGENTS.md) into the root of any Crystal/Azu repository as `AGENTS.md` (and symlink `CLAUDE.md -> AGENTS.md`) so every coding agent enforces the 9 production Azu Toolkit guardrails (20 rules in all) automatically.

---

## 🔍 Documentation, From Each Repository

Each project's documentation lives in its own repository (`docs/` and `docs/SUMMARY.md`) and is published at
[azutoolkit.org/docs](https://azutoolkit.org/docs/). Every library skill has a `references/docs-index.md` generated
from that repository: one entry per page, with its portal address and its `docs/` path, which in a project is
`lib/<shard>/docs/<page>.md` at the installed version.

```bash
# The page index of a project
bash skills/azutoolkit/scripts/read_docs.sh cql

# One page: from lib/<shard>/docs/ when the current project has it installed, else from the repository
bash skills/azutoolkit/scripts/read_docs.sh azu docs/reference/api/mcp.md
```

The indexes are regenerated with `python3 scripts/sync_docs.py` (it clones the six repositories, or reads
`DOCS_SOURCES=<dir>`). The `Sync docs indexes` workflow does that every night and commits what changed to master; it can
also be started by hand. CI runs `python3 scripts/sync_docs.py --check` on every push and pull request, and fails when an
index is out of date.

---

## 🛠️ Validation & Building Bundles

```bash
# Validate all 15 skills (SKILL.md frontmatter, links, agents/openai.yaml) and plugin manifests
python3 scripts/validate.py

# Rebuild dist/chatgpt-web-bundle/
python3 scripts/build_chatgpt_bundle.py
```

---

## 📄 License

Distributed under the MIT License. See [`LICENSE.txt`](LICENSE.txt) for more information.
