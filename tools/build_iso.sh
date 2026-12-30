#!/usr/bin/env bash
# 玄穹 ISO 构建脚本（CI 用）
#
# 流程：
#   1. 克隆 ReactOS 上游固定 ref
#   2. 叠加 distro/kernel/patches/*.patch
#   3. CMake + Ninja 构建 bootcd
#   4. 组装玄穹 ISO：上游 ISO 载荷 + xq 用户态 + 包
#
# 环境变量：
#   ARCH=x86_64|i386       目标架构（默认 x86_64）
#   UPSTREAM_REF           ReactOS 上游 ref（默认读 track.conf）
#   WORK                   工作目录（默认 .build）
set -euo pipefail
cd "$(dirname "$0")/.."

ARCH="${ARCH:-x86_64}"
WORK="${WORK:-.build}"
REF="${UPSTREAM_REF:-$(grep -E '^upstream_ref' distro/kernel/track.conf | cut -d= -f2- | tr -d ' ')}"
mkdir -p "$WORK"

echo "==> 架构: $ARCH  上游: ReactOS@$REF"

# 1. 拉上游
if [ ! -d "$WORK/reactos/.git" ]; then
  git clone --depth 1 --branch "$REF" https://github.com/reactos/reactos.git "$WORK/reactos"
fi

# 2. 打补丁
for p in distro/kernel/patches/*.patch; do
  [ -e "$p" ] || continue
  echo "==> 应用补丁 $p"
  git -C "$WORK/reactos" apply --whitespace=nowarn "$p"
done

# 3. 构建（ReactOS 官方构建系统：CMake + Ninja）
#    需要预先装好 RosBE 或等效工具链
if [ "$ARCH" = "x86_64" ] || [ "$ARCH" = "i386" ]; then
  REACTOS_ARCH=$([ "$ARCH" = "x86_64" ] && echo amd64 || echo i386)
  cmake -S "$WORK/reactos" -B "$WORK/build-$ARCH" -G Ninja \
    -DARCH="$REACTOS_ARCH" -DENABLE_ROSTESTS=0
  cmake --build "$WORK/build-$ARCH" --target bootcd
else
  echo "!! 内核层暂不支持 $ARCH（见 docs/ARM64.md），跳过内核构建" >&2
  exit 2
fi

# 4. 找上游 ISO
ISO=$(find "$WORK/build-$ARCH" -name '*bootcd*.iso' | head -1)
[ -n "$ISO" ] || { echo "未产出 ISO" >&2; exit 1; }

# 5. 组装玄穹 ISO：拷贝上游 ISO 并在 /xq 下放入包与发行版标识
OUT="xuanqiong-${ARCH}-$(date +%Y%m%d).iso"
if command -v xorriso >/dev/null 2>&1; then
  mkdir -p "$WORK/iso_extra/xq"
  cp dist/*.xqp "$WORK/iso_extra/xq/" 2>/dev/null || true
  cp repo/index.json "$WORK/iso_extra/xq/" 2>/dev/null || true
  cp distro/iso/* "$WORK/iso_extra/xq/" 2>/dev/null || true
  xorriso -indev "$ISO" -outdev "$OUT" \
    -map "$WORK/iso_extra/xq" /xq
else
  cp "$ISO" "$OUT"
  echo "注意: 未安装 xorriso，直接复用上游 ISO（未注入 /xq 载荷）"
fi

echo "==> 产物: $OUT"
