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


def is_valid_cloudflared(filepath):
    """Verifies that cloudflared binary exists and is a valid executable size (>25MB)."""
    try:
        return os.path.exists(filepath) and os.path.getsize(filepath) > 25_000_000
    except Exception:
        return False


def ensure_cloudflared_installed():
    """Checks if cloudflared.exe exists and is valid; if corrupted or missing, re-downloads."""
    if is_valid_cloudflared(CLOUDFLARED_BIN):
        print(f"[OK] Cloudflare binary ready ({os.path.getsize(CLOUDFLARED_BIN) // (1024*1024)}MB cached, no download needed).", flush=True)
        return True

    # If file exists but is corrupted/truncated (<25MB), remove it
    if os.path.exists(CLOUDFLARED_BIN):
        try:
            sz = os.path.getsize(CLOUDFLARED_BIN)
            print(f"[!] Found invalid or incomplete cloudflared.exe ({sz} bytes). Removing corrupted file...", flush=True)
            os.remove(CLOUDFLARED_BIN)
        except Exception:
            pass

    # Check if cloudflared is installed in system PATH
    try:
        res = subprocess.run(['where', 'cloudflared'], capture_output=True, text=True)
        if res.returncode == 0:
            return True
    except Exception:
        pass

    # Download with progress
    print("\n[*] Downloading Cloudflare Tunnel binary (~55MB) for secure HTTPS...", flush=True)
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
                    mb_done = done // (1024 * 1024)
                    mb_tot = total // (1024 * 1024)
                    print(f"\r    Downloading: {mb_done}MB / {mb_tot}MB ({pct}%)", end="", flush=True)
            print("", flush=True)

        if os.path.exists(tmp_path) and os.path.getsize(tmp_path) > 25_000_000:
            if os.path.exists(CLOUDFLARED_BIN):
                os.remove(CLOUDFLARED_BIN)
            os.rename(tmp_path, CLOUDFLARED_BIN)
            print("[OK] cloudflared.exe verified and ready!\n", flush=True)
            return True
        else:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            print("[!] Downloaded file was incomplete. Will run in local-only mode.", flush=True)
            return False
    except Exception as e:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        print(f"[!] Cloudflare download error: {e}", flush=True)
        print("    Will continue in local-only mode.", flush=True)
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


def launch_cloudflared_tunnel(bin_to_use, port):
    """Launches Cloudflare tunnel process with robust HTTP/2 protocol over TCP 443."""
    if os.path.exists(CLOUDFLARED_LOG):
        try:
            os.remove(CLOUDFLARED_LOG)
        except Exception:
            pass

    cmd = [
        bin_to_use,
        'tunnel',
        '--url', f'http://127.0.0.1:{port}',
        '--logfile', CLOUDFLARED_LOG,
        '--no-autoupdate',
        '--protocol', 'http2',
        '--http-host-header', f'localhost:{port}'
    ]
    return subprocess.Popen(cmd, cwd=BASE_DIR)


def print_terminal_qr(url):
    """Prints a clear ASCII QR code in the terminal for fast mobile scanning."""
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        print("\n  📲 SCAN WITH MOBILE CAMERA TO OPEN LIVE APP DIRECTLY:\n", flush=True)
        qr.print_ascii(invert=True)
    except Exception:
        pass


