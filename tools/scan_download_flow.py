"""Deep analysis of GCM download mechanism from process memory."""
from __future__ import annotations
import re
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = int(sys.argv[1]) if len(sys.argv) > 1 else 5408

# Search patterns for download-related code
patterns = {
    "function_names": re.compile(r'(?:get_signed|download|fetch|request|upload)[a-z_]*', re.IGNORECASE),
    "http_headers": re.compile(r'(?:x-[a-z-]+|content-[a-z-]+|authorization|user-agent|accept|referer|origin)', re.IGNORECASE),
    "url_params": re.compile(r'(?:filePath|signedUrl|apiKey|api_key|token|policy|signature)[a-zA-Z_]*', re.IGNORECASE),
    "error_messages": re.compile(r'(?:Error|Failed|Invalid|Missing)[^"]{5,100}', re.IGNORECASE),
    "config_keys": re.compile(r'(?:SIGNED_URL|CLIENT_API|BASE_URL|DOWNLOAD|UPLOAD)[A-Z_]*', re.IGNORECASE),
}

results: dict[str, set[str]] = {k: set() for k in patterns}

print(f"Scanning PID {pid} for download-related patterns...")

for chunk in iter_readable_process_memory(pid):
    text = chunk.decode('latin1', errors='replace')
    for category, pattern in patterns.items():
        for match in pattern.findall(text):
            if len(match) > 3:  # Filter out too-short matches
                results[category].add(match)

print("\n=== Function Names ===")
for name in sorted(results["function_names"]):
    print(f"  {name}")

print("\n=== HTTP Headers ===")
for header in sorted(results["http_headers"]):
    print(f"  {header}")

print("\n=== URL Parameters ===")
for param in sorted(results["url_params"]):
    print(f"  {param}")

print("\n=== Config Keys ===")
for key in sorted(results["config_keys"]):
    print(f"  {key}")

print("\n=== Error Messages (sample) ===")
errors = sorted(results["error_messages"])
for msg in errors[:20]:
    print(f"  {msg[:80]}")

# Now search for complete function signatures and code patterns
print("\n\n=== Searching for complete download flow ===")
flow_markers = [
    b"get_signed_download_url",
    b"downloadurl",
    b"signedUrl",
    b"x-api-key",
    b"filePath",
    b"CLIENT_API_KEY",
    b"SIGNED_URL_DOWNLOAD_ENDPOINT",
]

for marker in flow_markers:
    count = 0
    for chunk in iter_readable_process_memory(pid):
        idx = chunk.find(marker)
        if idx >= 0:
            count += 1
            if count <= 2:  # Show first 2 occurrences
                context_start = max(0, idx - 100)
                context_end = min(len(chunk), idx + 300)
                context = chunk[context_start:context_end].decode('latin1', errors='replace')
                print(f"\nMarker: {marker.decode()}")
                print(context)
    print(f"\nTotal occurrences of '{marker.decode()}': {count}")
