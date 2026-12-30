# 玄穹架构设计

## 总览

```
┌──────────────────────────────────────────────────────────┐
│  Layer 5  发布   GitHub Actions → ISO / 镜像 / 仓库索引   │
├──────────────────────────────────────────────────────────┤
│  Layer 4  更新   差量更新 + A/B 双槽回滚                  │
├──────────────────────────────────────────────────────────┤
│  Layer 3  包管理  xqpkg · .xqp 包格式 · 静态索引仓库       │
├──────────────────────────────────────────────────────────┤
│  Layer 2  用户态  玄穹 shell · 控制面板 · 常用软件         │
├──────────────────────────────────────────────────────────┤
│  Layer 1  系统组件 Win32 子系统 · csrss · 驱动模型         │
├──────────────────────────────────────────────────────────┤
│  Layer 0  内核   ntoskrnl · HAL · win32k（ReactOS 上游）   │
└──────────────────────────────────────────────────────────┘
```

## Layer 0 · 内核

- **来源**：`reactos/reactos`（GPL-2.0-or-later）
- **策略**：上游跟踪 + 补丁层。`distro/kernel/patches/` 按编号存放补丁，
  `distro/kernel/track.conf` 固定上游 commit SHA。
- **不修改**：不重写内核，不做私人分支（private fork），保持可回退。
- **内核包**：内核本身以 `xq-kernel` 包形式发布，版本号 `上游版本-xqN`。

## Layer 1 · 系统组件

ReactOS 的 Win32 子系统（`csrss`、`smss`、`win32k`、`ndis` 等）作为
`xq-subsystem` 包。与内核同源构建，但独立版本号、独立打包。

## Layer 2 · 用户态

- `xq-sh`：玄穹 shell（可替换为 cmd / PowerShell 兼容层）
- `xq-control`：控制面板
- 应用包从包仓库安装

用户态不链接内核代码，与内核之间是进程边界，许可证独立（Apache-2.0）。

## Layer 3 · 包管理（核心创新点）

### .xqp 包格式

一个 `.xqp` 是 zip 归档：

```
foo-1.0.0-x86_64.xqp
├── manifest.json      # 元数据：name/version/arch/deps/checksums
└── files/             # 载荷，按目标路径组织
    ├── bin/foo.exe
    └── lib/...
```

manifest 关键字段见 [PKG-FORMAT.md](PKG-FORMAT.md)。

### 包管理器 `xqpkg`

- 纯 Python 标准库，零依赖，可在 Windows / Linux / 任意有 Python 的地方跑
- 子命令：`build / install / remove / list / info / search / update / verify / index`
- 多架构：`arch` 字段（`i386` / `x86_64` / `arm64`）
- 依赖解析：按 name + 版本约束（`>=1.0,<2.0`）做最小拓扑排序
- 安装数据库：`<root>/var/lib/xqpkg/installed.json`

### 仓库

- 索引：`repo/index.json`（GitHub Pages 托管，纯静态）
- 包文件：GitHub Releases 附件
- 无服务器，纯静态，CDN 友好

## Layer 4 · 更新

- **差量更新**：基于文件级 diff（新增/修改/删除清单）
- **A/B 双槽**：`/xq/a` 与 `/xq/b`，启动时选健康槽；新版本写入闲置槽，
  启动失败自动回滚（借鉴 Android A/B OTA）
- **通道**：nightly → beta → stable

## Layer 5 · 发布

GitHub Actions：

| workflow | 触发 | 产物 |
|---|---|---|
| `ci.yml` | push / PR | 单元测试、包构建校验 |
| `build-iso.yml` | 手动 / 定时 | x86_64 / arm64 ISO、QEMU 冒烟 |
| `repo-index.yml` | 包变更 | 重建 `repo/index.json` |

## 多架构策略

玄穹从第一天就是多架构的：

| 架构 | 状态 | 说明 |
|---|---|---|
| `x86_64` | 第一目标 | ReactOS 主战场，2026 年 x64 已能启动现代硬件 |
| `i386` | 兼容目标 | ReactOS 传统支持 |
| `arm64` | 规划中 | 见 [ARM64.md](ARM64.md) |

包、索引、构建矩阵全部带 `arch` 维度，不把架构写死。
