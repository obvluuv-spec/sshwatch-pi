import re
import subprocess
import time
import requests
import sys

WINDOW = 600
MAX_PER_IP = 3
MAX_TOTAL = 20
COOLDOWN = 600

BANNER = r"""
 ____ ____  _   ___        ___  _____ ____ _   _
/ ___/ ___|| | | \ \      / / \|_   _/ ___| | | |
\___ \___ \| |_| |\ \ /\ / / _ \ | || |   | |_| |
 ___) |__) |  _  | \ V  V / ___ \| || |___|  _  |
|____/____/|_| |_|  \_/\_/_/   \_\_| \____|_| |_|
"""

CYAN, GRAY, RESET = "\033[36m", "\033[90m", "\033[0m"


def banner():
    print(f"{CYAN}{BANNER}{RESET}", end="")
    print(f"{GRAY}{'by obvLuuv'.rjust(49)}{RESET}\n")


if sys.stdout.isatty():
    banner()

with open(".env") as file:
    URL = file.read().strip()

PATTERN = re.compile(r"Failed password for .* from (\S+) port \d+")

attempts = {}
last_alert = {}


def send_alert(text):
    data = {
        "content": f"{text}"
    }

    result = requests.post(URL, json=data)

    print(time.strftime("%H:%M:%S"), "ALERT:", text, flush=True)


def alert_once(key, text, now):
    last = last_alert.get(key)
    if last is None or now - last >= COOLDOWN:
        last_alert[key] = now
        send_alert(text)


def remove_old(now):
    for ip in list(attempts):
        attempts[ip] = [t for t in attempts[ip] if now - t < WINDOW]
        if not attempts[ip]:
            del attempts[ip]


def process_line(line):
    match = PATTERN.match(line)
    if not match:
        return

    ip = match.group(1)
    now = time.time()

    remove_old(now)
    attempts.setdefault(ip, []).append(now)

    count = len(attempts[ip])
    total = sum(len(times) for times in attempts.values())
    print(f"Failed attempt from {ip} ({count}x, total {total})", flush=True)

    if count > MAX_PER_IP:
        alert_once(ip, f"{count} failed attempts from {ip}", now)
    if total >= MAX_TOTAL:
        alert_once("total", f"{total} failed attempts in total", now)




def main():
    command = ["journalctl", "-u", "ssh", "-u", "sshd",
               "-f", "-n", "0", "-o", "cat"]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    print("sshwatch is running, press Ctrl+C to stop", flush=True)
    try:
        for line in process.stdout:
            process_line(line)
        print("journalctl exited, sshwatch is stopping.")
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        process.terminate()


if __name__ == "__main__":
    main()
