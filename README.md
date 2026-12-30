# 玄穹 · XuanQiong

> **NT 定义内核，玄穹定义发行版。**
> 基于 ReactOS NT 内核的世界第一个 NT 发行版。

[![CI](https://github.com/a737812/xuanqiong/actions/workflows/ci.yml/badge.svg)](https://github.com/a737812/xuanqiong/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)
![Kernel](https://img.shields.io/badge/kernel-GPL--2.0--or--later-green)

---

## 什么是玄穹

Linux 世界曾经只有内核，直到有人把它和一套用户态、一个包管理器、一份发布策略
打包成「发行版」。三十年后，NT 内核世界仍然只有 ReactOS 这个一体化整体——
**还没有人做过「NT 发行版」这件事。**

玄穹就是把「内核」和「发行版」拆开的那个第一次：

| 层 | 玄穹的定义 |
|---|---|
| 内核 | ReactOS NT 兼容内核（ntoskrnl / HAL / win32k），我们跟踪上游 + 打补丁 |
| 系统组件 | Win32 子系统、csrss、驱动模型 |
| 用户态 | 自研 shell、控制面板、常用软件 |
| 包管理 | **xqpkg** —— .xqp 包格式 + CLI + 静态索引仓库 |
| 更新 | 差量更新 + A/B 双槽回滚 |
| 发布 | GitHub Actions 全自动构建，nightly / beta / stable 三通道 |

**NT 是内核，玄穹是发行版。**

## 名字

**玄穹**（XuanQiong）——「玄」是玄妙深邃，「穹」是天穹。
内核是地基，玄穹是罩在整个 NT 世界之上的天穹。代号 `xq`。

## 仓库结构

```
xuanqiong/
├── xqpkg/              # 包管理器（Python 标准库，零依赖）
├── distro/             # 发行版工程
│   ├── kernel/         # 上游跟踪 + 补丁层
│   ├── packages/       # 包定义
│   └── iso/            # 镜像组装
├── tools/              # 构建 / 打包 / QEMU 冒烟脚本
├── docs/               # 架构、路线图、包格式、ARM64 路线
├── tests/              # xqpkg 单元测试
└── .github/workflows/  # CI 流水线
```

## 快速开始

```bash
# 验证包管理器
python3 -m pytest tests/ -q

# 打一个包
python3 -m xqpkg build ./distro/packages/base-files -o dist/

# 安装到指定根目录
python3 -m xqpkg install dist/base-files-0.1.0-x86_64.xqp --root /tmp/xqroot
```

## 文档

- [架构设计](docs/ARCHITECTURE.md)
- [路线图](docs/ROADMAP.md)
- [.xqp 包格式规范](docs/PKG-FORMAT.md)
- [ARM64 支持路线](docs/ARM64.md)

## 许可证

- 发行版工程（xqpkg、构建脚本、文档）：**Apache-2.0**
- 内核补丁层（fork 自 ReactOS）：**GPL-2.0-or-later**
- 民间发行版，与 ReactOS Foundation 无隶属关系；不含任何微软代码或反编译产物。