def main():
    print("=" * 76, flush=True)
    print("      MUSCLEVAULT FITNESS -- GYMRETAIN AI (LIVE CLOUDFLARE RUNNER)", flush=True)
    print("=" * 76, flush=True)

    # 1. Ensure MySQL is running
    ensure_mysql_running()

    # 2. Ensure Cloudflared is available
    cloudflared_ready = ensure_cloudflared_installed()

    # 3. Start Flask server as a background subprocess with FLASK_DEBUG=0
    # FLASK_DEBUG=0 prevents Werkzeug reloader process exits that terminate the tunnel!
    print(f"[*] Starting local application server on port {PORT}...", flush=True)
    python_exe = sys.executable
    flask_env = os.environ.copy()
    flask_env['FLASK_DEBUG'] = '0'

    flask_proc = subprocess.Popen(
        [python_exe, 'run.py'],
        cwd=BASE_DIR,
        env=flask_env
    )

    if not wait_for_server(PORT, timeout=15):
        print(f"[!] Server warming up on port {PORT}...", flush=True)
    else:
        print(f"[OK] Local server is online at http://127.0.0.1:{PORT}", flush=True)

    # 4. Start Cloudflare Tunnel if binary is available
    tunnel_proc = None
    tunnel_url = None
    bin_to_use = CLOUDFLARED_BIN if is_valid_cloudflared(CLOUDFLARED_BIN) else 'cloudflared'

    if cloudflared_ready:
        print("[*] Establishing Cloudflare Secure HTTPS Quick Tunnel (HTTP/2)...", end="", flush=True)
        try:
            tunnel_proc = launch_cloudflared_tunnel(bin_to_use, PORT)
            url_pattern = re.compile(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com')

            # Monitor cloudflared.log to capture the generated HTTPS URL (wait up to 45s)
            start_time = time.time()
            while time.time() - start_time < 45:
                time.sleep(1)
                print(".", end="", flush=True)
                if os.path.exists(CLOUDFLARED_LOG):
                    try:
                        with open(CLOUDFLARED_LOG, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            match = url_pattern.search(content)
                            if match:
                                tunnel_url = match.group(0)
                                print(" [CONNECTED!]", flush=True)
                                break
                    except Exception:
                        pass
            if not tunnel_url:
                print(" [TIMEOUT]", flush=True)
        except Exception as e:
            print(f"\n[!] Could not start Cloudflare tunnel: {e}", flush=True)
            print("    Local server is running normally.", flush=True)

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
    print("  🚀 MUSCLEVAULT GYMRETAIN AI IS READY!", flush=True)
    print("=" * 76, flush=True)
    print(f"  [1] LOCAL ACCESS (This PC) : http://localhost:{PORT}", flush=True)
    print(f"  [2] LOCAL NETWORK (Wi-Fi)  : http://{local_ip}:{PORT}", flush=True)
    if tunnel_url:
        print(f"  [3] PUBLIC SECURE HTTPS   : {tunnel_url}", flush=True)
        print("-" * 76, flush=True)
        print("  📱 ACCESS FROM ANY DEVICE (MOBILE / OTHER LAPTOP / TABLET):", flush=True)
        print(f"     Open your phone browser and go to:  {tunnel_url}", flush=True)
        print("     * Full SSL/HTTPS active: Mobile camera QR scanning works seamlessly!", flush=True)
        print(f"     * URL also saved to: {LIVE_URL_FILE}", flush=True)

        # Print terminal QR code for fast mobile scanning
        print_terminal_qr(tunnel_url)
    else:
        print("  [!] Running in local-only mode.", flush=True)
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
            time.sleep(2)
            # If Flask stops, exit
            if flask_proc.poll() is not None:
                print("\n[!] Local Flask server stopped.", flush=True)
                break

            # If Cloudflare tunnel drops unexpectedly, auto-restart it
            if tunnel_proc and tunnel_proc.poll() is not None and cloudflared_ready:
                print("\n[*] Cloudflare connection refreshed. Reconnecting tunnel...", flush=True)
                try:
                    tunnel_proc = launch_cloudflared_tunnel(bin_to_use, PORT)
                except Exception:
                    pass
    except KeyboardInterrupt:
        print("\n[*] Gracefully stopping live server and Cloudflare tunnel...", flush=True)
    finally:
        if tunnel_proc:
            try:
                tunnel_proc.terminate()
            except Exception:
                pass
        if flask_proc:
            try:
                flask_proc.terminate()
            except Exception:
                pass
        print("[OK] Stopped successfully.", flush=True)


if __name__ == '__main__':
    main()
