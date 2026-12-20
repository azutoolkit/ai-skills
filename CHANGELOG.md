# Changelog

All notable changes to `azutoolkit/ai-skills` will be documented in this file.

## [1.1.0] - 2026-12-20

### Changed
- The CLI recipe is now `--json` (one JSON document on stdout) and the exit codes `0`/`1`/`2`, with `--yes`,
  `--dry-run` and `--check` for writes; `--ui json` is described as what it is, an NDJSON progress stream
  (`azu-cli`, `azu-webapp-builder`, `azu-api-and-spa-builder`, `azu-native-and-cli-builder`, `azu-production-ops`,
  guardrail 9 of `rules/AGENTS.md`).
- `azutoolkit` routes to the installed docs first: `lib/<shard>/docs` at the version the project uses wins over
  the skills.

### Added
- `azu-cli`: `azu context --json`, `azu commands --json`, `azu verify --json`, `azu test --json`,
  `azu agents:init` and `azu mcp`; agents finish with `azu verify --json` (azu CLI v0.1.76 or later).
- `azu`: an Agents section: endpoints as MCP tools (`require "azu/mcp"`, `mcp_tool`, `Azu::MCP::Handler`),
  `@[Azu::Doc]` field descriptions, and `Azu::Structured` for a model's JSON output (azu 1.7.0 and later).
- `azu-testing-and-verification`: `azu verify --json` as the check an agent finishes with.

### Fixed
- CLI examples that the CLI refuses: `azu generate api v1/...` (the generator is `api_resource`, and names are
  plain identifiers), `--web` on `generate scaffold`, `azu connect --url`, `azu joobq status`/`queues`
  (`azu jobs:status --json`), `session:setup --store` (`--backend`), and the mailer and job generators.

## [1.0.0] - 2026-11-03

### Added
- **14 Multi-Agent Skills** under `skills/` compatible with Claude Code, OpenAI Codex / ChatGPT, and Google Antigravity:
  - **Tier 1 (Router)**: `azutoolkit` (with `scripts/ask_gitbook.sh` live GitBook query tool and `Schema` idioms reference).
  - **Tier 2 (Library Skills)**: `azu`, `azu-cli`, `cql`, `session`, `joobq`, `authly` — each with `SKILL.md`, `agents/openai.yaml`, deep reference guides, and complete `references/llms-sitemap.md` synced from official `llms.txt` endpoints.
  - **Tier 3 (Workflow Builder Skills)**: `azu-webapp-builder`, `azu-api-and-spa-builder`, `azu-native-and-cli-builder`, `azu-workflow-and-jobs-architect`, `azu-auth-and-multitenancy`, `azu-testing-and-verification`, and `azu-production-ops`.
- **Multi-Agent Plugin Manifests**:
  - `plugin.json` (Google Antigravity)
  - `.claude-plugin/plugin.json` & `.claude-plugin/marketplace.json` (Claude Code)
  - `.codex-plugin/plugin.json` & per-skill `agents/openai.yaml` (OpenAI Codex / ChatGPT)
- **ChatGPT Web Project & Custom GPT Bundle** (`dist/chatgpt-web-bundle/` and `dist/azutoolkit-chatgpt-skills.zip`).
- **Universal Project Rules** (`rules/AGENTS.md`) covering the 29 production Azu Toolkit guardrails.
- **Repository Tooling & CI**: `scripts/validate.py`, `scripts/build_chatgpt_bundle.py`, `scripts/install.sh`, and `.github/workflows/validate.yml`.
