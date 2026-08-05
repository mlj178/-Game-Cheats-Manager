"""Test GCM download with various headers to find what works."""
import json
import urllib.request
import urllib.error

file_path = "GCM/GCM Trainers/Crab Champions Trainer.exe"
endpoint = "https://api.gamezonelabs.com/downloadurl"
api_key = "at7u1RpTp6f7NFyGfFaRge52ztvs2lMkQ63mEMMAB"

# Test 1: downloadurl with x-api-key
print("=== Test 1: downloadurl + x-api-key ===")
try:
    url = f"{endpoint}?filePath={urllib.request.quote(file_path)}"
    req = urllib.request.Request(url, headers={
        "x-api-key": api_key,
        "User-Agent": "GCM/2.0",
        "Accept": "*/*",
    })
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = resp.read(4096).decode("utf-8")
        print(f"Status: {resp.status}")
        print(f"Body: {data[:500]}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    print(f"Headers: {dict(e.headers)}")
    body = e.read(4096).decode("utf-8", errors="replace")
    print(f"Body: {body[:500]}")

# Test 2: direct resource URL
print("\n=== Test 2: direct resource URL ===")
try:
    url = f"https://api.gamezonelabs.com/GCM/GCM%20Trainers/Crab%20Champions%20Trainer.exe"
    req = urllib.request.Request(url, headers={
        "User-Agent": "GCM/2.0",
        "Accept": "*/*",
    })
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Status: {resp.status}")
        print(f"Content-Type: {resp.headers.get('Content-Type')}")
        print(f"Content-Length: {resp.headers.get('Content-Length')}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    print(f"Headers: {dict(e.headers)}")
    body = e.read(4096).decode("utf-8", errors="replace")
    print(f"Body: {body[:500]}")

# Test 3: downloadurl without key
print("\n=== Test 3: downloadurl without key ===")
try:
    url = f"{endpoint}?filePath={urllib.request.quote(file_path)}"
    req = urllib.request.Request(url, headers={
        "User-Agent": "GCM/2.0",
    })
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = resp.read(4096).decode("utf-8")
        print(f"Status: {resp.status}")
        print(f"Body: {data[:500]}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    body = e.read(4096).decode("utf-8", errors="replace")
    print(f"Body: {body[:500]}")

# Test 4: appversion endpoint
print("\n=== Test 4: appversion endpoint ===")
try:
    url = "https://api.gamezonelabs.com/appversion?appName=GCM"
    req = urllib.request.Request(url, headers={
        "User-Agent": "GCM/2.0",
    })
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = resp.read(4096).decode("utf-8")
        print(f"Status: {resp.status}")
        print(f"Body: {data[:500]}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    body = e.read(4096).decode("utf-8", errors="replace")
    print(f"Body: {body[:500]}")
