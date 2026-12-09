#!/usr/bin/env bash
# Least-Privilege Docker Sandbox for AI Coding Agents (v1.0)
# Mounts ONLY the target repo directory with zero host ~/.ssh, ~/.aws, or live .env secrets.
#
# Usage:
#   bash templates/run_agent_sandbox.sh /path/to/your/repo

set -euo pipefail

REPO_DIR="${1:-$(pwd)}"
REPO_ABS="$(cd "$REPO_DIR" && pwd)"
IMAGE="${AGENT_SANDBOX_IMAGE:-node:22-slim}"

echo "================================================================"
echo "  Launching Least-Privilege AI Agent Sandbox"
echo "  Workspace : $REPO_ABS -> /workspace"
echo "  Image     : $IMAGE"
echo "  Secrets   : Host ~/.ssh, ~/.aws, and host env stripped"
echo "================================================================"

exec docker run --rm -it \
  --name "ai-agent-sandbox-$$" \
  --user "$(id -u):$(id -g)" \
  --cap-drop=ALL \
  --security-opt=no-new-privileges:true \
  --pids-limit=256 \
  --memory="4g" \
  --cpus="2" \
  -v "${REPO_ABS}:/workspace" \
  -w /workspace \
  -e HOME=/tmp/agent-home \
  -e TERM="${TERM:-xterm-256color}" \
  "$IMAGE" \
  bash -c 'mkdir -p /tmp/agent-home && echo "[Sandbox Ready] No host secrets mounted. Run your coding agent here." && exec bash'
