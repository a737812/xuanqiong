"""xqpkg 命令行界面。"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .core import (
    build_package,
    install_package,
    list_installed,
    package_info,
    remove_package,
    verify_package,
)
from .format import PackageError
from .repo import build_index, load_index, search


def _cmd_build(args: argparse.Namespace) -> int:
    out = build_package(args.src, args.out)
    print(f"已构建: {out}")
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    manifest = install_package(args.root, args.package, force=args.force)
    print(f"已安装: {manifest['name']} {manifest['version']} ({manifest['arch']})")
    return 0


def _cmd_remove(args: argparse.Namespace) -> int:
    remove_package(args.root, args.name)
    print(f"已卸载: {args.name}")
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    rows = list_installed(args.root)
    if not rows:
        print("（未安装任何包）")
        return 0
    w = max(len(r["name"]) for r in rows)
    for r in rows:
        print(f"{r['name']:<{w}}  {r['version']}  {r['arch']}")
    return 0


def _cmd_info(args: argparse.Namespace) -> int:
    m = package_info(args.package)
    print(f"名称: {m['name']}")
    print(f"版本: {m['version']}")
    print(f"架构: {m['arch']}")
    if m.get("summary"):
        print(f"简介: {m['summary']}")
    if m.get("license"):
        print(f"许可: {m['license']}")
    deps = m.get("depends", [])
    if deps:
        print("依赖:")
        for d in deps:
            print(f"  - {d['name']} {d.get('version', '*')}")
    print(f"文件数: {len(m.get('files', []))}")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    errors = verify_package(args.package)
    if errors:
        print("校验失败:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print("校验通过")
    return 0


def _cmd_index(args: argparse.Namespace) -> int:
    index = build_index(args.dir, args.out)
    print(f"已生成索引: {args.out}（{len(index['packages'])} 个包）")
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    index = load_index(args.index)
    rows = search(index, args.keyword)
    if not rows:
        print("（无匹配）")
        return 0
    for r in rows:
        print(f"{r['name']}  {r['latest']}  {r['arch']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="xqpkg", description="玄穹（XuanQiong）包管理器"
    )
    p.add_argument("--version", action="version", version=f"xqpkg {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="从源码目录构建 .xqp")
    b.add_argument("src", help="包源码目录（含 manifest.json 与 files/）")
    b.add_argument("-o", "--out", default="dist", help="输出目录")
    b.set_defaults(func=_cmd_build)

    i = sub.add_parser("install", help="安装 .xqp")
    i.add_argument("package", help=".xqp 文件路径")
    i.add_argument("--root", default="/", help="安装根目录")
    i.add_argument("--force", action="store_true", help="忽略依赖缺失")
    i.set_defaults(func=_cmd_install)

    r = sub.add_parser("remove", help="卸载包")
    r.add_argument("name")
    r.add_argument("--root", default="/")
    r.set_defaults(func=_cmd_remove)

    ls = sub.add_parser("list", help="列出已安装包")
    ls.add_argument("--root", default="/")
    ls.set_defaults(func=_cmd_list)

    info = sub.add_parser("info", help="查看 .xqp 信息")
    info.add_argument("package")
    info.set_defaults(func=_cmd_info)

    v = sub.add_parser("verify", help="校验 .xqp 完整性")
    v.add_argument("package")
    v.set_defaults(func=_cmd_verify)

    idx = sub.add_parser("index", help="生成仓库索引 index.json")
    idx.add_argument("dir", help="存放 .xqp 的目录")
    idx.add_argument("-o", "--out", default="repo/index.json")
    idx.set_defaults(func=_cmd_index)

    s = sub.add_parser("search", help="在索引中搜索包")
    s.add_argument("keyword")
    s.add_argument("--index", default="repo/index.json")
    s.set_defaults(func=_cmd_search)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except PackageError as exc:
        print(f"xqpkg: {exc}", file=sys.stderr)
        return 1
