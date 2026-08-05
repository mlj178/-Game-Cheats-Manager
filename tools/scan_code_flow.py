"""Scan for code flow and function signatures."""
import re
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = 5408

# Look for Python bytecode patterns and function definitions
print(f"Scanning PID {pid} for download code flow...")

# Search for specific patterns that indicate download logic
markers = [
    b"def get_signed",
    b"def download",
    b"def fetch",
    b"requests.get",
    b"requests.post",
    b"urllib.request",
    b"urllib3",
    b"httpx",
    b"aiohttp",
]

for marker in markers:
    count = 0
    for chunk in iter_readable_process_memory(pid):
        idx = chunk.find(marker)
        if idx >= 0:
            count += 1
            if count == 1:
                context = chunk[max(0, idx-50):idx+200].decode('latin1', errors='replace')
                print(f"\n{marker.decode()}:")
                print(context)
    if count > 0:
        print(f"  Found {count} times")

# Search for complete code blocks around download
print("\n\n=== Searching for download function context ===")
for chunk in iter_readable_process_memory(pid):
    # Look for get_signed_download_url function
    idx = chunk.find(b"get_signed_download_url")
    if idx >= 0:
        # Get a larger context
        context_start = max(0, idx - 500)
        context_end = min(len(chunk), idx + 1000)
        context = chunk[context_start:context_end].decode('latin1', errors='replace')
        print("\n=== get_signed_download_url context ===")
        print(context)
        break
