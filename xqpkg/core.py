"""包操作核心：构建、校验、安装、卸载、查询。"""

from __future__ import annotations

import hashlib
import json
import os
import zipfile

from . import FORMAT_VERSION
from .format import (
    PackageError,
    dump_manifest,
    load_manifest,
    parse_version,
    sha256_file,
    satisfies,
    validate_manifest,
)

DB_REL = os.path.join("var", "lib", "xqpkg", "installed.json")
_PAYLOAD_PREFIX = "files/"


# --------------------------------------------------------------------------
# 构建
# --------------------------------------------------------------------------

def _scan_payload(src_dir: str) -> list[dict]:
    """扫描 src_dir/files 下的全部文件，生成 files[] 清单。"""
    files_dir = os.path.join(src_dir, "files")
    entries: list[dict] = []
    if not os.path.isdir(files_dir):
        return entries
    for base, _dirs, names in os.walk(files_dir):
        for n in sorted(names):
            full = os.path.join(base, n)
            rel = os.path.relpath(full, files_dir).replace(os.sep, "/")
            entries.append(
                {
                    "path": rel,
                    "sha256": sha256_file(full),
                    "size": os.path.getsize(full),
                }
            )
    entries.sort(key=lambda e: e["path"])
    return entries


def build_package(src_dir: str, out_dir: str) -> str:
    """从源码目录（manifest.json + files/）构建 .xqp，返回产物路径。"""
    manifest_path = os.path.join(src_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise PackageError(f"找不到 manifest.json: {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    manifest["format"] = manifest.get("format", FORMAT_VERSION)
    manifest["files"] = _scan_payload(src_dir)  # 以实际载荷为准
    validate_manifest(manifest)

    os.makedirs(out_dir, exist_ok=True)
    fname = f"{manifest['name']}-{manifest['version']}-{manifest['arch']}.xqp"
    out_path = os.path.join(out_dir, fname)

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", dump_manifest(manifest))
        files_dir = os.path.join(src_dir, "files")
        if os.path.isdir(files_dir):
            for e in manifest["files"]:
                full = os.path.join(files_dir, e["path"].replace("/", os.sep))
                zf.write(full, _PAYLOAD_PREFIX + e["path"])

    return out_path


# --------------------------------------------------------------------------
# 读取与校验
# --------------------------------------------------------------------------

def read_archive(xqp_path: str) -> tuple[dict, zipfile.ZipFile]:
    """打开 .xqp，返回 (manifest, ZipFile)。调用方负责关闭。"""
    try:
        zf = zipfile.ZipFile(xqp_path, "r")
    except zipfile.BadZipFile as exc:
        raise PackageError(f"不是合法的 .xqp 归档: {xqp_path}") from exc
    try:
        try:
            raw = zf.read("manifest.json")
        except KeyError as exc:
            raise PackageError("归档内缺少 manifest.json") from exc
        manifest = json.loads(raw.decode("utf-8"))
        validate_manifest(manifest)
        return manifest, zf
    except Exception:
        zf.close()
        raise


def verify_package(xqp_path: str) -> list[str]:
    """逐文件校验 sha256/size，返回错误列表（空表示通过）。"""
    errors: list[str] = []
    manifest, zf = read_archive(xqp_path)
    try:
        znames = set(zf.namelist())
        for e in manifest["files"]:
            zname = _PAYLOAD_PREFIX + e["path"]
            if zname not in znames:
                errors.append(f"缺少文件: {e['path']}")
                continue
            data = zf.read(zname)
            if len(data) != e.get("size", len(data)):
                errors.append(f"大小不符: {e['path']}")
            if hashlib.sha256(data).hexdigest() != e["sha256"]:
                errors.append(f"sha256 不符: {e['path']}")
    finally:
        zf.close()
    return errors


# --------------------------------------------------------------------------
# 安装数据库
# --------------------------------------------------------------------------

def _db_path(root: str) -> str:
    return os.path.join(root, DB_REL)


def load_db(root: str) -> dict:
    p = _db_path(root)
    if not os.path.isfile(p):
        return {"installed": {}}
    with open(p, "r", encoding="utf-8") as f:
        db = json.load(f)
    db.setdefault("installed", {})
    return db


def save_db(root: str, db: dict) -> None:
    p = _db_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
        f.write("\n")


# --------------------------------------------------------------------------
# 安装 / 卸载 / 查询
# --------------------------------------------------------------------------

def install_package(root: str, xqp_path: str, force: bool = False) -> dict:
    """安装 .xqp 到 root，返回已安装的 manifest。"""
    errors = verify_package(xqp_path)
    if errors:
        raise PackageError("包校验失败:\n  " + "\n  ".join(errors))

    manifest, zf = read_archive(xqp_path)
    try:
        db = load_db(root)
        inst = db["installed"]

        # 依赖检查：缺失的依赖给出警告（--force 可跳过）
        missing: list[str] = []
        for d in manifest.get("depends", []):
            have = inst.get(d["name"])
            if have is None:
                missing.append(f"{d['name']} ({d.get('version', '*')})")
            elif not satisfies(have.get("version", "0.0.0"), d.get("version")):
                missing.append(
                    f"{d['name']} (需要 {d.get('version')}，已装 {have.get('version')})"
                )
        if missing and not force:
            raise PackageError(
                "缺少依赖（用 --force 忽略）:\n  " + "\n  ".join(missing)
            )

        # 解压载荷
        for e in manifest["files"]:
            zname = _PAYLOAD_PREFIX + e["path"]
            dest = os.path.join(root, e["path"].replace("/", os.sep))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(zname) as src, open(dest, "wb") as out:
                out.write(src.read())

        inst[manifest["name"]] = {
            "version": manifest["version"],
            "arch": manifest["arch"],
            "files": [e["path"] for e in manifest["files"]],
            "depends": manifest.get("depends", []),
        }
        save_db(root, db)
        return manifest
    finally:
        zf.close()


def remove_package(root: str, name: str) -> None:
    db = load_db(root)
    rec = db["installed"].pop(name, None)
    if rec is None:
        raise PackageError(f"未安装: {name}")
    # 反向依赖保护
    for other, info in db["installed"].items():
        for d in info.get("depends", []):
            if d.get("name") == name:
                raise PackageError(f"{other} 依赖 {name}，不能卸载")
    for rel in rec.get("files", []):
        full = os.path.join(root, rel.replace("/", os.sep))
        if os.path.isfile(full):
            os.remove(full)
    save_db(root, db)


def list_installed(root: str) -> list[dict]:
    db = load_db(root)
    out = []
    for name in sorted(db["installed"]):
        r = db["installed"][name]
        out.append({"name": name, "version": r.get("version"), "arch": r.get("arch")})
    return out


def package_info(xqp_path: str) -> dict:
    manifest, zf = read_archive(xqp_path)
    zf.close()
    return manifest
