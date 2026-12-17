#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Version Manager for CST simulation projects.

Three-layer architecture:
  1. Operation log  — JSONL recording of key tool calls (invoked explicitly per tool, not a global hook)
  2. Checkpoints    — named .cst snapshots without results (< 1 MB)
  3. Git integration (optional) — only when the project directory itself is a git
     repository: each checkpoint is committed and tagged `checkpoint/<name>`;
     no `git init` is ever run implicitly, and rollback never touches git HEAD.

Usage (standalone):
    from src.version_manager import VersionManager
    vm = VersionManager(project_dir=r"<your_cst_project_dir>")
    vm.record("cst_create_brick", {"name": "patch", ...}, "ok")
    vm.save_checkpoint("匹配OK", "S11=-18dB@2.40GHz", metrics={"s11_min": -18.0})
"""

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# 0. Naming helpers
# ---------------------------------------------------------------------------

_INVALID_NAME_CHARS = frozenset('/\\:*?"<>|')
_REF_BAD_RE = re.compile(r"[\s~^:?*\[\\@\x00-\x1f\x7f]+")


def _validate_checkpoint_name(name: str) -> Optional[str]:
    """Return an error message if name is unusable as a checkpoint name / file stem."""
    if not isinstance(name, str) or not name.strip():
        return "checkpoint name must be a non-empty string"
    if name != name.strip() or name in (".", ".."):
        return f"invalid checkpoint name: {name!r}"
    bad = sorted(set(name) & _INVALID_NAME_CHARS)
    if bad:
        return f"checkpoint name contains illegal characters {bad}: {name!r}"
    if any(ord(c) < 32 for c in name):
        return f"checkpoint name contains control characters: {name!r}"
    if name.endswith("."):
        return f"checkpoint name must not end with '.': {name!r}"
    return None


def _ref_slug(name: str) -> str:
    """Map a checkpoint name to a git-ref-safe path component (non-ASCII kept)."""
    slug = _REF_BAD_RE.sub("-", name).strip("-./")
    while ".." in slug:
        slug = slug.replace("..", ".")
    if slug.endswith(".lock"):
        slug = slug[:-5].rstrip("-./")
    return slug or "checkpoint"


def _tag_name(name: str) -> str:
    """Git tag used for a checkpoint, e.g. checkpoint/<name>."""
    return f"checkpoint/{_ref_slug(name)}"


# ---------------------------------------------------------------------------
# 1. Operation Log
# ---------------------------------------------------------------------------

class OperationLog:
    """Append-only JSONL log of key CST tool calls (record() is invoked explicitly by each tool)."""

    def __init__(self, project_dir: str):
        self.path = Path(project_dir) / "operation_log.jsonl"
        self._seq = self._load_last_seq()

    def _load_last_seq(self) -> int:
        """Read last sequence number from existing log."""
        if not self.path.exists():
            return 0
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                last = None
                for line in f:
                    line = line.strip()
                    if line:
                        last = line
                if last:
                    return json.loads(last).get("seq", 0)
        except Exception:
            pass
        return 0

    def record(self, tool: str, params: Dict[str, Any],
               result: Any, session_id: str = "") -> int:
        """Append one entry. Returns the new sequence number."""
        self._seq += 1
        entry = {
            "seq": self._seq,
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tool": tool,
            "params": params,
            "result": _simplify_result(result),
        }
        if session_id:
            entry["session"] = session_id
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception:
            pass
        return self._seq

    def read_all(self) -> List[Dict[str, Any]]:
        """Return all log entries as a list."""
        entries = []
        if not self.path.exists():
            return entries
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            entries.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
        except Exception:
            pass
        return entries

    def last_entry(self) -> Optional[Dict[str, Any]]:
        entries = self.read_all()
        return entries[-1] if entries else None


def _simplify_result(result: Any) -> Any:
    """Keep log results compact."""
    if isinstance(result, dict):
        # Keep small dicts as-is, truncate large ones
        s = json.dumps(result, ensure_ascii=False)
        if len(s) > 500:
            return {"_truncated": True, "keys": list(result.keys())[:20]}
        return result
    if isinstance(result, str) and len(result) > 200:
        return result[:200] + "..."
    return result


# ---------------------------------------------------------------------------
# 2. Checkpoint Manager
# ---------------------------------------------------------------------------

class CheckpointManager:
    """Named snapshots of .cst project files (without simulation results)."""

    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self.checkpoint_dir = self.project_dir / "checkpoints"
        self.index_path = self.checkpoint_dir / "index.json"

    def _read_index(self) -> List[Dict[str, Any]]:
        if not self.index_path.exists():
            return []
        try:
            with open(self.index_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _write_index(self, entries: List[Dict[str, Any]]):
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)

    def save(self, name: str, description: str,
             cst_file_path: str,
             metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Save current .cst as a named checkpoint.

        Copies the cst file (ideally without results, < 1 MB) into
        checkpoints/<name>.cst and records metadata in index.json.
        Re-saving an existing name replaces its index entry instead of
        appending a duplicate.
        """
        bad = _validate_checkpoint_name(name)
        if bad:
            return {"success": False, "error": bad}
        cst_src = Path(cst_file_path)
        if not cst_src.is_file():
            return {"success": False, "error": f".cst file not found: {cst_file_path}"}

        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        dst = self.checkpoint_dir / f"{name}.cst"

        try:
            shutil.copy2(str(cst_src), str(dst))
        except Exception as exc:
            return {"success": False, "error": f"Failed to copy .cst: {exc}"}

        entry = {
            "name": name,
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "description": description,
            "file": str(dst),
            "metrics": metrics or {},
        }

        entries = [e for e in self._read_index() if e.get("name") != name]
        entries.append(entry)
        self._write_index(entries)

        return {"success": True, "checkpoint": entry, "file": str(dst)}

    def list_all(self) -> List[Dict[str, Any]]:
        return self._read_index()

    def find(self, name: str) -> Optional[Dict[str, Any]]:
        for cp in self._read_index():
            if cp.get("name") == name:
                return cp
        return None


