"""A1c: read-only adapter for the existing Ultra file dispatcher.

Trusted server supplies the legacy module and grant; this is not a grant issuer.
No file-content operations are reimplemented. Path checks are conservative,
not an atomic OS sandbox; a concurrently mutable workspace needs a stronger gate.
"""
from pathlib import Path, PureWindowsPath
import os
import re
import stat

from .agent_tool_runtime import READ_TOOLS, ReadGrant, ReadOnlyToolSession

_PROTECTED = {".git", ".ultra"}
_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
_HASH = re.compile(r"[0-9a-f]{64}\Z")
_RESULT_KEYS = {
    "list_dir": {"path", "entries", "truncated"},
    "read_file": {"path", "content", "content_sha256"},
    "find_text": {"path", "count", "matches", "truncated", "content_sha256"},
    "read_file_range": {"path", "start_line", "end_line", "total_lines",
                        "content", "content_sha256"},
}


def _component_ok(name):
    return (
        name.rstrip(" .").casefold() not in _PROTECTED
        and name == name.rstrip(" .")
        and not PureWindowsPath(name).is_reserved()
        and not any(c in name for c in '<>:"|?*')
        and not any(ord(c) < 32 for c in name)
    )


def _inspect(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & _REPARSE:
        raise PermissionError("linked path")
    return info


def _walk(root, relative):
    p = root
    _inspect(p)
    for part in Path(relative).parts:
        if part == ".." or not _component_ok(part):
            raise PermissionError("protected path")
        p = p / part
        _inspect(p)
    resolved = p.resolve(strict=True)
    if not resolved.is_relative_to(root) or resolved != p:
        raise PermissionError("resolved path")
    return resolved


class LegacyReadAdapter:
    """Implements the existing LegacyToolbox protocol, delegates actual I/O."""

    def __init__(self, legacy):
        self._legacy = legacy

    def _validate_workspace_root(self, workspace_root):
        raw = Path(workspace_root)
        if not raw.is_absolute():
            raise ValueError("absolute workspace required")
        # Do not silently accept a redirected workspace root.
        for part in reversed(raw.parents):
            _inspect(part)
        _inspect(raw)
        root = self._legacy._validate_workspace_root(workspace_root)
        if root != raw or not root.is_dir():
            raise PermissionError("redirected workspace")
        return root

    def _normalize_permissions(self, permissions):
        return self._legacy._normalize_permissions(permissions)

    def _prepare_policy_for_workspace(self, root, policy):
        scope = _walk(root, policy["read_scope"])
        if not scope.is_dir():
            raise NotADirectoryError("read scope")
        prepared = self._legacy._prepare_policy_for_workspace(root, policy)
        if prepared.get("_read_root") != scope:
            raise PermissionError("scope mismatch")
        self._legacy._deny_backup_area(scope)
        return prepared

    def _functions_for_policy(self, policy, allowed_capabilities):
        if allowed_capabilities != {"READ"}:
            raise PermissionError("read only")
        return self._legacy._functions_for_policy(policy, allowed_capabilities)

    def _execute_agent_function(self, root, function_call, policy, backup_session):
        name = function_call["name"]
        if (name not in READ_TOOLS or backup_session is not None
                or policy.get("allow_read") is not True
                or any(policy.get(k) is not False for k in
                       ("allow_write", "allow_delete", "allow_verify"))):
            raise PermissionError("read only")
        args = function_call["arguments"]
        scope = _walk(root, policy["read_scope"])
        if scope != policy.get("_read_root"):
            raise PermissionError("scope changed")
        path = _walk(root, args["path"])
        if not path.is_relative_to(scope):
            raise PermissionError("outside scope")
        self._legacy._deny_backup_area(path)
        info = _inspect(path)
        if name == "list_dir":
            if not stat.S_ISDIR(info.st_mode):
                raise NotADirectoryError("directory required")
            # Legacy listing resolves child paths. Refuse links before delegation,
            # so even metadata lookup does not follow a known redirected child.
            for child in path.iterdir():
                _inspect(child)
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PermissionError("regular single-link file required")
        result = self._legacy._execute_agent_function(root, function_call, policy, None)
        expected = path.relative_to(root).as_posix()
        if (type(result) is not dict or set(result) != _RESULT_KEYS[name]
                or result["path"] != expected):
            raise RuntimeError("legacy result contract")
        if name == "list_dir":
            if type(result["entries"]) is not list or type(result["truncated"]) is not bool:
                raise RuntimeError("legacy listing contract")
            visible = []
            for entry in result["entries"]:
                if (type(entry) is not dict or set(entry) != {"name", "type"}
                        or type(entry["name"]) is not str
                        or entry["type"] not in {"file", "directory", "other", "symlink"}):
                    raise RuntimeError("legacy entry contract")
                child = entry["name"]
                if Path(child).name != child or "/" in child or "\\" in child or child in {".", ".."}:
                    raise RuntimeError("legacy entry path")
                if _component_ok(child):
                    p = _walk(root, (path / child).relative_to(root))
                    self._legacy._deny_backup_area(p)
                    visible.append(entry)
            return {**result, "entries": visible}
        if type(result["content_sha256"]) is not str or not _HASH.fullmatch(result["content_sha256"]):
            raise RuntimeError("legacy hash contract")
        if name in {"read_file", "read_file_range"} and type(result["content"]) is not str:
            raise RuntimeError("legacy content contract")
        if name == "read_file_range":
            if (type(result["total_lines"]) is not int
                    or result["start_line"] != args["start_line"]
                    or result["end_line"] != args["end_line"]
                    or result["total_lines"] < args["end_line"]):
                raise RuntimeError("legacy range contract")
        if name == "find_text":
            if (type(result["count"]) is not int or type(result["matches"]) is not list
                    or type(result["truncated"]) is not bool
                    or result["count"] < len(result["matches"])
                    or result["truncated"] != (result["count"] > len(result["matches"]))):
                raise RuntimeError("legacy find contract")
        return result


def make_legacy_read_session(grant: ReadGrant, legacy, authorize):
    """Explicit trusted wiring; no default server import or provider call."""
    return ReadOnlyToolSession(grant, LegacyReadAdapter(legacy), authorize)
