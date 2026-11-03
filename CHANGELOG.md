# Changelog

All notable changes to `azutoolkit/ai-skills` will be documented in this file.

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
