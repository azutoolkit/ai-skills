#!/usr/bin/env python3
"""
Cross-agent skill & plugin manifest validator for azutoolkit/ai-skills.
Works with Python 3 standard library out of the box (uses PyYAML when installed,
or a strict built-in frontmatter/openai.yaml parser otherwise).
Validates compatibility with:
- OpenAI Codex / ChatGPT (SKILL.md frontmatter + agents/openai.yaml)
- Claude Code (.claude-plugin/plugin.json + .claude-plugin/marketplace.json + SKILL.md)
- Google Antigravity (plugin.json + SKILL.md)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

EXPECTED_SKILLS = [
    "azutoolkit",
    "azu",
    "azu-cli",
    "cql",
    "session",
    "joobq",
    "authly",
    "azu-webapp-builder",
    "azu-api-and-spa-builder",
    "azu-native-and-cli-builder",
    "azu-workflow-and-jobs-architect",
    "azu-auth-and-multitenancy",
    "azu-testing-and-verification",
    "azu-production-ops",
    "azu-agentic-app-builder",
]

ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_simple_yaml(text: str) -> dict:
    """Parse 1-2 level YAML mappings (including > and | folded/literal blocks) using PyYAML or stdlib."""
    if yaml is not None:
        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else {}

    result: dict = {}
    current_section: dict | None = None
    block_key: str | None = None
    block_lines: list[str] = []

    def flush_block() -> None:
        nonlocal block_key, block_lines
        if block_key is not None:
            result[block_key] = " ".join(s.strip() for s in block_lines if s.strip())
            block_key = None
            block_lines = []

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if block_key is not None:
            if indent > 0:
                block_lines.append(stripped)
                continue
            else:
                flush_block()

        if ":" not in stripped:
            raise ValueError(f"Invalid YAML line: {raw_line}")
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()

        if indent == 0 and val in (">", "|", ">-", "|-"):
            current_section = None
            block_key = key
            block_lines = []
            continue

        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val_parsed: object = val[1:-1]
        elif val in ("true", "True"):
            val_parsed = True
        elif val in ("false", "False"):
            val_parsed = False
        else:
            val_parsed = val

        if indent == 0:
            if val == "":
                current_section = {}
                result[key] = current_section
            else:
                current_section = None
                result[key] = val_parsed
        else:
            if current_section is None:
                raise ValueError(f"Unexpected indentation on line: {raw_line}")
            current_section[key] = val_parsed

    flush_block()
    return result


def validate_json_manifests() -> list[str]:
    errors: list[str] = []
    manifests = [
        REPO_ROOT / "plugin.json",
        REPO_ROOT / ".claude-plugin" / "plugin.json",
        REPO_ROOT / ".claude-plugin" / "marketplace.json",
        REPO_ROOT / ".codex-plugin" / "plugin.json",
    ]
    for path in manifests:
        if not path.is_file():
            errors.append(f"Missing manifest: {path.relative_to(REPO_ROOT)}")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                errors.append(f"Manifest {path.relative_to(REPO_ROOT)} root must be a JSON object")
        except Exception as exc:
            errors.append(f"Invalid JSON in {path.relative_to(REPO_ROOT)}: {exc}")
    return errors


def validate_skill(skill_dir: Path) -> list[str]:
    errors: list[str] = []
    skill_name = skill_dir.name
    skill_md = skill_dir / "SKILL.md"

    if not skill_md.is_file():
        return [f"[{skill_name}] Missing SKILL.md"]

    content = skill_md.read_text(encoding="utf-8")
    lines = content.splitlines()
    if len(lines) > 500:
        errors.append(f"[{skill_name}] SKILL.md exceeds 500 lines ({len(lines)} lines)")

    match = re.match(r"^---\n(.*?)\n---\n?(.*)", content, re.DOTALL)
    if not match:
        errors.append(f"[{skill_name}] Invalid or missing YAML frontmatter in SKILL.md")
        return errors

    frontmatter_str, body = match.group(1), match.group(2)
    try:
        fm = parse_simple_yaml(frontmatter_str)
    except Exception as exc:
        errors.append(f"[{skill_name}] YAML parse error in SKILL.md: {exc}")
        return errors

    if not isinstance(fm, dict) or not fm:
        errors.append(f"[{skill_name}] Frontmatter must be a non-empty YAML mapping")
        return errors

    unexpected = set(fm.keys()) - ALLOWED_FRONTMATTER_KEYS
    if unexpected:
        errors.append(f"[{skill_name}] Unexpected frontmatter keys: {sorted(unexpected)}")

    name = fm.get("name")
    if name != skill_name:
        errors.append(f"[{skill_name}] Frontmatter name '{name}' does not match directory '{skill_name}'")

    if not re.match(r"^[a-z0-9-]+$", str(name or "")) or len(str(name or "")) > 64:
        errors.append(f"[{skill_name}] Invalid skill name format: '{name}'")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"[{skill_name}] Missing or empty description")
    else:
        if "<" in desc or ">" in desc:
            errors.append(f"[{skill_name}] Description must not contain '<' or '>' characters")
        if len(desc) > 1024:
            errors.append(f"[{skill_name}] Description exceeds 1024 characters ({len(desc)})")

    # Validate relative links in SKILL.md
    for link_match in MD_LINK_RE.finditer(body):
        target = link_match.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target_path = (skill_dir / target.split("#")[0]).resolve()
        if not target_path.exists():
            errors.append(f"[{skill_name}] Broken relative link in SKILL.md: '{target}'")

    # Validate agents/openai.yaml
    openai_yaml = skill_dir / "agents" / "openai.yaml"
    if not openai_yaml.is_file():
        errors.append(f"[{skill_name}] Missing agents/openai.yaml")
    else:
        try:
            oa = parse_simple_yaml(openai_yaml.read_text(encoding="utf-8"))
            interface = oa.get("interface", {})
            if not isinstance(interface, dict):
                errors.append(f"[{skill_name}] agents/openai.yaml missing 'interface' mapping")
            else:
                short_desc = str(interface.get("short_description", ""))
                default_prompt = str(interface.get("default_prompt", ""))
                if not (25 <= len(short_desc) <= 64):
                    errors.append(
                        f"[{skill_name}] agents/openai.yaml short_description length {len(short_desc)} not in 25..64: '{short_desc}'"
                    )
                if f"${skill_name}" not in default_prompt:
                    errors.append(
                        f"[{skill_name}] agents/openai.yaml default_prompt must reference '${skill_name}'"
                    )
        except Exception as exc:
            errors.append(f"[{skill_name}] Invalid agents/openai.yaml: {exc}")

    return errors


# Skills whose docs index is generated from the project's repository by scripts/sync_docs.py.
LIBRARY_SKILLS = ["azu", "azu-cli", "cql", "joobq", "authly", "session"]
# The GitBook sites are retired: the docs are published at https://azutoolkit.org/docs/.
RETIRED_DOCS = re.compile(r"https?://(?:[a-z0-9-]+\.)*gitbook\.io|https?://docs\.joobq\.io")


def validate_docs_sources() -> list[str]:
    errors = []
    for skill in LIBRARY_SKILLS:
        if not (SKILLS_DIR / skill / "references" / "docs-index.md").is_file():
            errors.append(f"[{skill}] Missing references/docs-index.md (run python3 scripts/sync_docs.py)")
    for path in sorted(REPO_ROOT.rglob("*")):
        relative = path.relative_to(REPO_ROOT)
        if not path.is_file() or relative.parts[0] in {".git", "dist"} or path.name == "CHANGELOG.md":
            continue
        if path.suffix not in {".md", ".json", ".py", ".sh", ".yaml", ".yml"}:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if RETIRED_DOCS.search(line) and "RETIRED_DOCS" not in line and "GITBOOK_LINK" not in line:
                errors.append(f"{relative}:{number}: links the retired GitBook docs; use https://azutoolkit.org/docs/")
    return errors


def main() -> int:
    all_errors: list[str] = []
    all_errors.extend(validate_json_manifests())
    all_errors.extend(validate_docs_sources())

    actual_skills = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    missing = set(EXPECTED_SKILLS) - set(actual_skills)
    if missing:
        all_errors.append(f"Missing expected skill directories: {sorted(missing)}")

    for skill_name in EXPECTED_SKILLS:
        skill_dir = SKILLS_DIR / skill_name
        if skill_dir.is_dir():
            all_errors.extend(validate_skill(skill_dir))

    if all_errors:
        print("❌ Validation failed with the following errors:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"✅ Validated {len(EXPECTED_SKILLS)} skills and all plugin manifests successfully!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
