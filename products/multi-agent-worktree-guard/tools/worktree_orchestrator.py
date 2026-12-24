#!/usr/bin/env python3
"""
Multi-Agent Git Worktree & Ownership Lock Orchestrator
Zero external dependencies (Python 3.9+ stdlib only).

Subcommands:
  check-config  Validate ownership.json for overlapping path globs or duplicate branches.
  spawn         Create isolated git worktrees for all agents in ownership.json.
  audit-diff    Verify changed files for an agent stay strictly within its owned_paths.
  cleanup       Safely remove spawned worktrees (use --force to discard uncommitted edits).
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def load_config(config_path: Path) -> dict[str, Any]:
    data = json.loads(config_path.read_text(encoding="utf-8"))
    if "agents" not in data or not isinstance(data["agents"], dict) or not data["agents"]:
        raise ValueError("ownership.json must contain a non-empty 'agents' object.")
    return data


def normalize_path(p: str) -> str:
    return p.strip().replace("\\", "/").lstrip("./")


def matches_glob(file_path: str, pattern: str) -> bool:
    fp = normalize_path(file_path)
    pat = normalize_path(pattern)
    if pat.endswith("/**"):
        prefix = pat[:-3].rstrip("/")
        return fp == prefix or fp.startswith(prefix + "/")
    if "**" in pat:
        # Convert simple **/foo patterns into fnmatch-compatible checks
        parts = pat.split("**/")
        if len(parts) == 2 and parts[0] == "":
            return fnmatch.fnmatch(fp, parts[1]) or fnmatch.fnmatch(fp, "*/" + parts[1])
    return fnmatch.fnmatch(fp, pat)


def patterns_overlap(pat_a: str, pat_b: str) -> bool:
    a = normalize_path(pat_a)
    b = normalize_path(pat_b)
    if a == b:
        return True
    # Check directory prefix containment for ** patterns
    if a.endswith("/**"):
        pref_a = a[:-3].rstrip("/") + "/"
        if b.startswith(pref_a) or b.rstrip("/**") + "/" == pref_a:
            return True
    if b.endswith("/**"):
        pref_b = b[:-3].rstrip("/") + "/"
        if a.startswith(pref_b) or a.rstrip("/**") + "/" == pref_b:
            return True
    # Direct fnmatch cross-check
    return matches_glob(a.replace("*", "x"), b) or matches_glob(b.replace("*", "x"), a)


def validate_config(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    agents = config["agents"]
    seen_branches: dict[str, str] = {}
    agent_items = list(agents.items())

    for agent_id, spec in agent_items:
        branch = spec.get("branch", "").strip()
        if not branch:
            errors.append(f"[{agent_id}] missing required 'branch' field.")
        elif branch in seen_branches:
            errors.append(f"[{agent_id}] duplicate branch '{branch}' (already used by {seen_branches[branch]}).")
        else:
            seen_branches[branch] = agent_id

        paths = spec.get("owned_paths", [])
        if not isinstance(paths, list) or not paths:
            errors.append(f"[{agent_id}] must declare at least one glob in 'owned_paths'.")

    # Cross-check overlapping owned_paths between distinct agents
    for i in range(len(agent_items)):
        id_a, spec_a = agent_items[i]
        for j in range(i + 1, len(agent_items)):
            id_b, spec_b = agent_items[j]
            for pa in spec_a.get("owned_paths", []):
                for pb in spec_b.get("owned_paths", []):
                    if patterns_overlap(pa, pb):
                        errors.append(
                            f"Path ownership overlap: {id_a} ('{pa}') conflicts with {id_b} ('{pb}')."
                        )
    return errors


def audit_changed_files(config: dict[str, Any], agent_id: str, changed_files: list[str]) -> list[str]:
    agents = config["agents"]
    if agent_id not in agents:
        raise KeyError(f"Unknown agent '{agent_id}'. Available: {', '.join(sorted(agents))}")

    owned = agents[agent_id].get("owned_paths", [])
    violations: list[str] = []
    for raw_file in changed_files:
        fp = normalize_path(raw_file)
        if not fp:
            continue
        if not any(matches_glob(fp, pat) for pat in owned):
            violations.append(fp)
    return violations


def run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def cmd_check_config(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config))
    errors = validate_config(cfg)
    if errors:
        print("CONFIG VALIDATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(f"OK: {len(cfg['agents'])} agents validated with zero branch or path overlaps.")
    return 0


def cmd_spawn(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config))
    errors = validate_config(cfg)
    if errors:
        print("Refusing to spawn worktrees due to config errors:")
        for err in errors:
            print(f"  - {err}")
        return 1

    repo_dir = Path(args.repo).resolve()
    root_rel = cfg.get("worktree_root", "../worktrees")
    wt_root = (repo_dir / root_rel).resolve()
    wt_root.mkdir(parents=True, exist_ok=True)

    for agent_id, spec in cfg["agents"].items():
        branch = spec["branch"]
        target_dir = wt_root / agent_id
        if target_dir.exists():
            print(f"[SKIP] Worktree already exists: {target_dir}")
            continue
        cmd = ["worktree", "add", str(target_dir), "-b", branch, args.base]
        if args.dry_run:
            print("[DRY-RUN] git " + " ".join(cmd))
            continue
        proc = run_git(cmd, repo_dir)
        if proc.returncode != 0:
            # Retry attaching to existing branch if branch already exists
            fallback = run_git(["worktree", "add", str(target_dir), branch], repo_dir)
            if fallback.returncode != 0:
                print(f"[ERROR] Failed to spawn {agent_id}: {proc.stderr.strip() or fallback.stderr.strip()}")
                return 1
        print(f"[SPAWNED] {agent_id} -> {target_dir} (branch: {branch})")
    return 0


def cmd_audit_diff(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config))
    agent_id = args.agent

    if not agent_id and args.branch:
        for aid, spec in cfg["agents"].items():
            if spec.get("branch") == args.branch:
                agent_id = aid
                break
    if not agent_id:
        print("Error: specify --agent or a --branch listed in ownership.json.")
        return 1

    if args.files is not None:
        changed = [f.strip() for f in args.files.split(",") if f.strip()]
    else:
        repo_dir = Path(args.repo).resolve()
        proc = run_git(["diff", "--name-only", f"{args.base}...HEAD"], repo_dir)
        if proc.returncode != 0:
            print(f"[ERROR] git diff failed: {proc.stderr.strip()}")
            return 1
        changed = [line.strip() for line in proc.stdout.splitlines() if line.strip()]

    violations = audit_changed_files(cfg, agent_id, changed)
    if violations:
        print(f"OWNERSHIP VIOLATION for '{agent_id}' ({len(violations)} out-of-scope file(s)):")
        for v in violations:
            print(f"  - {v}")
        return 1

    print(f"OK: {len(changed)} changed file(s) for '{agent_id}' are within owned_paths.")
    return 0


def cmd_cleanup(args: argparse.Namespace) -> int:
    cfg = load_config(Path(args.config))
    repo_dir = Path(args.repo).resolve()
    root_rel = cfg.get("worktree_root", "../worktrees")
    wt_root = (repo_dir / root_rel).resolve()

    for agent_id in cfg["agents"]:
        target_dir = wt_root / agent_id
        if not target_dir.exists():
            continue
        cmd = ["worktree", "remove"]
        if args.force:
            cmd.append("--force")
        cmd.append(str(target_dir))
        if args.dry_run:
            print("[DRY-RUN] git " + " ".join(cmd))
            continue
        proc = run_git(cmd, repo_dir)
        if proc.returncode != 0:
            print(f"[ERROR] Failed to remove {target_dir}: {proc.stderr.strip()}")
            return 1
        print(f"[REMOVED] {target_dir}")

    if not args.dry_run:
        run_git(["worktree", "prune"], repo_dir)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Multi-Agent Git Worktree & Ownership Orchestrator")
    sub = p.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check-config", help="Validate ownership.json")
    p_check.add_argument("--config", required=True, help="Path to ownership.json")
    p_check.set_defaults(func=cmd_check_config)

    p_spawn = sub.add_parser("spawn", help="Spawn isolated git worktrees for all agents")
    p_spawn.add_argument("--config", required=True, help="Path to ownership.json")
    p_spawn.add_argument("--repo", default=".", help="Path to git repository root")
    p_spawn.add_argument("--base", default="main", help="Base ref/branch to branch from")
    p_spawn.add_argument("--dry-run", action="store_true", help="Print git commands without executing")
    p_spawn.set_defaults(func=cmd_spawn)

    p_audit = sub.add_parser("audit-diff", help="Verify changed files match agent owned_paths")
    p_audit.add_argument("--config", required=True, help="Path to ownership.json")
    p_audit.add_argument("--agent", default="", help="Agent ID in ownership.json")
    p_audit.add_argument("--branch", default="", help="Branch name (auto-resolves agent ID)")
    p_audit.add_argument("--repo", default=".", help="Path to git repository")
    p_audit.add_argument("--base", default="main", help="Base branch for git diff")
    p_audit.add_argument("--files", default=None, help="Comma-separated file list (bypasses git diff)")
    p_audit.set_defaults(func=cmd_audit_diff)

    p_clean = sub.add_parser("cleanup", help="Remove spawned worktrees and prune")
    p_clean.add_argument("--config", required=True, help="Path to ownership.json")
    p_clean.add_argument("--repo", default=".", help="Path to git repository")
    p_clean.add_argument("--force", action="store_true", help="Force removal even with uncommitted edits")
    p_clean.add_argument("--dry-run", action="store_true", help="Print git commands without executing")
    p_clean.set_defaults(func=cmd_cleanup)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
