#!/usr/bin/env bash
# Multi-agent installer for azutoolkit/ai-skills
# Installs/symlinks all 15 skills into:
#   - Claude Code (~/.claude/skills/)
#   - OpenAI Codex / ChatGPT (~/.codex/skills/)
#   - Google Antigravity (~/.gemini/config/skills/)
# Supports --target [all|claude|codex|antigravity] and --copy (instead of symlink)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILLS_SRC="${REPO_ROOT}/skills"

TARGET="all"
MODE="symlink"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="$2"
      shift 2
      ;;
    --copy)
      MODE="copy"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--target all|claude|codex|antigravity] [--copy]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

install_into_dir() {
  local agent_name="$1"
  local dest_root="$2"

  mkdir -p "${dest_root}"
  local count=0

  for skill_path in "${SKILLS_SRC}"/*; do
    [[ -d "${skill_path}" ]] || continue
    local skill_name
    skill_name="$(basename "${skill_path}")"
    local dest_path="${dest_root}/${skill_name}"

    if [[ -L "${dest_path}" || -e "${dest_path}" ]]; then
      rm -rf "${dest_path}"
    fi

    if [[ "${MODE}" == "copy" ]]; then
      cp -R "${skill_path}" "${dest_path}"
    else
      ln -s "${skill_path}" "${dest_path}"
    fi
    count=$((count + 1))
  done

  echo "✅ Installed ${count} Azu Toolkit skills for ${agent_name} -> ${dest_root} (${MODE})"
}

case "${TARGET}" in
  all)
    install_into_dir "Claude Code" "${HOME}/.claude/skills"
    install_into_dir "OpenAI Codex / ChatGPT" "${HOME}/.codex/skills"
    install_into_dir "Google Antigravity" "${HOME}/.gemini/config/skills"
    ;;
  claude)
    install_into_dir "Claude Code" "${HOME}/.claude/skills"
    ;;
  codex|chatgpt)
    install_into_dir "OpenAI Codex / ChatGPT" "${HOME}/.codex/skills"
    ;;
  antigravity|gemini)
    install_into_dir "Google Antigravity" "${HOME}/.gemini/config/skills"
    ;;
  *)
    echo "Unsupported target '${TARGET}'. Choose: all, claude, codex, antigravity" >&2
    exit 1
    ;;
esac
