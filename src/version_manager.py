#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Version Manager for CST simulation projects.

Three-layer architecture:
  1. Operation log  — JSONL recording of key tool calls (invoked explicitly per tool, not a global hook)
  2. Checkpoints    — named .cst snapshots without results (< 1 MB)
  3. Git automation — commit, branch, checkout, log — user never touches git

Usage (standalone):
    from src.version_manager import VersionManager
    vm = VersionManager(project_dir=r"<your_cst_project_dir>")
    vm.record("cst_create_brick", {"name": "patch", ...}, "ok")
    vm.save_checkpoint("匹配OK", "S11=-18dB@2.40GHz", metrics={"s11_min": -18.0})
"""

import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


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
        """
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        dst = self.checkpoint_dir / f"{name}.cst"

        # Copy the project file
        import shutil
        try:
            shutil.copy2(cst_file_path, str(dst))
        except Exception as exc:
            return {"success": False, "error": f"Failed to copy .cst: {exc}"}

        # Build index entry
        entry = {
            "name": name,
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "description": description,
            "file": str(dst),
            "metrics": metrics or {},
        }

        entries = self._read_index()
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
    """Thin wrapper around git — all operations automated, user never touches git."""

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

    def _run(self, *args: str, timeout: int = 15) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git"] + list(args),
            cwd=str(self.project_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",   # git 输出（含中文 commit message）显式 UTF-8 解码，决策 9
            errors="replace",   # 解码失败不崩，替换为占位符
            timeout=timeout,
        )

    # -- init ---------------------------------------------------------------

    def init(self) -> Dict[str, Any]:
        """Initialise a git repository in project_dir."""
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        if (self.project_dir / ".git").exists():
            return {"success": True, "message": "already a git repo"}
        r = self._run("init")
        return {"success": r.returncode == 0, "message": r.stdout.strip()}

    # -- commit -------------------------------------------------------------

    def commit(self, message: str, files: Optional[List[str]] = None) -> Dict[str, Any]:
        """Stage and commit specified files (or all changes)."""
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        # stage
        if files:
            self._run("add", *files)
        else:
            self._run("add", "-A")
        # commit
        r = self._run("commit", "-m", message)
        if r.returncode == 0:
            sha = self._run("rev-parse", "HEAD").stdout.strip()[:8]
            return {"success": True, "sha": sha, "message": message}
        return {"success": False, "error": r.stderr.strip()}

    # -- branch -------------------------------------------------------------

    def branch(self, name: str) -> Dict[str, Any]:
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        r = self._run("branch", name)
        return {"success": r.returncode == 0, "branch": name}

    def checkout(self, ref: str) -> Dict[str, Any]:
        if not self.is_available():
            return {"success": False, "error": "git not available"}
        r = self._run("checkout", ref)
        return {"success": r.returncode == 0, "ref": ref}

    def current_branch(self) -> str:
        if not self.is_available():
            return "unknown"
        r = self._run("branch", "--show-current")
        return r.stdout.strip()

    # -- log ----------------------------------------------------------------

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
        return "(no checkpoints yet — say '存档' to create one)"

    lines = []
    # Header
    lines.append("")
    lines.append("  Version tree")
    lines.append("  " + "-" * 50)

    # Build branch structure from git refs
    # For now, linear representation with branches as annotations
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

    # Best marker
    lines.append("")
    lines.append("  * = current   (star) = best so far")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5. Top-level Version Manager (combines all three layers)
# ---------------------------------------------------------------------------

class VersionManager:
    """Single entry point — orchestrates log + checkpoints + git."""

    def __init__(self, project_dir: str):
        self.project_dir = project_dir
        self.log = OperationLog(project_dir)
        self.checkpoints = CheckpointManager(project_dir)
        self.git = GitManager(project_dir)

        # Auto-init git on first use
        self._git_inited = False

    def _ensure_git(self):
        if self._git_inited or not self.git.is_available():
            return
        self.git.init()
        self._git_inited = True

    # -- record op ----------------------------------------------------------

    def record(self, tool: str, params: Dict[str, Any],
               result: Any, session_id: str = "") -> int:
        return self.log.record(tool, params, result, session_id)

    # -- checkpoint ---------------------------------------------------------

    def save_checkpoint(self, name: str, description: str,
                        cst_file_path: str,
                        metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Save a checkpoint and create a git commit + tag."""
        result = self.checkpoints.save(name, description, cst_file_path, metrics)
        if not result["success"]:
            return result

        # Git: commit + tag
        self._ensure_git()
        if self.git.is_available():
            self.git.commit(
                f"checkpoint: {name} — {description}",
                files=["checkpoints/index.json", str(self.checkpoints.checkpoint_dir / f"{name}.cst"), "operation_log.jsonl"],
            )
        return result

    def list_checkpoints(self) -> List[Dict[str, Any]]:
        return self.checkpoints.list_all()

    def rollback(self, name: str) -> Dict[str, Any]:
        """Return to a named checkpoint.

        Returns the .cst file path that should be opened.
        """
        cp = self.checkpoints.find(name)
        if not cp:
            return {"success": False, "error": f"Checkpoint '{name}' not found"}

        # Git checkout if available
        self._ensure_git()
        if self.git.is_available():
            self.git.checkout(f"checkpoint/{name}")

        return {
            "success": True,
            "checkpoint": cp,
            "cst_file": cp.get("file"),
            "message": f"Rolled back to '{name}' — open {cp.get('file')}",
        }

    # -- version tree -------------------------------------------------------

    def version_tree(self) -> str:
        cps = self.checkpoints.list_all()
        glog = self.git.log(20) if self.git.is_available() else []
        branch = self.git.current_branch() if self.git.is_available() else "main"
        return generate_version_tree(cps, glog, branch)

    # -- diff ---------------------------------------------------------------

    def compare(self, name_a: str, name_b: str) -> Dict[str, Any]:
        """Compare two checkpoints via git diff on operation log."""
        if not self.git.is_available():
            return {"success": False, "error": "git not available"}
        return self.git.diff(f"checkpoint/{name_a}", f"checkpoint/{name_b}")

    # -- git log ------------------------------------------------------------

    def recent_history(self, max_count: int = 10) -> List[Dict[str, str]]:
        if not self.git.is_available():
            return []
        return self.git.log(max_count)
