"""
本地测试脚本 —— 在 docker run 之后运行此脚本验证服务是否正常
"""
import sys
import urllib.request
import json
from pathlib import Path

SERVICE_URL = "http://localhost:9000"
TEST_TEX_FILES = [
    Path(__file__).parent.parent / "yt_both.tex",
    Path(__file__).parent.parent / "yt_checklist.tex",
    Path(__file__).parent.parent / "yt_recitation.tex",
]


def check_health():
    """GET /health"""
    print("─" * 40)
    print("1. Health check ...")
    resp = urllib.request.urlopen(f"{SERVICE_URL}/health")
    data = json.loads(resp.read())
    assert data["status"] == "ok", f"Health failed: {data}"
    print(f"   ✅ {data}")


def render_tex(tex_path: Path):
    """POST /render"""
    print("─" * 40)
    print(f"2. Render {tex_path.name} ...")
    tex_content = tex_path.read_text(encoding="utf-8")

    req = urllib.request.Request(
        f"{SERVICE_URL}/render",
        data=tex_content.encode("utf-8"),
        method="POST",
        headers={"Content-Type": "text/plain; charset=utf-8"},
    )
    try:
        resp = urllib.request.urlopen(req, timeout=60)
        pdf_bytes = resp.read()
        out_path = Path("test_output") / tex_path.with_suffix(".pdf").name
        out_path.parent.mkdir(exist_ok=True)
        out_path.write_bytes(pdf_bytes)
        print(f"   ✅ {len(pdf_bytes)} bytes → {out_path}")
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        print(f"   ❌ HTTP {e.code}: {error_body}")
        return False
    return True


if __name__ == "__main__":
    args = sys.argv[1:]
    check_health()

    if args:
        test_files = [Path(a) for a in args]
    else:
        test_files = [p for p in TEST_TEX_FILES if p.exists()]

    for tex_file in test_files:
        if tex_file.exists():
            render_tex(tex_file)
        else:
            print(f"   ⚠️  File not found: {tex_file}")

    print("─" * 40)
    print("Done. Check Docker/test_output/ for PDFs.")