# ---------------------------------------------------------------------------
# 3. Git Manager
# ---------------------------------------------------------------------------

class GitManager:
    """Thin wrapper around git.

    Never runs `git init` and never treats an enclosing repository as the
    project's repo: git features are enabled only when the project directory
    itself is a repository root (a `.git` entry lives there).
    """

    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self._available: Optional[bool] = None

    def is_available(self) -> bool:
        if self._available is None:
            try:
                subprocess.run(
                    ["git", "--version"],
                    capture_output=True, timeout=5,
                )
                self._available = True
            except Exception:
                self._available = False
        return self._available

    def is_repo(self) -> bool:
        """True only when project_dir itself is a git repository root.

        Deliberately does not walk up parent directories: committing into an
        enclosing repository (e.g. a user's monorepo) would be a surprise.
        """
        return (self.project_dir / ".git").exists()

    def _run(self, *args: str, timeout: int = 15) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git"] + list(args),
            cwd=str(self.project_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",   # git 输出（含中文 commit message）显式 UTF-8 解码
            errors="replace",   # 解码失败不崩，替换为占位符
            timeout=timeout,
        )

    # -- commit -------------------------------------------------------------

    def commit(self, message: str, files: Optional[List[str]] = None) -> Dict[str, Any]:
        """Stage and commit specified files (or all changes)."""
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        # stage
        if files:
            # -f：checkpoint 快照是 .cst 二进制，用户仓库的 .gitignore 常忽略 *.cst，
            # 显式指定文件时强制加入；-- 防止文件名被当作选项。
            r = self._run("add", "-f", "--", *files)
            if r.returncode != 0:
                return {"success": False, "error": (r.stderr or r.stdout).strip() or "git add failed"}
        else:
            self._run("add", "-A")
        # commit
        r = self._run("commit", "-m", message)
        if r.returncode == 0:
            sha = self._run("rev-parse", "HEAD").stdout.strip()[:8]
            return {"success": True, "sha": sha, "message": message}
        return {"success": False, "error": (r.stderr or r.stdout).strip() or "git commit failed"}

    # -- tag ----------------------------------------------------------------

    def tag(self, name: str, force: bool = True) -> Dict[str, Any]:
        """Create a tag at HEAD (force=True moves an existing tag)."""
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        args = ["tag"] + (["-f"] if force else []) + [name]
        r = self._run(*args)
        if r.returncode == 0:
            return {"success": True, "tag": name}
        return {"success": False, "tag": name, "error": r.stderr.strip() or "git tag failed"}

    # -- log ----------------------------------------------------------------

    def current_branch(self) -> str:
        if not self.is_available():
            return "unknown"
        r = self._run("branch", "--show-current")
        return r.stdout.strip()

    def log(self, max_count: int = 20) -> List[Dict[str, str]]:
        """Return git log as structured list."""
        if not self.is_available():
            return []
        r = self._run(
            "log", f"-{max_count}",
            "--format=%H|%h|%ai|%s|%D",
            timeout=10,
        )
        entries = []
        for line in r.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("|", 4)
            if len(parts) >= 4:
                entries.append({
                    "sha_full": parts[0],
                    "sha_short": parts[1],
                    "date": parts[2],
                    "message": parts[3],
                    "refs": parts[4] if len(parts) > 4 else "",
                })
        return entries

    # -- diff ---------------------------------------------------------------

    def diff(self, ref_a: str, ref_b: str = "HEAD") -> Dict[str, Any]:
        """Diff two refs for operation_log.jsonl only."""
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        r = self._run("diff", ref_a, ref_b, "--", "operation_log.jsonl")
        if r.returncode != 0:
            return {"success": False, "error": r.stderr.strip() or "git diff failed"}
        return {"success": True, "diff": r.stdout[:3000], "lines": len(r.stdout.split("\n"))}


