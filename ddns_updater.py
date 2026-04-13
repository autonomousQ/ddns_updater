"""
DDNS Updater — No-IP + OpenDNS
Reads all credentials from .env and keeps both services in sync.
"""

import logging
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# --- Load .env ---
SCRIPT_DIR = Path(__file__).parent
load_dotenv(SCRIPT_DIR / ".env")

# No-IP credentials
NOIP_KEY      = os.environ["DDNS_KEY"].strip()
NOIP_PASSWORD = os.environ["DDNS_PASSWORD"].strip()
NOIP_HOSTNAME = os.environ["HOSTNAME"].strip()

# OpenDNS credentials
OPENDNS_USER  = os.environ["DNS_USR"].strip()
OPENDNS_PASS  = os.environ["DNS_PWD"].strip()
OPENDNS_LABEL = os.environ["DNS_LABEL"].strip()

CHECK_INTERVAL = 300  # seconds between checks (5 minutes)

NOIP_UPDATE_URL    = "https://dynupdate.no-ip.com/nic/update"
OPENDNS_UPDATE_URL = "https://updates.opendns.com/nic/update"

IP_SERVICES = [
    "https://api.ipify.org",
    "https://icanhazip.com",
    "https://checkip.amazonaws.com",
]

LAST_IP_FILE = SCRIPT_DIR / "last_ip.txt"
LOG_FILE     = SCRIPT_DIR / "ddns_updater.log"

# User-Agent required by No-IP (they block generic agents)
USER_AGENT = "NoIP-DDNS-Updater/1.0 python-requests"

# --- Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)


def get_public_ip() -> str | None:
    """Try each IP-lookup service in turn; return the IP string or None."""
    for url in IP_SERVICES:
        try:
            r = requests.get(url, timeout=10, headers={"User-Agent": USER_AGENT})
            r.raise_for_status()
            ip = r.text.strip()
            if ip:
                return ip
        except requests.RequestException as e:
            log.warning("IP service %s failed: %s", url, e)
    log.error("All IP services failed.")
    return None


def load_last_ip() -> str | None:
    if LAST_IP_FILE.exists():
        return LAST_IP_FILE.read_text().strip() or None
    return None


def save_last_ip(ip: str) -> None:
    LAST_IP_FILE.write_text(ip)


def _parse_dyndns_response(service: str, response: str, hostname: str, ip: str) -> bool:
    """Parse a standard DynDNS-protocol response. Returns True on success."""
    log.info("%s response: %s", service, response)
    if response.startswith("good"):
        log.info("%s update successful. %s -> %s", service, hostname, ip)
        return True
    elif response.startswith("nochg"):
        log.info("%s: no change — IP already set to %s.", service, ip)
        return True
    elif response == "nohost":
        log.error("%s: hostname '%s' not found in account.", service, hostname)
    elif response == "badauth":
        log.error("%s: authentication failed. Check credentials.", service)
    elif response == "abuse":
        log.error("%s: account flagged for abuse. Updates blocked.", service)
    elif response == "911":
        log.error("%s: server error (911). Will retry later.", service)
    else:
        log.error("%s: unexpected response: %s", service, response)
    return False


def update_noip(ip: str) -> bool:
    """Send an update to No-IP using DDNS Key authentication."""
    try:
        r = requests.get(
            NOIP_UPDATE_URL,
            params={"hostname": NOIP_HOSTNAME, "myip": ip},
            auth=(NOIP_KEY, NOIP_PASSWORD),
            headers={"User-Agent": USER_AGENT},
            timeout=15,
        )
        return _parse_dyndns_response("No-IP", r.text.strip(), NOIP_HOSTNAME, ip)
    except requests.RequestException as e:
        log.error("Request to No-IP failed: %s", e)
        return False


def update_opendns(ip: str) -> bool:
    """Send an update to OpenDNS using account credentials."""
    try:
        r = requests.get(
            OPENDNS_UPDATE_URL,
            params={"hostname": OPENDNS_LABEL, "myip": ip},
            auth=(OPENDNS_USER, OPENDNS_PASS),
            headers={"User-Agent": USER_AGENT},
            timeout=15,
        )
        return _parse_dyndns_response("OpenDNS", r.text.strip(), OPENDNS_LABEL, ip)
    except requests.RequestException as e:
        log.error("Request to OpenDNS failed: %s", e)
        return False


def run_once() -> None:
    """Check IP and push updates to both services if the IP has changed."""
    current_ip = get_public_ip()
    if not current_ip:
        return

    last_ip = load_last_ip()
    if current_ip == last_ip:
        log.info("IP unchanged (%s). No update needed.", current_ip)
        return

    log.info("IP changed: %s -> %s. Sending updates...", last_ip or "unknown", current_ip)

    noip_ok    = update_noip(current_ip)
    opendns_ok = update_opendns(current_ip)

    if noip_ok and opendns_ok:
        save_last_ip(current_ip)
    elif noip_ok or opendns_ok:
        # Partial success — log which service failed; don't cache the IP so
        # we retry both services on the next run.
        log.warning(
            "Partial update — No-IP: %s, OpenDNS: %s. Will retry on next run.",
            "OK" if noip_ok else "FAILED",
            "OK" if opendns_ok else "FAILED",
        )
    else:
        log.error("Both updates failed. Will retry on next run.")


def run_loop() -> None:
    """Continuous loop — useful when run directly (not via Task Scheduler)."""
    log.info(
        "DDNS updater started. No-IP: %s  OpenDNS: %s  Interval: %ds",
        NOIP_HOSTNAME, OPENDNS_LABEL, CHECK_INTERVAL,
    )
    try:
        while True:
            try:
                run_once()
            except Exception as e:
                log.exception("Unexpected error: %s", e)
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        log.info("Interrupted by user (Ctrl-C). Exiting.")


if __name__ == "__main__":
    if "--once" in sys.argv:
        # Task Scheduler mode: run once and exit
        run_once()
    else:
        # Standalone loop mode
        run_loop()
