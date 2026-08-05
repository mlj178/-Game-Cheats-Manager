"""Search for all potential API keys in memory."""
from __future__ import annotations
import re
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = int(sys.argv[1]) if len(sys.argv) > 1 else 5408

# Search for patterns that look like API keys
# Common patterns: base64-like, alphanumeric with specific length
patterns = [
    r'(?<![A-Za-z0-9_\-])([A-Za-z0-9_\-]{32,64})(?![A-Za-z0-9_\-])',  # 32-64 chars
    r'(?<![A-Za-z0-9_\-])([A-Za-z0-9_\-+/=]{40,80})(?![A-Za-z0-9_\-+/=])',  # base64-like
]

candidates: set[str] = set()
print(f"Scanning PID {pid} for API key candidates...")

for chunk in iter_readable_process_memory(pid):
    text = chunk.decode('latin1', errors='replace')
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            candidate = match.group(1)
            # Filter out obvious non-keys
            if any(x in candidate.lower() for x in ['endpoint', 'module', 'config', 'version', 'implementation', 'python', 'thread', 'download', 'upload', 'trainer', 'fling', 'gcm']):
                continue
            if candidate.startswith(('a', 'u')) and len(candidate) < 50:
                continue
            if len(set(candidate)) < 10:  # Too few unique chars
                continue
            candidates.add(candidate)

# Sort by length and show top candidates
sorted_candidates = sorted(candidates, key=len, reverse=True)
print(f"\nFound {len(sorted_candidates)} candidates")
print("\nTop 50 candidates (sorted by length):")
for i, c in enumerate(sorted_candidates[:50], 1):
    print(f"{i:2d}. [{len(c):2d}] {c}")

# Also search near specific markers
print("\n\n=== Searching near specific markers ===")
markers = [b'API_KEY', b'api_key', b'apiKey', b'token', b'TOKEN', b'secret', b'SECRET']
for chunk in iter_readable_process_memory(pid):
    for marker in markers:
        idx = chunk.find(marker)
        if idx >= 0:
            context_start = max(0, idx - 100)
            context_end = min(len(chunk), idx + 200)
            context = chunk[context_start:context_end].decode('latin1', errors='replace')
            print(f"\nMarker '{marker.decode()}' found:")
            print(context)
