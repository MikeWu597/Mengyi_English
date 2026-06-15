# tex-renderer — xelatex → PDF 渲染服务

部署到**阿里云函数计算 FC（Custom Container）**，接收 `.tex` 内容，返回编译好的 PDF。

## 文件结构

```
Docker/
├── Dockerfile          # 容器构建文件
├── app.py              # Flask HTTP 服务（POST /render）
├── fonts/              # 编译时需要的字体（模板用 Path=./ 查找）
│   ├── NotoSans-ExtraBold.ttf
│   ├── NotoSans-ExtraBoldItalic.ttf
│   ├── NotoSansSC-ExtraBold.ttf
│   └── ocrb10.otf
├── build_and_push.ps1  # Windows 构建 & 推送脚本
├── build_and_push.sh   # Linux/macOS 构建 & 推送脚本
├── test_local.py       # 本地测试
└── README.md
```

## 快速开始

### 1. 本地测试

```bash
# 构建镜像
docker build -t tex-renderer -f Dockerfile .

# 启动容器
docker run -p 9000:9000 tex-renderer

# 另开终端测试
python test_local.py
# 或
curl -X POST --data-binary @../yt_both.tex http://localhost:9000/render -o test.pdf
```

### 2. 推送到阿里云 ACR

编辑 `build_and_push.sh`（或 `.ps1`），替换：
- `ACR_REGISTRY` — 你的 ACR 地域
- `ACR_NAMESPACE` — 你的命名空间

然后：

```bash
# 先登录
docker login --username=<阿里云账号> registry.cn-hangzhou.aliyuncs.com

# 构建 & 推送
bash build_and_push.sh
```

### 3. 阿里云 FC 配置

| 配置项 | 建议值 |
|---|---|
| **部署方式** | Custom Container |
| **镜像** | `registry.cn-hangzhou.aliyuncs.com/<namespace>/tex-renderer:v1.0.0` |
| **监听端口** | 9000 |
| **内存** | 1 GB（至少 512 MB） |
| **超时时间** | 120 秒 |
| **单实例并发** | 1–5（xelatex 单线程，靠多实例水平扩展） |
| **健康检查** | `GET /health` |

### 4. 调用

```bash
curl -X POST \
  --data-binary @document.tex \
  https://<fc-http-trigger-url>/render \
  -o output.pdf
```

## API

### `POST /render`

- **Content-Type**: `text/plain`（或任意，body 为 .tex 原文）
- **Body**: 完整的 `.tex` 源码（UTF-8）
- **成功返回**: `200` + PDF 文件（`Content-Type: application/pdf`）
- **错误返回**: JSON `{"error": "..."}`

### `GET /health`

返回 `{"status":"ok","xelatex":"available"}` 或 503。

## 依赖的 TeX 包

| 宏包 | 用途 |
|---|---|
| `ctexart` (ctex) | 中文文档类 |
| `fontspec` | 系统字体加载 |
| `geometry` | 页面边距 |
| `fancyhdr` | 自定义页眉页脚 |
| `xcolor` | 颜色 |
| `array` | 表格列格式 |
| `tabularx` | 自适应表格宽度 |
| `amssymb` | 数学符号（□） |
| `multicol` | 多栏排版 |

## 镜像大小

约 450–500 MB（解压），推送 ACR 后压缩约 200–250 MB。
