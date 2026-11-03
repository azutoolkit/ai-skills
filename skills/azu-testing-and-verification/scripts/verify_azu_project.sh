#!/usr/bin/env bash
set -euo pipefail

echo "==> [1/4] Checking Crystal formatting (crystal tool format --check)..."
crystal tool format --check src/ spec/

if command -v ameba >/dev/null 2>&1; then
  echo "==> [2/4] Running Ameba static code analysis..."
  ameba
else
  echo "==> [2/4] Ameba not installed; skipping static analysis."
fi

echo "==> [3/4] Running Crystal spec suite..."
CRYSTAL_ENV=test AZU_ENV=test JOOBQ_ENV=test crystal spec --order random --error-on-warnings

if [ -f "ui/package.json" ]; then
  echo "==> [4/4] Running Frontend SPA checks in ui/..."
  (cd ui && npm test --if-present)
else
  echo "==> [4/4] No ui/ directory detected; skipping SPA checks."
fi

echo "✅ All Azu project verification checks passed!"
