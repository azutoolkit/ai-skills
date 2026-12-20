#!/usr/bin/env python3
"""
Builds portable bundles for:
1. ChatGPT Web Projects / Custom GPT Knowledge (`dist/chatgpt-web-bundle/` — 6 consolidated Markdown files + `CHATGPT_INSTRUCTIONS.md`, respecting ChatGPT's 20-file limit)
2. Zip archive of all 14 skill directories (`dist/azutoolkit-chatgpt-skills.zip`)
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
DIST_DIR = REPO_ROOT / "dist"
BUNDLE_DIR = DIST_DIR / "chatgpt-web-bundle"

KNOWLEDGE_GROUPS: dict[str, tuple[str, list[str]]] = {
    "01-AZUTOOLKIT-CORE-AND-CLI.md": (
        "Azu Toolkit Core Architecture, Schema, HTTP Framework & CLI",
        ["azutoolkit", "azu", "azu-cli"],
    ),
    "02-CQL-ORM-AND-DATA-ACCESS.md": (
        "CQL ORM, Active Record, Data Mapper, Migrations & Postgres AsyncEngine",
        ["cql"],
    ),
    "03-AUTHLY-AND-SESSION-SECURITY.md": (
        "Authly OAuth 2.0 / OIDC / FAPI 2.0, Session Management & Multi-Tenancy",
        ["session", "authly", "azu-auth-and-multitenancy"],
    ),
    "04-JOOBQ-AND-DURABLE-WORKFLOWS.md": (
        "JoobQ Background Queues, Transactional Outbox & JoobQ Pro Durable Workflows",
        ["joobq", "azu-workflow-and-jobs-architect"],
    ),
    "05-APP-BUILDERS-WEB-SPA-NATIVE.md": (
        "Azu Full-Stack Web Apps (Spark/Crinja), JSON APIs + SPAs & Native/Desktop/CLI Apps",
        ["azu-webapp-builder", "azu-api-and-spa-builder", "azu-native-and-cli-builder"],
    ),
    "06-TESTING-AND-PRODUCTION-OPS.md": (
        "Azu Testing Harnesses, Golden Contracts, Production Hardening & Deployment",
        ["azu-testing-and-verification", "azu-production-ops"],
    ),
}

CHATGPT_INSTRUCTIONS = """# Custom Instructions for ChatGPT Projects & Custom GPTs (Azu Toolkit & Crystal)

Paste the block below into your **ChatGPT Project Instructions** or **Custom GPT Instructions**, and upload the 6 numbered `.md` files (`01-AZUTOOLKIT-CORE-AND-CLI.md` through `06-TESTING-AND-PRODUCTION-OPS.md`) to your **Project Files / Knowledge**:

---

You are an expert Crystal and **Azu Toolkit** software architect and pair programmer. You specialize in building high-performance, type-safe applications with:
- **Azu** (`https://azutoolkit.org/docs/azu/`) — Type-safe HTTP framework, `Endpoint(Request, Response)` structs, `Azu::Spark` LiveView components, `Azu::Channel` WebSockets, `Azu::Auth`, and OpenAPI 3.1.
- **Azu CLI** (`https://azutoolkit.org/docs/cli/`) — Scaffolding, generators, database migrations, and operational diagnostics (`--yes --json`, `azu verify --json`).
- **CQL** (`https://azutoolkit.org/docs/cql/`) — Crystal Query Language ORM, Active Record / Data Mapper, migrations, and PostgreSQL `AsyncEngine`.
- **Session** (`https://azutoolkit.org/docs/session/`) — Encrypted Cookie, Redis, and `ClusteredRedisStore` (L1 + Redis PubSub) session management.
- **JoobQ & JoobQ Pro** (`https://azutoolkit.org/docs/joobq/`) — Redis-backed background job queues, transactional outboxes, and deterministic event-sourced workflows (`JoobQPro::Workflows::DSL`).
- **Authly** (`https://azutoolkit.org/docs/authly/`) — OAuth 2.0, OpenID Connect, PKCE `S256`, Device Code (RFC 8628), cryptographic Challenge-Response, PAR, JARM, mTLS, and JWKS rotation.

## Critical Guardrails (Always Enforce)
1. **Schema::Validation**: Combine all validation rules for a single field into ONE `validate :field, presence: true, ...` call (multiple `validate` calls for the same field overwrite earlier rules).
2. **CQL Models & Migrations**:
   - Call `record.save!` to persist mutated attributes (`record.update!({...})` only persists the hash argument).
   - Use `select_rows` (returns `Array(Model::Row)`) for partial projections so unprojected `not_nil!` getters never raise at runtime.
   - Set `auto_sync: false` in production/test `CQL::MigratorConfig`.
   - Remember `schema.table` defaults columns to `null: false`, while `schema.alter` defaults `add_column` to `null: true`.
3. **Authly & Session**:
   - Always implement `def allowed_grant_type?(grant_type : String) : Bool` on `Authly::AuthorizableClient`.
   - Pass `config: Session.config.cluster` explicitly when instantiating `Session::ClusteredRedisStore`.
4. **JoobQ & JoobQ Pro**:
   - Shut down `JoobQPro.shutdown` BEFORE `JoobQ.shutdown`.
   - All job `perform` methods and workflow `step` blocks must be idempotent (`ctx.dedupe_key`) because Crystal fiber timeouts are cooperative.
5. **Knowledge Lookup**:
   - Always consult the 6 uploaded Knowledge `.md` files (`01` through `06`) for exact APIs, macros, and production code templates.
"""


def build_bundles() -> None:
    if BUNDLE_DIR.exists():
        shutil.rmtree(BUNDLE_DIR)
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)

    (BUNDLE_DIR / "CHATGPT_INSTRUCTIONS.md").write_text(CHATGPT_INSTRUCTIONS, encoding="utf-8")

    rules_file = REPO_ROOT / "rules" / "AGENTS.md"
    rules_text = rules_file.read_text(encoding="utf-8") if rules_file.is_file() else ""

    for filename, (title, skill_names) in KNOWLEDGE_GROUPS.items():
        sections: list[str] = [f"# {title}\n"]
        if filename.startswith("01-") and rules_text:
            sections.append("## Universal Azu Toolkit Production Guardrails\n\n" + rules_text + "\n---\n")

        for skill_name in skill_names:
            skill_dir = SKILLS_DIR / skill_name
            skill_md = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
            sections.append(f"## Skill: `{skill_name}`\n\n{skill_md}\n")

            refs_dir = skill_dir / "references"
            if refs_dir.is_dir():
                for ref_file in sorted(refs_dir.glob("*.md")):
                    ref_content = ref_file.read_text(encoding="utf-8")
                    sections.append(
                        f"### Reference ({skill_name}/{ref_file.name})\n\n{ref_content}\n"
                    )

        out_path = BUNDLE_DIR / filename
        out_path.write_text("\n".join(sections), encoding="utf-8")

    # Build zip archive of skills/ + rules/ + dist/chatgpt-web-bundle/
    zip_path = DIST_DIR / "azutoolkit-chatgpt-skills.zip"
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(SKILLS_DIR.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(REPO_ROOT))
        if rules_file.is_file():
            zf.write(rules_file, rules_file.relative_to(REPO_ROOT))
        for file_path in sorted(BUNDLE_DIR.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(REPO_ROOT))

    print(f"✅ Built ChatGPT Web Knowledge bundle in {BUNDLE_DIR.relative_to(REPO_ROOT)}")
    print(f"✅ Built portable zip archive at {zip_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    build_bundles()
