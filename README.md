# sshwatch-pi

A small Python script that watches the systemd journal for failed SSH password logins and sends an alert to a webhook (Discord-compatible) when there are too many.

## How it works

The script follows `journalctl` for the `ssh` / `sshd` units and counts `Failed password` messages per IP address within a sliding time window.

```mermaid
flowchart TD
    A[journalctl follows ssh / sshd] --> B{Line starts with<br/>'Failed password'?}
    B -- No --> A
    B -- Yes --> C[Drop attempts older than 10 minutes<br/>and record this one]
    C --> D{More than 3 from this IP?}
    D -- Yes --> E{IP alert in cooldown?}
    E -- No --> F[Send webhook alert]
    C --> G{20 or more in total?}
    G -- Yes --> H{Total alert in cooldown?}
    H -- No --> F
```

The per-IP and total checks are independent, so one attempt can trigger both alerts.

### Settings

The settings are constants at the top of `sshwatch-pi.py`:

| Constant | Default | Meaning |
|---|---|---|
| `WINDOW` | `600` | Time window in seconds in which attempts are counted |
| `MAX_PER_IP` | `3` | An alert is sent when one IP has **more than** this many attempts |
| `MAX_TOTAL` | `20` | An alert is sent when all IPs together reach this many attempts |
| `COOLDOWN` | `600` | Minimum seconds between two alerts of the same kind (per IP, or total) |

## Requirements

- Linux with systemd (for example Raspberry Pi OS)
- Python 3 and the `requests` library
- A webhook URL, for example a Discord channel webhook
- SSH password authentication enabled (key-only setups do not log `Failed password`)

## Installation

1. Copy the project to your Pi and change into its folder:

   ```bash
   cd sshwatch-pi
   ```

2. Install the dependency:

   ```bash
   sudo apt install python3-requests
   ```

3. Create a file named `.env` that contains **only** the webhook URL (no `URL=` prefix):

   ```
   https://discord.com/api/webhooks/<id>/<token>
   ```

   The URL is a secret. Restrict access to the file and never commit it:

   ```bash
   chmod 600 .env
   ```

   ```bash
   echo ".env" >> .gitignore
   ```

4. Allow your user to read the journal, then log out and back in:

   ```bash
   sudo usermod -aG systemd-journal $USER
   ```

## Usage

Run the script from the project folder (`.env` is read from the current directory):

```bash
python3 sshwatch-pi.py
```

Stop it with `Ctrl+C`. Example output:

```
sshwatch is running, press Ctrl+C to stop
Failed attempt from 192.0.2.10 (1x, total 1)
Failed attempt from 192.0.2.10 (2x, total 2)
Failed attempt from 192.0.2.10 (3x, total 3)
Failed attempt from 192.0.2.10 (4x, total 4)
14:03:12 ALERT: 4 failed attempts from 192.0.2.10
```

### Run as a service

Create `/etc/systemd/system/sshwatch.service` and replace `YOUR_USER` and the paths:

```ini
[Unit]
Description=sshwatch - alerts on failed SSH logins
After=network-online.target
Wants=network-online.target

[Service]
User=YOUR_USER
WorkingDirectory=/home/YOUR_USER/sshwatch-pi
ExecStart=/usr/bin/python3 sshwatch-pi.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start it:

```bash
sudo systemctl daemon-reload
```

```bash
sudo systemctl enable --now sshwatch
```

Follow the log:

```bash
journalctl -u sshwatch -f
```

## Limitations

- A network error while sending an alert stops the script (the service above restarts it).
- HTTP errors returned by the webhook are not checked, so `ALERT:` in the log does not guarantee delivery.
- Attempt counts and cooldowns are kept in memory and reset on restart.
- The script only reports; it does not block IP addresses.
