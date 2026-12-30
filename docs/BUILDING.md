# 构建指南

## 包管理器（随时可跑）

```bash
# 单元测试
python3 -m unittest discover -s tests -v

# 构建全部包 + 索引
bash tools/build_packages.sh dist

# 本地验证安装
python3 -m xqpkg install dist/xq-base-0.1.0-x86_64.xqp --root /tmp/xqroot
python3 -m xqpkg list --root /tmp/xqroot
```

## ISO（需要完整构建环境）

`tools/build_iso.sh` 会：克隆 ReactOS 上游 → 打 `distro/kernel/patches/*.patch`
→ CMake + Ninja 构建 bootcd → 组装玄穹 ISO。

依赖：`cmake ninja-build xorriso`，以及 ReactOS 官方工具链（RosBE 或等效
的 mingw-w64 交叉编译器）。在 GitHub Actions 上由 `build-iso.yml` 自动执行。

## 加一个新包

1. 新建 `distro/packages/<名字>/manifest.json`（参考 xq-base）
2. 把文件放进 `distro/packages/<名字>/files/`
3. `bash tools/build_packages.sh dist` —— files[] 清单会自动生成
4. 提交，`Repo Index` workflow 会自动重建 `repo/index.json`
