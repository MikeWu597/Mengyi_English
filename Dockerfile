FROM python:3.11-slim-bookworm

LABEL description="xelatex renderer for Alibaba Cloud FC Custom Container"

# ── TeX Live（只装必需的子包，不用 full ──）
RUN apt-get update && apt-get install -y --no-install-recommends \
    # xelatex 引擎 + fontspec
    texlive-xetex \
    # 中文支持：ctex, xeCJK, zhmetrics
    texlive-lang-chinese \
    # 常用 LaTeX 宏包：geometry, fancyhdr, xcolor, array, amssymb, amsmath
    texlive-latex-recommended \
    # 额外宏包：multicol, tabularx, …
    texlive-latex-extra \
    # 字体配置工具
    fontconfig \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ── Python 依赖 ──
RUN pip install --no-cache-dir flask

# ── 字体（编译时按 Path=./ 查找）──
COPY fonts/ /app/fonts/

# ── 应用代码 ──
COPY app.py /app/

WORKDIR /app
EXPOSE 9000

# 阿里云 FC 健康检查
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:9000/health')"

CMD ["python", "app.py"]
