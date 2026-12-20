#!/usr/bin/env python3
"""Write each library skill's docs index from its repository's docs/, and point old GitBook links at the portal.

The documentation of every Azu Toolkit project lives in that project's repository (docs/ and docs/SUMMARY.md), and
the portal at https://azutoolkit.org/docs/ is built from it. This script reads the same files and writes
skills/<skill>/references/docs-index.md: one entry per page, with the portal address and the path in the repository
(lib/<shard>/docs/<page>.md in a project that has the shard installed).

    python3 scripts/sync_docs.py            # write the indexes and rewrite links
    python3 scripts/sync_docs.py --check    # write nothing; exit 1 when something is out of date

Sources: DOCS_SOURCES=<dir> holding one checkout per repository (named as the repository), otherwise a shallow
clone of each repository's default branch, as the portal's Website workflow does. SITE_URL overrides the address of
the site (default https://azutoolkit.org/), as in azu's website/lib/site.mjs.

read_summary, route and gitbook_paths are ports of readSummary, route and gitbookPaths in azu's
website/portal/scripts/sync.mjs: keep them in step, so that an address here is the address the portal serves.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = os.environ.get("SITE_URL", "https://azutoolkit.org/").rstrip("/") + "/"
DOCS_URL = SITE_URL + "docs/"

# skill -> (repository, portal slug, project name, shard name or None when projects do not install it). Mirrors website/portal/projects.mjs in azu.
PROJECTS = {
    "azu": ("azu", "azu", "Azu", "azu"),
    "azu-cli": ("azu_cli", "cli", "Azu CLI", None),
    "cql": ("cql", "cql", "CQL", "cql"),
    "joobq": ("joobq", "joobq", "JoobQ", "joobq"),
    "authly": ("authly", "authly", "Authly", "authly"),
    "session": ("session", "session", "Session", "session"),
}

# The old GitBook spaces, by the host and first path segment they used -> the skill whose repository holds them.
GITBOOK_SPACES = {"azu": "azu", "azu-cli": "azu-cli", "cql": "cql", "session": "session", "joobq": "joobq",
                  "authly": "authly"}
GITBOOK_LINK = re.compile(r"https?://(?:azutopia\.gitbook\.io/([a-z-]+)|docs\.joobq\.io)(/[^\s)`\"'<>]*)?")

# Files whose GitBook links are rewritten. CHANGELOG.md keeps its history.
REWRITE = ["skills", "rules", "README.md", "plugin.json", ".claude-plugin", ".codex-plugin", "scripts"]


def slugify(text):
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", text.lower()))


def route(slug, file):
    """docs/<file> -> the portal route of that page (sync.mjs `route`)."""
    path = re.sub(r"\.md$", "", file)
    if re.search(r"(^|/)README$", path):
        return f"/{slug}/{re.sub(r'README$', '', path)}"
    return f"/{slug}/{path}"


def read_summary(text):
    """SUMMARY.md -> [{section, subsection, depth, title, file}] in order (sync.mjs `readSummary`)."""
    entries, section, subsection = [], "", ""
    for line in text.split("\n"):
        heading = re.match(r"^(#{2,3})\s+(.+?)\s*$", line)
        if heading:
            if heading[1] == "##":
                section, subsection = heading[2], ""
            else:
                subsection = heading[2]
            continue
        item = re.match(r"^(\s*)[*-]\s+\[([^\]]+)\]\(([^)#\s]+\.md)[^)]*\)", line)
        if item:
            depth = len(item[1].replace("\t", "  ")) // 2
            entries.append({"section": section, "subsection": subsection, "depth": depth, "title": item[2],
                            "file": item[3]})
    return entries


def gitbook_paths(entries):
    """The address GitBook gave each page -> its docs/ file (sync.mjs `gitbookPaths`)."""
    paths = {}
    for entry in entries:
        file, section = entry["file"], entry["section"]
        name = Path(file).stem
        prefix = slugify(section) if section else ""
        if name == "README":
            path = f"{prefix}/{slugify(Path(file).parent.name)}" if prefix else ""
        else:
            path = f"{prefix + '/' if prefix else ''}{name}"
        paths.setdefault(path.strip("/"), file)
    return paths


def page_url(slug, file):
    return DOCS_URL + route(slug, file).lstrip("/")


def description(docs, file):
    try:
        text = (docs / file).read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    front = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    found = re.search(r'^description:\s*"?(.+?)"?\s*$', front[1], re.M) if front else None
    return found[1].replace('\\"', '"').strip() if found else ""


def checkout(repo, workdir):
    sources = os.environ.get("DOCS_SOURCES")
    if sources:
        path = Path(sources) / repo
        if not (path / "docs" / "SUMMARY.md").exists():
            sys.exit(f"DOCS_SOURCES has no {repo}/docs/SUMMARY.md")
        return path
    path = Path(workdir) / repo
    subprocess.run(["git", "clone", "--quiet", "--depth", "1", f"https://github.com/azutoolkit/{repo}", str(path)],
                   check=True)
    return path


def index(skill, repo_path, entries):
    repo, slug, name, shard = PROJECTS[skill]
    docs = repo_path / "docs"
    lines = [
        # No version or commit here: the index changes only when the pages do, so --check stays quiet between
        # releases. The installed version is in the project's shard.lock (`azu context --json`).
        f"# {name} documentation",
        "",
        f"Generated by `scripts/sync_docs.py` from [azutoolkit/{repo}](https://github.com/azutoolkit/{repo}) "
        "`docs/` (default branch). Do not edit by hand.",
        "",
        f"Each page is on the portal at {DOCS_URL}{slug}/ and in the repository at `docs/<page>.md`. "
        + (f"In a project with `{shard}` installed the same page, at the installed version, is "
           f"`lib/{shard}/docs/<page>.md`: read that one when it exists."
           if shard else
           "The CLI is not a dependency of a project: for the installed version, `azu help <command>` and "
           "`azu commands --json` describe its commands and options."),
    ]
    current = None
    for entry in entries:
        section = entry["section"] or "Start"
        if section != current:
            lines += ["", f"## {section}", ""]
            current = section
        about = description(docs, entry["file"])
        indent = "  " * entry["depth"]
        lines.append(f"{indent}- [{entry['title']}]({page_url(slug, entry['file'])})"
                     f"{': ' + about if about else ''} (`docs/{entry['file']}`)")
    return "\n".join(lines) + "\n"


def rewrite(text, maps, problems, where):
    def replace(match):
        space, rest = match[1] or "joobq", (match[2] or "").strip("/")
        skill = GITBOOK_SPACES.get(space)
        if skill is None:
            problems.append(f"{where}: unknown GitBook space in {match[0]}")
            return match[0]
        slug = PROJECTS[skill][1]
        rest = re.sub(r"\.md$", "", rest)
        if not rest:
            return f"{DOCS_URL}{slug}/"
        file = maps[skill].get(rest)
        if file is None:
            problems.append(f"{where}: no page for {match[0]}")
            return match[0]
        return page_url(slug, file)
    return GITBOOK_LINK.sub(replace, text)


def rewrite_targets():
    for name in REWRITE:
        path = ROOT / name
        files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for file in files:
            if file.suffix in {".md", ".json", ".py", ".sh", ".yaml", ".yml"} and file.name != "sync_docs.py":
                yield file


def main():
    check = "--check" in sys.argv[1:]
    stale, problems = [], []
    with tempfile.TemporaryDirectory() as workdir:
        maps = {}
        for skill, (repo, *_rest) in PROJECTS.items():
            repo_path = checkout(repo, workdir)
            entries = read_summary((repo_path / "docs" / "SUMMARY.md").read_text(encoding="utf-8"))
            maps[skill] = gitbook_paths(entries)
            target = ROOT / "skills" / skill / "references" / "docs-index.md"
            text = index(skill, repo_path, entries)
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(target)
                if not check:
                    target.write_text(text, encoding="utf-8")
            print(f"{skill}: {len(entries)} pages from azutoolkit/{repo}")
        for file in rewrite_targets():
            text = file.read_text(encoding="utf-8")
            new = rewrite(text, maps, problems, file.relative_to(ROOT))
            if new != text:
                stale.append(file)
                if not check:
                    file.write_text(new, encoding="utf-8")
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    if problems:
        return 1
    if check and stale:
        for file in stale:
            print(f"out of date: {file.relative_to(ROOT)}", file=sys.stderr)
        print("Run python3 scripts/sync_docs.py and commit the result.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
