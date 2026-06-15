<#
.SYNOPSIS
  构建 Docker 镜像并推送到阿里云 ACR（容器镜像服务）

.DESCRIPTION
  用法：
    1. 修改下方变量为你的阿里云 ACR 信息
    2. 在 PowerShell 中运行此脚本

  前置条件：
    - Docker Desktop 已安装并运行
    - 已登录阿里云 ACR：docker login --username=<你的阿里云账号> registry.cn-hangzhou.aliyuncs.com
#>

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# ── 配置（改成你自己的）──
$ACR_REGISTRY = "registry.cn-hangzhou.aliyuncs.com"  # 或 cn-shanghai / cn-beijing …
$ACR_NAMESPACE = "your-namespace"                      # ACR 命名空间
$IMAGE_NAME    = "tex-renderer"
$IMAGE_TAG     = "v1.0.0"

# ── 构建 ──
$fullTag = "$ACR_REGISTRY/$ACR_NAMESPACE/$IMAGE_NAME`:$IMAGE_TAG"

Write-Host "Building $fullTag ..." -ForegroundColor Cyan
docker build -t $fullTag -f Dockerfile .

if ($LASTEXITCODE -ne 0) {
    Write-Host "Build failed!" -ForegroundColor Red
    exit 1
}

Write-Host "Build done. Image size:" -ForegroundColor Green
docker images $fullTag --format "{{.Size}}"

# ── 推送 ──
Write-Host "Pushing $fullTag ..." -ForegroundColor Cyan
docker push $fullTag

Write-Host "Done! Now configure FC to use: $fullTag" -ForegroundColor Green
