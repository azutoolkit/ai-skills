#!/usr/bin/env bash
set -euo pipefail

# Query any of the 6 Azu Toolkit GitBook documentation sites using the agentic ?ask= API
# or fetch a specific markdown page directly.
#
# Usage:
#   ./ask_gitbook.sh <site> "<question>" ["<user_goal>"]
#   ./ask_gitbook.sh <site> --page <path.md>
#
# Sites: azu | azu-cli | cql | session | joobq | authly

if [[ $# -lt 2 ]]; then
  echo "Usage:" >&2
  echo "  $0 <azu|azu-cli|cql|session|joobq|authly> \"<question>\" [\"<goal>\"]" >&2
  echo "  $0 <azu|azu-cli|cql|session|joobq|authly> --page <path/to/page.md>" >&2
  exit 1
fi

SITE="$1"
shift

case "$SITE" in
  azu|azu-cli|cql|session|authly)
    BASE_URL="https://azutopia.gitbook.io/${SITE}"
    ;;
  joobq)
    BASE_URL="https://docs.joobq.io"
    ;;
  *)
    echo "Unknown site: $SITE (expected: azu, azu-cli, cql, session, joobq, authly)" >&2
    exit 1
    ;;
esac

if [[ "$1" == "--page" ]]; then
  PAGE="${2#/}"
  [[ "$PAGE" == *.md ]] || PAGE="${PAGE}.md"
  curl -sSL "${BASE_URL}/${PAGE}"
else
  ASK="$1"
  GOAL="${2:-Build and maintain a production Crystal application with the Azu Toolkit}"
  curl -sSL -G "${BASE_URL}/index.md" \
    --data-urlencode "ask=${ASK}" \
    --data-urlencode "goal=${GOAL}"
fi
