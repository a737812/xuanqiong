"""仓库索引：扫描 .xqp 目录生成 index.json，以及搜索。"""

from __future__ import annotations

import hashlib
import json
import os

from . import FORMAT_VERSION
from .format import PackageError, parse_version
from .core import read_archive


def build_index(xqp_dir: str, out_path: str) -> dict:
    """扫描目录下所有 .xqp，生成静态索引 index.json。"""
    packages: dict[str, dict] = {}
    for name in sorted(os.listdir(xqp_dir)):
        if not name.endswith(".xqp"):
            continue
        path = os.path.join(xqp_dir, name)
        manifest, zf = read_archive(path)
        zf.close()
        pkg = packages.setdefault(manifest["name"], {"versions": {}})
        pkg["versions"][manifest["version"]] = {
            "arch": manifest["arch"],
            "file": name,
            "sha256": _file_sha256(path),
            "size": os.path.getsize(path),
        }

    # 每个包的版本按语义版本从新到旧排序
    for pkg in packages.values():
        ordered = sorted(
            pkg["versions"].items(),
            key=lambda kv: parse_version(kv[0]),
            reverse=True,
        )
        pkg["versions"] = dict(ordered)

    index = {"format": FORMAT_VERSION, "packages": packages}
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return index


def _file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_index(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        index = json.load(f)
    if index.get("format") != FORMAT_VERSION:
        raise PackageError(f"索引 format 不支持: {index.get('format')!r}")
    return index


def search(index: dict, keyword: str) -> list[dict]:
    """按包名子串搜索索引。"""
    kw = keyword.lower()
    out = []
    for name, pkg in index.get("packages", {}).items():
        if kw in name.lower():
            latest = next(iter(pkg["versions"].items()), None)
            out.append(
                {
                    "name": name,
                    "latest": latest[0] if latest else None,
                    "arch": latest[1]["arch"] if latest else None,
                    "versions": len(pkg["versions"]),
                }
            )
    return out
