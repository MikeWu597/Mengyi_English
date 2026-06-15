"""
xelatex → PDF 渲染服务
部署到阿里云函数计算 FC（Custom Container）

POST /render   body = .tex 原文  → 返回 PDF
GET  /health   健康检查
GET  /         服务信息
"""

import os
import subprocess
import tempfile
import shutil
import logging
from pathlib import Path
from flask import Flask, request, send_file, jsonify

# ── 配置 ──
FONTS_DIR = Path("/app/fonts")
COMPILE_TIMEOUT = 60          # xelatex 编译超时（秒）
MAX_TEX_SIZE = 2 * 1024 * 1024  # 最大 .tex 文件大小 2MB
FC_PORT = int(os.environ.get("FC_SERVER_PORT", 9000))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tex-renderer")

app = Flask(__name__)


# ═══════════════════════════════════════════════════════════════
# 核心：编译 .tex → PDF
# ═══════════════════════════════════════════════════════════════

def compile_tex(tex_path: Path, work_dir: Path) -> tuple[Path | None, str]:
    """
    在 work_dir 中运行 xelatex 编译 .tex 文件。
    返回 (pdf_path, stderr) 或 (None, error_message)
    """
    log.info(f"Compiling {tex_path.name} in {work_dir}")
    result = subprocess.run(
        [
            "xelatex",
            "-interaction=nonstopmode",   # 遇错误不停下来等用户输入
            "-halt-on-error",             # 但遇到致命错误就退出
            "-no-shell-escape",            # 安全：禁止 \write18 调用外部命令
            tex_path.name,
        ],
        cwd=str(work_dir),
        capture_output=True,
        timeout=COMPILE_TIMEOUT,
    )

    stderr = result.stderr.decode("utf-8", errors="replace")
    stdout = result.stdout.decode("utf-8", errors="replace")

    if result.returncode != 0:
        # 提取传统 TeX 错误行（以 ! 开头）
        error_lines = [line for line in stdout.split("\n") if line.startswith("!")]
        summary = "\n".join(error_lines[:10]) or stderr[-1000:]
        return None, f"xelatex exited {result.returncode}:\n{summary}"

    pdf_path = work_dir / tex_path.with_suffix(".pdf").name
    if not pdf_path.exists():
        return None, f"PDF not generated. xelatex output:\n{stdout[-2000:]}"

    return pdf_path, ""


def compile_twice(tex_path: Path, work_dir: Path) -> tuple[Path | None, str]:
    """
    两次编译：解决目录/页码/交叉引用需要两遍的问题。
    第一次构建页码信息，第二次写入最终 PDF。
    """
    # 第一遍
    pdf, err = compile_tex(tex_path, work_dir)
    if pdf is None:
        return None, err
    # 第二遍（用 .aux 文件中的信息补全页码等）
    pdf, err = compile_tex(tex_path, work_dir)
    return pdf, err


# ═══════════════════════════════════════════════════════════════
# Flask 路由
# ═══════════════════════════════════════════════════════════════

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "service": "tex-renderer",
        "version": "1.0.0",
        "engine": "xelatex",
        "usage": "POST .tex content to /render",
    })


@app.route("/health", methods=["GET"])
def health():
    # 快速检查 xelatex 是否可用
    try:
        subprocess.run(
            ["xelatex", "--version"],
            capture_output=True,
            timeout=5,
            check=True,
        )
        return jsonify({"status": "ok", "xelatex": "available"})
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 503


@app.route("/render", methods=["POST"])
def render():
    # ── 读取 body ──
    tex_content = request.get_data(as_text=True)
    if not tex_content or not tex_content.strip():
        return jsonify({"error": "empty body"}), 400
    if len(tex_content) > MAX_TEX_SIZE:
        return jsonify({"error": f"file too large, max {MAX_TEX_SIZE // 1024 // 1024}MB"}), 413

    log.info(f"Render request: {len(tex_content)} bytes")

    # ── 创建临时工作目录 ──
    tmpdir = Path(tempfile.mkdtemp(prefix="tex_"))

    try:
        # 写入 .tex 文件
        tex_path = tmpdir / "document.tex"
        tex_path.write_text(tex_content, encoding="utf-8")

        # 复制字体到工作目录（模板用 Path=./ 查找）
        for font_file in FONTS_DIR.iterdir():
            if font_file.is_file():
                shutil.copy2(font_file, tmpdir / font_file.name)

        # 编译
        pdf_path, error = compile_twice(tex_path, tmpdir)
        if pdf_path is None:
            log.error(f"Compile failed: {error[:500]}")
            return jsonify({"error": error}), 422

        log.info(f"PDF generated: {pdf_path.stat().st_size} bytes")
        return send_file(
            str(pdf_path),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=tex_path.with_suffix(".pdf").name,
        )

    except subprocess.TimeoutExpired:
        log.error("Compile timeout")
        return jsonify({"error": f"compilation timed out after {COMPILE_TIMEOUT}s"}), 504

    except Exception as e:
        log.exception("Unexpected error")
        return jsonify({"error": str(e)}), 500

    finally:
        # 清理临时目录
        shutil.rmtree(tmpdir, ignore_errors=True)


# ═══════════════════════════════════════════════════════════════
# 启动
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    log.info(f"Starting tex-renderer on port {FC_PORT}")
    app.run(host="0.0.0.0", port=FC_PORT)
