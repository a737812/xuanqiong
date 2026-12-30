"""xqpkg 单元测试（标准库 unittest，零依赖）。"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from xqpkg.core import (  # noqa: E402
    build_package,
    install_package,
    list_installed,
    remove_package,
    verify_package,
)
from xqpkg.format import PackageError, parse_version, satisfies, validate_manifest  # noqa: E402
from xqpkg.repo import build_index, load_index, search  # noqa: E402


def _make_pkg(base, name, version="1.0.0", arch="x86_64", depends=None, files=None):
    """在 base 下造一个包源码目录，返回目录路径。"""
    d = os.path.join(base, name)
    os.makedirs(os.path.join(d, "files"), exist_ok=True)
    manifest = {
        "format": 1,
        "name": name,
        "version": version,
        "arch": arch,
        "summary": f"{name} 测试包",
        "license": "Apache-2.0",
        "depends": depends or [],
        "files": [],
    }
    with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    for rel, content in (files or {"bin/hello.txt": "hello"}).items():
        p = os.path.join(d, "files", rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
    return d


class TestFormat(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(parse_version("0.4.16"), (0, 4, 16))
        with self.assertRaises(PackageError):
            parse_version("1.0")

    def test_satisfies(self):
        self.assertTrue(satisfies("1.2.3", ">=1.0"))
        self.assertTrue(satisfies("1.2.3", ">=1.0,<2.0"))
        self.assertFalse(satisfies("2.0.0", ">=1.0,<2.0"))
        self.assertTrue(satisfies("1.2.3", "*"))
        self.assertTrue(satisfies("1.2.3", None))

    def test_validate_manifest(self):
        ok = {
            "format": 1, "name": "xq-base", "version": "0.1.0",
            "arch": "x86_64", "files": [],
        }
        validate_manifest(ok)
        bad_arch = dict(ok, arch="mips")
        with self.assertRaises(PackageError):
            validate_manifest(bad_arch)
        bad_name = dict(ok, name="Bad Name")
        with self.assertRaises(PackageError):
            validate_manifest(bad_name)
        bad_path = dict(ok, files=[{"path": "../evil", "sha256": "x"}])
        with self.assertRaises(PackageError):
            validate_manifest(bad_path)


class TestBuildInstall(unittest.TestCase):
    def test_full_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _make_pkg(tmp, "xq-demo", files={
                "bin/app.exe": "binary",
                "share/doc/readme.txt": "文档",
            })
            out = os.path.join(tmp, "dist")
            xqp = build_package(src, out)
            self.assertTrue(os.path.isfile(xqp))
            self.assertIn("xq-demo-1.0.0-x86_64.xqp", xqp)
            self.assertEqual(verify_package(xqp), [])

            root = os.path.join(tmp, "root")
            m = install_package(root, xqp)
            self.assertEqual(m["name"], "xq-demo")
            self.assertTrue(os.path.isfile(os.path.join(root, "bin", "app.exe")))
            with open(os.path.join(root, "share", "doc", "readme.txt"),
                      encoding="utf-8") as rf:
                self.assertEqual(rf.read(), "文档")
            self.assertEqual(len(list_installed(root)), 1)

            remove_package(root, "xq-demo")
            self.assertEqual(list_installed(root), [])
            self.assertFalse(os.path.isfile(os.path.join(root, "bin", "app.exe")))

    def test_missing_dep_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _make_pkg(tmp, "xq-app", depends=[{"name": "xq-base", "version": ">=1.0.0"}])
            xqp = build_package(src, os.path.join(tmp, "dist"))
            root = os.path.join(tmp, "root")
            with self.assertRaises(PackageError):
                install_package(root, xqp)
            install_package(root, xqp, force=True)  # --force 可绕过
            self.assertEqual(len(list_installed(root)), 1)

    def test_dep_satisfied(self):
        with tempfile.TemporaryDirectory() as tmp:
            base_src = _make_pkg(tmp, "xq-base", version="1.0.0")
            base_xqp = build_package(base_src, os.path.join(tmp, "dist"))
            app_src = _make_pkg(tmp, "xq-app", depends=[{"name": "xq-base", "version": ">=1.0.0"}])
            app_xqp = build_package(app_src, os.path.join(tmp, "dist"))
            root = os.path.join(tmp, "root")
            install_package(root, base_xqp)
            install_package(root, app_xqp)  # 不应抛错
            self.assertEqual(len(list_installed(root)), 2)
            # 反向依赖：xq-app 依赖 xq-base，不能先删 xq-base
            with self.assertRaises(PackageError):
                remove_package(root, "xq-base")

    def test_tamper_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _make_pkg(tmp, "xq-tamper")
            xqp = build_package(src, os.path.join(tmp, "dist"))
            # 魔改 zip 内文件内容
            import zipfile
            with zipfile.ZipFile(xqp, "a") as zf:
                zf.writestr("files/bin/hello.txt", "tampered")
            self.assertTrue(verify_package(xqp))


class TestRepo(unittest.TestCase):
    def test_index_and_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = os.path.join(tmp, "dist")
            build_package(_make_pkg(tmp, "xq-base", version="0.1.0"), dist)
            build_package(_make_pkg(tmp, "xq-base", version="0.2.0"), dist)
            build_package(_make_pkg(tmp, "other", arch="arm64"), dist)
            idx_path = os.path.join(tmp, "repo", "index.json")
            idx = build_index(dist, idx_path)
            self.assertIn("xq-base", idx["packages"])
            # 版本从新到旧
            versions = list(idx["packages"]["xq-base"]["versions"])
            self.assertEqual(versions, ["0.2.0", "0.1.0"])
            loaded = load_index(idx_path)
            rows = search(loaded, "base")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["latest"], "0.2.0")
            # arm64 包被识别
            self.assertEqual(loaded["packages"]["other"]["versions"]["1.0.0"]["arch"], "arm64")


if __name__ == "__main__":
    unittest.main()
