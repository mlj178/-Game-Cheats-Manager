"""Test other potential API keys found in memory."""
import json
import urllib.request
import urllib.error

file_path = "GCM/GCM Trainers/Crab Champions Trainer.exe"
endpoint = "https://api.gamezonelabs.com/downloadurl"

# Potential keys found in memory
potential_keys = [
    "at7u1RpTp6f7NFyGfFaRge52ztvs2lMkQ63mEMMAB",  # Original
    "74r0nSxPhkY1Zqfnxyaz5HgDeS2Z0lzcnXDpeR9clWkOvkgRdcpM2LamhLGAv9M65uw6AJZua6wMw__",
    "7G1dBqhl77PnuEtsK2qSUTUIQqfEGu1h9cHzDA2hg5UC32YLriD9jlfjFRfGwhbzxly9v1HQ__",
]

for i, key in enumerate(potential_keys, 1):
    print(f"\n=== Test {i}: Key = {key[:40]}... ===")
    try:
        url = f"{endpoint}?filePath={urllib.request.quote(file_path)}"
        req = urllib.request.Request(url, headers={
            "x-api-key": key,
            "User-Agent": "GCM/2.0",
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read(4096).decode("utf-8")
            print(f"✓ SUCCESS! Status: {resp.status}")
            print(f"Body: {data[:500]}")
    except urllib.error.HTTPError as e:
        print(f"✗ HTTP Error {e.code}: {e.reason}")
        body = e.read(4096).decode("utf-8", errors="replace")
        print(f"Body: {body[:200]}")
    except Exception as e:
        print(f"✗ Error: {e}")
