```
██████╗  ██████╗  ███╗   ██╗ ███████╗
██╔══██╗ ██╔══██╗ ████╗  ██║ ██╔════╝
██║  ██║ ██║  ██║ ██╔██╗ ██║ ███████╗
██║  ██║ ██║  ██║ ██║╚██╗██║ ╚════██║
██████╔╝ ██████╔╝ ██║ ╚████║ ███████║
╚═════╝  ╚═════╝  ╚═╝  ╚═══╝ ╚══════╝
No-IP + OpenDNS DDNS updater for Windows
```

![Python](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python) ![Platform](https://img.shields.io/badge/platform-windows-0078d4?logo=windows) ![License](https://img.shields.io/badge/license-MIT-green) ![Build](https://img.shields.io/badge/build-passing-brightgreen)

---

## What It Is

A lightweight Python script that monitors your public IP and pushes updates to both **No-IP** and **OpenDNS** whenever it changes. Runs as a Windows Scheduled Task (every 5 minutes) or as a standalone loop. No cloud dependencies — just Python, two HTTP calls, and a `.env` file.

---

## Features

| Feature | Detail |
|---|---|
| Dual-service updates | No-IP and OpenDNS updated in one run |
| IP-change detection | Caches last known IP; skips update if unchanged |
| Fallback IP lookup | Tries `ipify` → `icanhazip` → `amazonaws` in order |
| DynDNS response parsing | Handles `good`, `nochg`, `nohost`, `badauth`, `abuse`, `911` |
| Partial-failure handling | Does not cache IP if either service fails — retries both next run |
| Two run modes | `--once` for Task Scheduler; loop mode for direct execution |
| Structured logging | Writes to `ddns_updater.log` and stdout simultaneously |

---

## Getting Started

**1. Clone or download the repo**

```
git clone https://github.com/AutonomousQ/ddns_updater.git
cd ddns_updater
```

**2. Install dependencies**

```
pip install -r requirements.txt
```

**3. Create a `.env` file** in the same folder as `ddns_updater.py`:

```
# No-IP credentials
DDNS_KEY=your_noip_ddns_key
DDNS_PASSWORD=your_noip_password
HOSTNAME=yourhostname.ddns.net

# OpenDNS credentials
DNS_USR=your_opendns_email
DNS_PWD=your_opendns_password
DNS_LABEL=your_opendns_network_label
```

> No-IP: generate a DDNS Key under **My Account → Settings → DDNS Key**. Do not use your login password directly.

**4. Register the scheduled task (run once as Administrator)**

```
setup_task.bat
```

This creates a Windows Scheduled Task named `NoIP-DDNS-Updater` that runs every 5 minutes under the SYSTEM account.

---

## Usage

| Command | Behavior |
|---|---|
| `python ddns_updater.py` | Runs the continuous loop (5-minute interval) |
| `python ddns_updater.py --once` | Checks once and exits — used by Task Scheduler |
| `ddns_updater.cmd` | Convenience wrapper to launch the loop directly |

**Log output example:**

```
2026-04-12 08:00:01  INFO      DDNS updater started. No-IP: host.ddns.net  OpenDNS: MyNetwork  Interval: 300s
2026-04-12 08:00:01  INFO      IP unchanged (203.0.113.42). No update needed.
2026-04-12 08:05:01  INFO      IP changed: 203.0.113.42 -> 198.51.100.7. Sending updates...
2026-04-12 08:05:02  INFO      No-IP response: good 198.51.100.7
2026-04-12 08:05:02  INFO      No-IP update successful. host.ddns.net -> 198.51.100.7
2026-04-12 08:05:02  INFO      OpenDNS response: good 198.51.100.7
2026-04-12 08:05:02  INFO      OpenDNS update successful. MyNetwork -> 198.51.100.7
```

---

## Architecture

```
ddns_updater.py
├── get_public_ip()        — queries 3 IP services with fallback
├── load_last_ip()         — reads last_ip.txt
├── save_last_ip()         — writes last_ip.txt (only on full success)
├── update_noip()          — DynDNS HTTP GET to dynupdate.no-ip.com
├── update_opendns()       — DynDNS HTTP GET to updates.opendns.com
├── _parse_dyndns_response() — shared response parser for both services
├── run_once()             — one check-and-update cycle
└── run_loop()             — wraps run_once() in a 5-minute sleep loop
```

Credentials are read exclusively from `.env` at startup via `python-dotenv`. The file is never read again at runtime.

---

## Notes

- `.env` is not committed to this repo. Keep it out of version control.
- `last_ip.txt` persists across reboots. Delete it to force an immediate update on next run.
- No-IP requires a specific `User-Agent` header — generic agents are rejected. This script sends `NoIP-DDNS-Updater/1.0 python-requests`.
- If only one service fails, the IP is **not** cached so both services are retried on the next run.
- The 5-minute interval is hardcoded in `ddns_updater.py` (`CHECK_INTERVAL = 300`). Adjust as needed, but stay within your DDNS provider's rate limits.

---

## License / Author

MIT License — free to use and modify.

Built by **Tommy Ho (AutonomousQ)**

---

## Support

If you find this useful, consider buying me a coffee!

[![Donate via PayPal](https://img.shields.io/badge/Donate-PayPal-blue?logo=paypal)](https://paypal.me/tommykho)