# ---------------------------------------------------------------------------
# 4. Version Tree (ASCII)
# ---------------------------------------------------------------------------

def generate_version_tree(
    checkpoints: List[Dict[str, Any]],
    git_log: List[Dict[str, str]],
    current_branch: str = "main",
) -> str:
    """Build an ASCII tree from checkpoint metadata + git log.

    Returns a multi-line string suitable for display in a chat.
    """
    if not checkpoints:
        return "(no checkpoints yet — use cst_save_checkpoint to create one)"

    lines = []
    # Header
    lines.append("")
    lines.append("  Version tree")
    lines.append("  " + "-" * 50)

    for i, cp in enumerate(checkpoints):
        is_last = (i == len(checkpoints) - 1)
        connector = "  └──" if is_last else "  ├──"

        name = cp.get("name", "?")
        desc = cp.get("description", "")
        metrics = cp.get("metrics", {})

        # Build label
        label_parts = [name]
        s11 = metrics.get("s11_min")
        if s11 is not None:
            label_parts.append(f"S11={s11}dB")
        bw = metrics.get("bandwidth")
        if bw is not None:
            label_parts.append(f"BW={bw}MHz")
        if desc:
            label_parts.append(f"({desc})")

        lines.append(f"{connector} {'  '.join(label_parts)}")

    # Show branches from git if available
    branch_commits = [e for e in git_log if "checkpoint" in e.get("message", "").lower()]
    if branch_commits:
        lines.append("")
        lines.append(f"  Branch: {current_branch}")

    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5. Top-level Version Manager (combines all three layers)
# ---------------------------------------------------------------------------

class VersionManager:
    """Single entry point — orchestrates log + checkpoints + optional git."""

    def __init__(self, project_dir: str):
        self.project_dir = project_dir
        self.log = OperationLog(project_dir)
        self.checkpoints = CheckpointManager(project_dir)
        self.git = GitManager(project_dir)

    def _git_enabled(self) -> bool:
        """Git layer is active only when git exists and project_dir is itself a repo."""
        return self.git.is_available() and self.git.is_repo()

    # -- record op ----------------------------------------------------------

    def record(self, tool: str, params: Dict[str, Any],
               result: Any, session_id: str = "") -> int:
        return self.log.record(tool, params, result, session_id)

    # -- checkpoint ---------------------------------------------------------

    def save_checkpoint(self, name: str, description: str,
                        cst_file_path: str,
                        metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Save a checkpoint; if project_dir is a git repo, commit it and tag
        `checkpoint/<name>`."""
        result = self.checkpoints.save(name, description, cst_file_path, metrics)
        if not result["success"]:
            return result

        if not self._git_enabled():
            result["git"] = {"skipped": "project dir is not a git repository"}
            return result

        rel_cst = f"checkpoints/{name}.cst"
        files = [
            f for f in ("checkpoints/index.json", rel_cst, "operation_log.jsonl")
            if (self.git.project_dir / f).exists()
        ]
        commit = self.git.commit(f"checkpoint: {name} — {description}", files=files)
        git_info: Dict[str, Any] = {"commit": commit}
        if commit.get("success"):
            git_info["tag"] = self.git.tag(_tag_name(name))
        result["git"] = git_info
        return result

    def list_checkpoints(self) -> List[Dict[str, Any]]:
        return self.checkpoints.list_all()

    def rollback(self, name: str) -> Dict[str, Any]:
        """Return to a named checkpoint.

        Does not touch git HEAD (checking out a tag would detach HEAD);
        returns the .cst snapshot path that the caller opens in CST.
        """
        cp = self.checkpoints.find(name)
        if not cp:
            return {"success": False, "error": f"Checkpoint '{name}' not found"}

        cst_file = cp.get("file")
        if not cst_file or not Path(cst_file).is_file():
            return {"success": False, "error": f"Checkpoint '{name}' snapshot file missing: {cst_file}"}

        return {
            "success": True,
            "checkpoint": cp,
            "cst_file": cst_file,
            "message": f"Rolled back to '{name}' — open {cst_file}",
        }

    # -- version tree -------------------------------------------------------

    def version_tree(self) -> str:
        cps = self.checkpoints.list_all()
        glog = self.git.log(20) if self._git_enabled() else []
        branch = self.git.current_branch() if self._git_enabled() else "main"
        return generate_version_tree(cps, glog, branch)

    # -- diff ---------------------------------------------------------------

    def compare(self, name_a: str, name_b: str) -> Dict[str, Any]:
        """Compare two checkpoints via git diff on operation log."""
        if not self.git.is_available():
            return {"success": False, "error": "git not available"}
        if not self.git.is_repo():
            return {"success": False,
                    "error": "project dir is not a git repository — checkpoint tags unavailable"}
        return self.git.diff(_tag_name(name_a), _tag_name(name_b))

    # -- git log ------------------------------------------------------------

    def recent_history(self, max_count: int = 10) -> List[Dict[str, str]]:
        if not self._git_enabled():
            return []
        return self.git.log(max_count)
