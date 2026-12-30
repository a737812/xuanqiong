"""包格式基础：manifest 校验、版本约束、校验和。"""

from __future__ import annotations

import hashlib
import json
import re

from . import FORMAT_VERSION

SUPPORTED_ARCHS = ("i386", "x86_64", "arm64", "any")

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")


class PackageError(Exception):
    """包相关的错误（格式非法、校验失败等）。"""


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_version(v: str) -> tuple[int, int, int]:
    """把语义化版本解析成 3 元组，便于比较。"""
    m = _VERSION_RE.match(v or "")
    if not m:
        raise PackageError(f"非法版本号: {v!r}（需要 MAJOR.MINOR.PATCH）")
    return tuple(int(x) for x in v.split("."))  # type: ignore[return-value]


def satisfies(version: str, constraint: str | None) -> bool:
    """检查 version 是否满足 constraint，如 '>=1.0,<2.0'。"""
    if not constraint or constraint.strip() in ("", "*"):
        return True
    ver = parse_version(version)
    for part in constraint.split(","):
        part = part.strip()
        if not part or part == "*":
            continue
        m = re.match(r"^(>=|<=|>|<|=)?\s*(\d+(?:\.\d+){0,2})$", part)
        if not m:
            raise PackageError(f"非法版本约束: {part!r}")
        op = m.group(1) or "="
        nums = [int(x) for x in m.group(2).split(".")]
        while len(nums) < 3:
            nums.append(0)
        target = (nums[0], nums[1], nums[2])
        ok = {
            ">=": ver >= target,
            ">": ver > target,
            "<=": ver <= target,
            "<": ver < target,
            "=": ver == target,
        }[op]
        if not ok:
            return False
    return True


def validate_manifest(m: dict) -> None:
    """校验 manifest 结构，非法时抛 PackageError。"""
    if not isinstance(m, dict):
        raise PackageError("manifest 必须是 JSON 对象")
    if m.get("format") != FORMAT_VERSION:
        raise PackageError(f"不支持的 format: {m.get('format')!r}（期望 {FORMAT_VERSION}）")
    name = m.get("name")
    if not isinstance(name, str) or not _NAME_RE.match(name):
        raise PackageError(f"非法包名: {name!r}")
    parse_version(m.get("version", ""))
    if m.get("arch") not in SUPPORTED_ARCHS:
        raise PackageError(
            f"非法 arch: {m.get('arch')!r}（可选: {', '.join(SUPPORTED_ARCHS)}）"
        )
    deps = m.get("depends", [])
    if not isinstance(deps, list):
        raise PackageError("depends 必须是数组")
    for d in deps:
        if not isinstance(d, dict) or "name" not in d:
            raise PackageError(f"非法依赖项: {d!r}")
        if "version" in d:
            satisfies("0.0.0", d["version"])  # 只做格式校验
    files = m.get("files")
    if not isinstance(files, list):
        raise PackageError("files 必须是数组")
    for f in files:
        if not isinstance(f, dict) or "path" not in f or "sha256" not in f:
            raise PackageError(f"非法文件条目: {f!r}")
        p = f["path"]
        if p.startswith("/") or ".." in p.split("/"):
            raise PackageError(f"非法载荷路径: {p!r}")


def load_manifest(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        m = json.load(f)
    validate_manifest(m)
    return m


def dump_manifest(m: dict) -> str:
    return json.dumps(m, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
