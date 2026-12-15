"""Capture 3 Warm Editorial Streamlit screenshots cleanly via Choreographer CDP."""
from __future__ import annotations

import asyncio
import base64
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

import choreographer as choreo

ROOT = Path(__file__).resolve().parents[1]


async def _grab_shots(shots: list[tuple[str, Path, int, int]]) -> None:
    async with choreo.Browser(headless=True) as browser:
        tab = browser.get_tab()
        for url, dest, w, h in shots:
            await tab.send_command(
                "Emulation.setDeviceMetricsOverride",
                params={"width": w, "height": h, "deviceScaleFactor": 1.5, "mobile": False},
            )
            await tab.send_command("Page.navigate", params={"url": url})
            await asyncio.sleep(13.0)
            res = await tab.send_command("Page.captureScreenshot", params={"format": "png"})
            data_b64 = res["result"]["data"]
            dest.write_bytes(base64.b64decode(data_b64))
            print(f"Captured {dest.name} ({dest.stat().st_size:,} bytes)", flush=True)


def capture_streamlit_shots() -> None:
    port = 8514
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            f"--server.port={port}",
            "--server.headless=true",
            "--browser.gatherUsageStats=false",
        ],
        cwd=str(ROOT),
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if proc.stdin:
        try:
            proc.stdin.write(b"\n")
            proc.stdin.flush()
        except Exception:
            pass
    try:
        url_health = f"http://127.0.0.1:{port}/_stcore/health"
        ready = False
        for _ in range(40):
            try:
                with urllib.request.urlopen(url_health, timeout=2) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.5)
        if not ready:
            raise RuntimeError("Streamlit health endpoint did not become ready")
        time.sleep(1.5)

        shots = [
            (f"http://127.0.0.1:{port}/", ROOT / "demo" / "story-01-navy.png", 1366, 920),
            (f"http://127.0.0.1:{port}/?route=explore&page=0", ROOT / "demo" / "explore-global-navy.png", 1366, 920),
        ]
        asyncio.run(_grab_shots(shots))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    capture_streamlit_shots()
