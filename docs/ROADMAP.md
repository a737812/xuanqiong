# 玄穹路线图

## P0 · 立骨架（第 1-2 周）

- [x] 定名：玄穹 / XuanQiong，代号 xq
- [x] 仓库结构、LICENSE、README
- [x] 架构文档、包格式规范、ARM64 路线
- [x] xqpkg 包管理器骨架（build / install / remove / list / info / search / index / verify）
- [x] 单元测试
- [x] GitHub Actions 三流水线
- [ ] 第一个 `xq-base` 包
- [ ] 第一个 ISO（原样打包上游 ReactOS 构建产物）

## P1 · 能装能卸（第 1-2 月）

- [ ] 依赖解析完整化（版本约束 + 循环检测）
- [ ] `xqpkg update` 升级链路
- [ ] 仓库索引上线（GitHub Pages）
- [ ] `distro/iso` 组装脚本（ISO 9660 引导）
- [ ] QEMU 冒烟测试（启动 → 登录壳 → 执行 1 条命令 → 退出）
- [ ] nightly 通道

## P2 · 像个发行版（第 3-6 月）

- [ ] 自研 shell `xq-sh`
- [ ] 控制面板 `xq-control`
- [ ] A/B 双槽更新 + 回滚
- [ ] 差量更新
- [ ] x86_64 主推，i386 兼容
- [ ] beta 通道

## P3 · 像个强大系统（半年+）

- [ ] 桌面环境可用
- [ ] 完整包仓库（> 100 包）
- [ ] 首个正式版 1.0
- [ ] ARM64 内核移植推进（见 ARM64.md）
- [ ] 社区、文档站、贡献指南

## 不做 / 红线

- 不重写内核，只跟踪上游 + 补丁层
- 不引入任何微软代码或反编译产物（clean-room 红线）
- 不宣传「替代 Windows」，定位是「NT 发行版」
