"""Scan memory around CLIENT_API_KEY marker more carefully."""
from __future__ import annotations
import re
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = int(sys.argv[1]) if len(sys.argv) > 1 else 5408

marker = b"CLIENT_API_KEY"
context_size = 8192

print(f"Scanning PID {pid} for CLIENT_API_KEY marker...")
found = 0
for chunk in iter_readable_process_memory(pid):
    idx = chunk.find(marker)
    while idx >= 0:
        found += 1
        # Show context around the marker
        start = max(0, idx - 256)
        end = min(len(chunk), idx + len(marker) + 512)
        context = chunk[start:end]

        print(f"\n=== Found marker #{found} at offset {idx} ===")
        print(f"Context (latin1):")
        print(context.decode('latin1', errors='replace'))
        print(f"\nHex around marker:")
        print(chunk[idx-32:idx+len(marker)+64].hex(' '))

        # Look for potential key patterns
        nearby_text = context.decode('latin1', errors='replace')
        # Look for patterns like: key=xxx, "xxx", 'xxx', or just alphanumeric strings
        patterns = [
            r'(?:key|api[_-]?key|token)["\s:=]+([A-Za-z0-9_\-]{20,100})',
            r'["\']([A-Za-z0-9_\-]{30,80})["\']',
        ]
        for pat in patterns:
            matches = re.findall(pat, nearby_text, re.IGNORECASE)
            if matches:
                print(f"\nPotential keys from pattern '{pat}':")
                for m in matches[:5]:
                    print(f"  {m}")

        idx = chunk.find(marker, idx + 1)

print(f"\nTotal markers found: {found}")
