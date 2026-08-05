"""Test with various header combinations."""
import json
import urllib.request
import urllib.error

file_path = "GCM/GCM Trainers/Crab Champions Trainer.exe"
endpoint = "https://api.gamezonelabs.com/downloadurl"
api_key = "at7u1RpTp6f7NFyGfFaRge52ztvs2lMkQ63mEMMAB"

# Test different header combinations
test_cases = [
    {
        "name": "Basic with User-Agent GCM",
        "headers": {
            "x-api-key": api_key,
            "User-Agent": "GCM",
        }
    },
    {
        "name": "With Origin",
        "headers": {
            "x-api-key": api_key,
            "User-Agent": "GCM/2.0",
            "Origin": "https://gamezonelabs.com",
        }
    },
    {
        "name": "With Referer",
        "headers": {
            "x-api-key": api_key,
            "User-Agent": "GCM/2.0",
            "Referer": "https://gamezonelabs.com/",
        }
    },
    {
        "name": "Full browser-like",
        "headers": {
            "x-api-key": api_key,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Origin": "https://gamezonelabs.com",
            "Referer": "https://gamezonelabs.com/",
            "Accept": "application/json",
        }
    },
    {
        "name": "API key in query param",
        "headers": {
            "User-Agent": "GCM/2.0",
        },
        "url_suffix": f"&apiKey={api_key}"
    },
    {
        "name": "API key as api_key header",
        "headers": {
            "api_key": api_key,
            "User-Agent": "GCM/2.0",
        }
    },
]

for i, test in enumerate(test_cases, 1):
    print(f"\n=== Test {i}: {test['name']} ===")
    try:
        url = f"{endpoint}?filePath={urllib.request.quote(file_path)}"
        if "url_suffix" in test:
            url += test["url_suffix"]
        req = urllib.request.Request(url, headers=test["headers"])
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
