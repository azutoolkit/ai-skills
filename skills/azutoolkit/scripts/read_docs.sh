#!/usr/bin/env bash
set -euo pipefail

# Read the documentation of an Azu Toolkit project, as its repository has it.
#
# Usage:
#   read_docs.sh <project>                  the project's page index (references/docs-index.md of its skill)
#   read_docs.sh <project> <docs/page.md>   one page: lib/<shard>/docs/ of the current project when it is
#                                           installed (the version the project uses), else the repository's
#                                           default branch on GitHub
#
# Projects: azu | azu-cli | cql | joobq | authly | session
# The same pages are published at https://azutoolkit.org/docs/ (built from these repositories).

usage() {
  echo "Usage: $0 <azu|azu-cli|cql|joobq|authly|session> [docs/<page>.md]" >&2
  exit 2
}

[[ $# -ge 1 && $# -le 2 ]] || usage
PROJECT="$1"

case "$PROJECT" in
  azu|cql|joobq|authly|session) REPO="$PROJECT"; SHARD="$PROJECT" ;;
  azu-cli) REPO="azu_cli"; SHARD="" ;;
  *) echo "Unknown project: $PROJECT" >&2; usage ;;
esac

SKILLS="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [[ $# -eq 1 ]]; then
  cat "$SKILLS/$PROJECT/references/docs-index.md"
  exit 0
fi

PAGE="${2#/}"
PAGE="${PAGE#docs/}"
[[ "$PAGE" == *.md ]] || PAGE="${PAGE}.md"
case "$PAGE" in
  *..*) echo "A page path cannot contain '..': $PAGE" >&2; exit 2 ;;
esac

if [[ -n "$SHARD" && -f "lib/$SHARD/docs/$PAGE" ]]; then
  cat "lib/$SHARD/docs/$PAGE"
else
  curl -fsSL "https://raw.githubusercontent.com/azutoolkit/${REPO}/HEAD/docs/${PAGE}"
fi
