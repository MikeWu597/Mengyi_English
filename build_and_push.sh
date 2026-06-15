#!/usr/bin/env bash
# 构建 Docker 镜像并推送到阿里云 ACR
set -euo pipefail
cd "$(dirname "$0")"

# ── 配置（改成你自己的）──
ACR_REGISTRY="registry.cn-hangzhou.aliyuncs.com"
ACR_NAMESPACE="your-namespace"
IMAGE_NAME="tex-renderer"
IMAGE_TAG="v1.0.0"

FULL_TAG="${ACR_REGISTRY}/${ACR_NAMESPACE}/${IMAGE_NAME}:${IMAGE_TAG}"

echo "Building ${FULL_TAG} ..."
docker build -t "${FULL_TAG}" -f Dockerfile .

echo "Build done. Image size:"
docker images "${FULL_TAG}" --format "{{.Size}}"

echo "Pushing ${FULL_TAG} ..."
docker push "${FULL_TAG}"

echo "Done! Now configure FC to use: ${FULL_TAG}"
