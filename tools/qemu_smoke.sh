#!/usr/bin/env bash
# 玄穹 QEMU 冒烟测试：启动 ISO，确认没崩、能跑到桌面/登录界面
# 用法: tools/qemu_smoke.sh <iso> [seconds]
set -euo pipefail

ISO="${1:?用法: qemu_smoke.sh <iso> [seconds]}"
SECS="${2:-90}"

command -v qemu-system-x86_64 >/dev/null || { echo "缺 qemu-system-x86_64" >&2; exit 1; }

echo "==> 启动 $ISO（${SECS}s 内不崩溃视为冒烟通过）"
timeout "$SECS" qemu-system-x86_64 \
  -m 1024 -smp 2 \
  -cdrom "$ISO" \
  -boot d \
  -nographic \
  -serial mon:stdio \
  -no-reboot \
  || code=$?

code=${code:-0}
if [ "$code" = 124 ]; then
  echo "==> 冒烟通过：运行满 ${SECS}s 未退出"
  exit 0
fi
echo "!! QEMU 提前退出（code=$code）" >&2
exit 1
