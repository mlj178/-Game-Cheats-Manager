"""Scan GCM process memory for all potential API keys."""
from __future__ import annotations
import re
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = int(sys.argv[1]) if len(sys.argv) > 1 else 5408

# Match potential API keys: 20-64 alphanumeric chars
key_re = re.compile(r'(?<![A-Za-z0-9_-])([A-Za-z0-9_-]{20,64})(?![A-Za-z0-9_-])')

keys: set[str] = set()
for chunk in iter_readable_process_memory(pid):
    text = chunk.decode('latin1', 'ignore')
    for m in key_re.findall(text):
        # Filter out obvious non-keys
        if m in {'SIGNED_URL_DOWNLOAD_ENDPOINT', 'CLIENT_API_KEY', 'implementation_version', 'a_implementation_string'}:
            continue
        if m.startswith('a') and m[1:2].isupper() and len(m) < 30:
            continue
        keys.add(m)

# Sort by length (longer first) and filter
sorted_keys = sorted(keys, key=len, reverse=True)
print(f"Found {len(sorted_keys)} potential API keys")
print()
for k in sorted_keys[:50]:  # Show top 50
    print(f"{len(k):2d}: {k}")
