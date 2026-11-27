"""
run_live.py — 1-Click Dual Local & Cloudflare Public HTTPS Runner for GymRetain AI.
Runs the Flask application locally on port 5000 and automatically creates a secure
Cloudflare HTTPS Quick Tunnel (https://xxxx.trycloudflare.com) for remote access
on mobile devices, other laptops, and tablets anywhere on the internet.
"""
import os
import sys
import time
from datetime import datetime
import re
import socket
import urllib.request
import subprocess
from dotenv import load_dotenv

load_dotenv()

PORT = int(os.environ.get('PORT', 5000))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLOUDFLARED_BIN = os.path.join(BASE_DIR, 'cloudflared.exe')
CLOUDFLARED_LOG = os.path.join(BASE_DIR, 'cloudflared.log')
LIVE_URL_FILE = os.path.join(BASE_DIR, 'live_url.txt')
CLOUDFLARED_DOWNLOAD_URL = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"


def get_local_ip():
    """Returns local network IPv4 address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'


def ensure_mysql_running():
    """Checks if MySQL port 3306 is open; if not, attempts to start via XAMPP."""
    try:
        with socket.create_connection(('127.0.0.1', 3306), timeout=1):
            return True
    except (OSError, ConnectionRefusedError):
        pass

    # Try starting XAMPP MySQL
    xampp_mysql = r"C:\xampp\mysql\bin\mysqld.exe"
    xampp_ini = r"C:\xampp\mysql\bin\my.ini"
    if os.path.exists(xampp_mysql):
        print("[*] Starting local XAMPP MySQL daemon...", flush=True)
        try:
            subprocess.Popen([xampp_mysql, f"--defaults-file={xampp_ini}", "--standalone"],
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            time.sleep(2)
        except Exception:
            pass

    return True


def ensure_cloudflared_installed():
    """Checks if cloudflared.exe exists; if not, downloads it directly."""
    if os.path.exists(CLOUDFLARED_BIN):
        return True

    try:
        res = subprocess.run(['where', 'cloudflared'], capture_output=True, text=True)
        if res.returncode == 0:
            return True
    except Exception:
        pass

    print("\n[!] Cloudflare Tunnel binary not found. Downloading cloudflared.exe (one-time setup)...", flush=True)
    try:
        urllib.request.urlretrieve(CLOUDFLARED_DOWNLOAD_URL, CLOUDFLARED_BIN)
        print("[OK] cloudflared.exe successfully downloaded!\n", flush=True)
        return True
    except Exception as e:
        print(f"[ERROR] Failed to auto-download cloudflared.exe: {e}", flush=True)
        print(f"Please manually download from: {CLOUDFLARED_DOWNLOAD_URL}", flush=True)
        return False


def wait_for_server(port, timeout=15):
    """Waits until local server responds on port."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=1):
                return True
        except (OSError, ConnectionRefusedError):
            time.sleep(0.5)
    return False


