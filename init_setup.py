"""
init_setup.py — Complete System & Database Initializer called by setup.bat.
Handles database verification, cloudflared.exe download, and member seeding.
"""
import os
import sys
import socket
import subprocess
import urllib.request

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CLOUDFLARED_BIN = os.path.join(ROOT_DIR, 'cloudflared.exe')
CLOUDFLARED_DOWNLOAD_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"


def ensure_mysql():
    """Ensure MySQL is reachable on port 3306 or 3307 or start it via XAMPP."""
    for port in (3306, 3307):
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=1):
                return True
        except (OSError, ConnectionRefusedError):
            pass

    xampp_mysql = r"C:\xampp\mysql\bin\mysqld.exe"
    xampp_ini = r"C:\xampp\mysql\bin\my.ini"
    if os.path.exists(xampp_mysql):
        print("[*] Starting local XAMPP MySQL daemon...", flush=True)
        try:
            subprocess.Popen([xampp_mysql, f"--defaults-file={xampp_ini}", "--standalone"],
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            import time
            time.sleep(3)
        except Exception:
            pass
    return True


def ensure_cloudflared():
    """Checks and downloads valid cloudflared.exe binary (>25MB)."""
    valid = os.path.exists(CLOUDFLARED_BIN) and os.path.getsize(CLOUDFLARED_BIN) > 25_000_000
    if valid:
        print("[OK] Cloudflare tunnel binary (cloudflared.exe) is ready.", flush=True)
        return True

    if os.path.exists(CLOUDFLARED_BIN):
        try:
            os.remove(CLOUDFLARED_BIN)
        except Exception:
            pass

    print("[*] Downloading cloudflared.exe (~55MB) for Live HTTPS Quick Tunnel...", flush=True)
    tmp_path = CLOUDFLARED_BIN + ".tmp"
    try:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        req = urllib.request.Request(
            CLOUDFLARED_DOWNLOAD_URL,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_path, 'wb') as f:
            total = int(resp.headers.get('content-length', 0))
            done = 0
            block_size = 1024 * 1024
            while True:
                buf = resp.read(block_size)
                if not buf:
                    break
                f.write(buf)
                done += len(buf)
                if total > 0:
                    pct = int(done / total * 100)
                    print(f"\r    Progress: {done // (1024*1024)}MB / {total // (1024*1024)}MB ({pct}%)", end="", flush=True)
            print("", flush=True)

        if os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 25_000_000:
            if os.path.exists(CLOUDFLARED_BIN):
                os.remove(CLOUDFLARED_BIN)
            os.rename(tmp_path, CLOUDFLARED_BIN)
            print("[OK] cloudflared.exe downloaded and verified!", flush=True)
            return True
        else:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            print("[NOTICE] Cloudflared download incomplete; will auto-download on first live run.", flush=True)
            return False
    except Exception as e:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        print(f"[NOTICE] Could not download cloudflared.exe right now ({e}). It will auto-download on first live run.", flush=True)
        return False


def main():
    print("-" * 65, flush=True)
    print("  INITIALIZING SYSTEM COMPONENTS", flush=True)
    print("-" * 65, flush=True)

    # 1. Start MySQL if needed
    ensure_mysql()

    # 2. Check / download cloudflared.exe
    ensure_cloudflared()

    # 3. Run setup_database.py
    print("\n[*] Initializing MySQL schema & ML Churn Prediction model...", flush=True)
    res = subprocess.run([sys.executable, os.path.join(ROOT_DIR, 'setup_database.py')])
    if res.returncode != 0:
        print("[ERROR] Database initialization failed. Please ensure XAMPP MySQL is running.", flush=True)
        sys.exit(1)

    # 4. Run seed_members.py
    print("\n[*] Seeding 30 demo athletes with realistic attendance & risk records...", flush=True)
    try:
        subprocess.run([sys.executable, os.path.join(ROOT_DIR, 'seed_members.py')])
    except Exception as e:
        print(f"[NOTICE] Member seeding notice: {e}", flush=True)

    print("\n[OK] System initialization complete!", flush=True)


if __name__ == '__main__':
    main()
