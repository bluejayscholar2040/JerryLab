
import subprocess
import socket
import time
from datetime import datetime
from pathlib import Path

def check_connectivity():
    try:
        result = subprocess.run(
            ["ping", "-c", "4", "8.8.8.8"],
            capture_output=True,
            text=True,
            timeout=15
        )
        status = "PASS" if result.returncode == 0 else "FAIL"
        return f"{status}\n{result.stdout}\n{result.stderr}"
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"ERROR: {error}"

def check_dns():
    try:
        start = time.perf_counter()
        address = socket.gethostbyname("google.com")
        elapsed = (time.perf_counter() - start) * 1000
        return f"PASS: {address}\nLookup time: {elapsed:.2f} ms"
    except socket.gaierror as error:
        return f"FAIL: {error}"

report = f"""
JerryLab Network Diagnostics
Date: {datetime.now().isoformat()}

--- Connectivity Test ---
{check_connectivity()}

--- DNS Resolution Test ---
{check_dns()}
"""

print(report)

Path("diagnostic-report.txt").write_text(report)
print("Report saved successfully.")
