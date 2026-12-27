"""Start the local blog, with no external package installation for the offline ZIP."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import threading
import time
import webbrowser
import zipfile

ROOT = Path(__file__).resolve().parent


def load_packages():
    """The offline release contains only pure Python wheels."""
    source = ROOT / "offline"
    if not source.exists():
        return
    manifest = (source / "SHA256SUMS").read_text(encoding="utf-8")
    target = ROOT / ".local" / ("packages-" + hashlib.sha256(manifest.encode()).hexdigest()[:12])
    if not target.is_dir():
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        print("正在解压本地依赖，首次运行需要几秒钟……", flush=True)
        tmp = Path(tempfile.mkdtemp(dir=target.parent))
        try:
            for line in manifest.splitlines():
                signature, filename = line.split()
                wheel = source / filename
                if hashlib.sha256(wheel.read_bytes()).hexdigest() != signature:
                    raise SystemExit("依赖文件不完整，请重新解压 " + filename)
                with zipfile.ZipFile(wheel) as package:
                    package.extractall(tmp)
            tmp.rename(target)
        finally:
            if tmp.exists():
                shutil.rmtree(tmp)
    sys.path.insert(0, str(target))


def open_when_ready(port):
    for _ in range(100):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                webbrowser.open(f"http://127.0.0.1:{port}/")
                return
        except OSError:
            time.sleep(0.15)


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("请使用 Python 3.11 或更高版本，推荐 3.12。")
    parser = argparse.ArgumentParser(description="启动浮光手记演示版")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--accounts-only", action="store_true", help="首次启动只建账号，保留空博客")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("端口需在 1 到 65535 之间")
    os.chdir(ROOT)
    os.environ["FLOW_DEMO"] = "1"
    (ROOT / ".local").mkdir(mode=0o700, exist_ok=True)
    load_packages()
    try:
        import django
    except ImportError:
        raise SystemExit("请按 README 安装 requirements.txt，或使用带 offline 目录的完整压缩包。")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Blog.settings")
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    with socket.socket() as check:
        check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            check.bind(("127.0.0.1", args.port))
        except OSError:
            raise SystemExit("端口不可用，可添加 --port 8100 重试。")
    call_command("migrate", interactive=False, verbosity=0)
    call_command("setup_demo", accounts_only=args.accounts_only)
    credentials = settings.BASE_DIR / ".local" / "accounts.txt"
    if credentials.exists():
        print("\n本地初始账号与密码（改密后以新密码为准）")
        print(credentials.read_text(encoding="utf-8"))
    print(f"主页 http://127.0.0.1:{args.port}/    按 Ctrl+C 停止服务。", flush=True)
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(args.port,), daemon=True).start()
    call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False)


if __name__ == "__main__":
    main()
