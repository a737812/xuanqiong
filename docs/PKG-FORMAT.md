# .xqp 包格式规范

版本：1（`format: 1`）

## 1. 文件结构

`.xqp` 是一个标准 zip 归档，文件名约定：

```
<name>-<version>-<arch>.xqp
```

例如 `xq-base-0.1.0-x86_64.xqp`。

归档内：

```
manifest.json        # 必须，包元数据
files/...            # 载荷，路径相对目标根（如 files/bin/xq-sh.exe）
```

## 2. manifest.json

```json
{
  "format": 1,
  "name": "xq-base",
  "version": "0.1.0",
  "arch": "x86_64",
  "summary": "玄穹基础文件",
  "description": "玄穹发行版的基础包，提供核心用户态。",
  "license": "Apache-2.0",
  "depends": [
    {"name": "xq-kernel", "version": ">=0.4.16"}
  ],
  "files": [
    {"path": "bin/xq-sh.exe", "sha256": "...", "size": 12345}
  ]
}
```

### 字段

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `format` | int | 是 | 格式版本，当前恒为 `1` |
| `name` | string | 是 | 包名（小写、`-` 或 `_` 分隔） |
| `version` | string | 是 | 语义化版本 `MAJOR.MINOR.PATCH` |
| `arch` | string | 是 | `i386` / `x86_64` / `arm64` / `any` |
| `summary` | string | 否 | 一行简介 |
| `description` | string | 否 | 详细描述 |
| `license` | string | 否 | SPDX 表达式 |
| `depends` | array | 否 | 依赖列表，元素 `{name, version}` |
| `files` | array | 是 | 载荷清单，每条含 `path` / `sha256` / `size` |

### 版本约束

`depends[].version` 支持：

- `*` 或省略：任意版本
- `>=1.0`、`>1.0`、`<=2.0`、`<2.0`、`=1.2.3`
- 逗号分隔后可写多个约束，如 `>=1.0,<2.0`

## 3. 完整性

- 每个载荷文件在 `files[]` 里有 `sha256` 与 `size`
- `xqpkg verify` 逐文件校验
- 归档内 manifest 与 files[] 不一致时拒绝安装

## 4. 安装数据库

`<root>/var/lib/xqpkg/installed.json`：

```json
{
  "installed": {
    "xq-base": {
      "version": "0.1.0",
      "arch": "x86_64",
      "files": ["bin/xq-sh.exe"]
    }
  }
}
```

## 5. 仓库索引

`repo/index.json`：

```json
{
  "format": 1,
  "packages": {
    "xq-base": {
      "versions": {
        "0.1.0": {
          "arch": "x86_64",
          "file": "xq-base-0.1.0-x86_64.xqp",
          "sha256": "...",
          "size": 12345
        }
      }
    }
  }
}
```
