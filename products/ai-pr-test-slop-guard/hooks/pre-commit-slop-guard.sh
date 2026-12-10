#!/usr/bin/env bash
# Drop into .git/hooks/pre-commit and run: chmod +x .git/hooks/pre-commit
set -e

echo "[Slop Guard] Auditing staged test files..."
python3 tools/slop_guard.py --git-staged --strict --max-score 30
echo "[Slop Guard] Staged tests passed quality gate."