def main():
    print("=" * 76, flush=True)
    print("      MUSCLEVAULT FITNESS -- GYMRETAIN AI (LIVE CLOUDFLARE RUNNER)", flush=True)
    print("=" * 76, flush=True)

    # 1. Ensure MySQL is running
    ensure_mysql_running()

    # 2. Ensure Cloudflared is available
    if not ensure_cloudflared_installed():
        print("[!] Proceeding in local-only mode.", flush=True)

    # 3. Clean previous log file
    if os.path.exists(CLOUDFLARED_LOG):
        try:
            os.remove(CLOUDFLARED_LOG)
        except Exception:
            pass

    # 4. Start Flask server as a background subprocess
    print(f"[*] Starting local application server on port {PORT}...", flush=True)
    python_exe = sys.executable
    flask_proc = subprocess.Popen(
        [python_exe, 'run.py'],
        cwd=BASE_DIR
    )

    if not wait_for_server(PORT, timeout=12):
        print(f"[!] Server warming up on port {PORT}...", flush=True)
    else:
        print(f"[OK] Local server is online at http://127.0.0.1:{PORT}", flush=True)

    # 5. Start Cloudflare Tunnel with logfile
    print("[*] Establishing Cloudflare Secure HTTPS Quick Tunnel...", flush=True)
    cmd = [
        CLOUDFLARED_BIN if os.path.exists(CLOUDFLARED_BIN) else 'cloudflared',
        'tunnel',
        '--url', f'http://127.0.0.1:{PORT}',
        '--logfile', CLOUDFLARED_LOG,
        '--no-autoupdate'
    ]

    tunnel_proc = subprocess.Popen(
        cmd,
        cwd=BASE_DIR
    )

    tunnel_url = None
    url_pattern = re.compile(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com')

    # Monitor cloudflared.log to capture the generated HTTPS URL
    start_time = time.time()
    while time.time() - start_time < 30:
        time.sleep(1)
        if os.path.exists(CLOUDFLARED_LOG):
            try:
                with open(CLOUDFLARED_LOG, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    match = url_pattern.search(content)
                    if match:
                        tunnel_url = match.group(0)
                        break
            except Exception:
                pass

    local_ip = get_local_ip()

    # Save live URLs to file for quick reference
    try:
        with open(LIVE_URL_FILE, 'w', encoding='utf-8') as f:
            f.write(f"PUBLIC_HTTPS_URL={tunnel_url or 'Pending'}\n")
            f.write(f"LOCAL_URL=http://localhost:{PORT}\n")
            f.write(f"NETWORK_URL=http://{local_ip}:{PORT}\n")
            f.write(f"UPDATED_AT={datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    except Exception:
        pass

    # Print Executive Live Connection Banner
    print("\n" + "=" * 76, flush=True)
    print("  🚀 MUSCLEVAULT GYMRETAIN AI IS NOW LIVE WORLDWIDE!", flush=True)
    print("=" * 76, flush=True)
    print(f"  [1] LOCAL ACCESS (This PC) : http://localhost:{PORT}", flush=True)
    print(f"  [2] LOCAL NETWORK (Wi-Fi)  : http://{local_ip}:{PORT}", flush=True)
    if tunnel_url:
        print(f"  [3] PUBLIC SECURE HTTPS   : {tunnel_url}", flush=True)
        print("-" * 76, flush=True)
        print("  📱 ACCESS FROM ANY DEVICE (MOBILE / OTHER LAPTOP / TABLET):", flush=True)
        print(f"     Open any device browser and visit:  {tunnel_url}", flush=True)
        print("     * Full SSL/HTTPS active: Mobile camera QR scanning works seamlessly!", flush=True)
        print(f"     * URL also saved to: {LIVE_URL_FILE}", flush=True)
    else:
        print("  [!] Tunnel URL taking longer to establish. Check cloudflared.log for progress.", flush=True)
    print("-" * 76, flush=True)
    print("  Default Login Credentials:", flush=True)
    print("    * Admin  : admin@gymretain.ai  /  admin123", flush=True)
    print("    * Member : alex.j@email.com   /  member123", flush=True)
    print("=" * 76, flush=True)
    print("  (Server running in background. Press Ctrl + C anytime to stop)\n", flush=True)

    # Automatically open local browser
    try:
        import webbrowser
        webbrowser.open(f"http://localhost:{PORT}")
    except Exception:
        pass

    try:
        # Keep main thread alive and monitor child processes
        while True:
            time.sleep(1)
            if flask_proc.poll() is not None:
                print("\n[!] Local Flask server stopped.", flush=True)
                break
            if tunnel_proc.poll() is not None:
                print("\n[!] Cloudflare tunnel stopped.", flush=True)
                break
    except KeyboardInterrupt:
        print("\n[*] Gracefully stopping live server and Cloudflare tunnel...", flush=True)
    finally:
        try:
            tunnel_proc.terminate()
        except Exception:
            pass
        try:
            flask_proc.terminate()
        except Exception:
            pass
        print("[OK] Stopped successfully.", flush=True)


if __name__ == '__main__':
    main()
