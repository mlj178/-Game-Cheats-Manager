"""Test download with the correct API key found in captured HTTP request."""
import json
import urllib.request
import urllib.parse

# Correct key (without the 'a' prefix from Python marshal encoding)
api_key = "t7u1RpTp6f7NFyGfFaRge52ztvs2lMkQ63mEMMAB"
endpoint = "https://api.gamezonelabs.com/downloadurl"
file_path = "GCM/GCM Trainers/Crab Champions Trainer.exe"

url = endpoint + "?" + urllib.parse.urlencode({"filePath": file_path})
req = urllib.request.Request(url, headers={
    "x-api-key": api_key,
    "User-Agent": "python-requests/2.32.5",
    "Accept-Encoding": "gzip, deflate",
    "Accept": "*/*",
    "Connection": "keep-alive",
})

print(f"Requesting signed URL for: {file_path}")
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = resp.read(1024 * 1024).decode("utf-8")
        data = json.loads(payload)
        signed_url = data.get("signedUrl")
        print(f"Got signed URL: {signed_url[:200]}...")

        # Now download the trainer
        print("\nDownloading trainer...")
        req2 = urllib.request.Request(signed_url, headers={
            "User-Agent": "python-requests/2.32.5",
        })
        with urllib.request.urlopen(req2, timeout=60) as resp2:
            content = resp2.read()
            print(f"Downloaded {len(content)} bytes")
            # Save to file
            output_path = r"D:\codex_env\修改器库-Game Cheats Manager\Crab_Champions_Trainer.exe"
            with open(output_path, "wb") as f:
                f.write(content)
            print(f"Saved to: {output_path}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.reason}")
    body = e.read(4096).decode("utf-8", errors="replace")
    print(f"Body: {body}")
except Exception as e:
    print(f"Error: {e}")
