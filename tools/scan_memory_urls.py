"""Scan GCM process memory for URLs related to S3/GCM config."""
from __future__ import annotations
import re
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = int(sys.argv[1]) if len(sys.argv) > 1 else 5408

url_re = re.compile(r'https?://[^\s\x00"\'<>]{4,512}', re.IGNORECASE)
keywords = ['gamezone', 'gcm', 'amazonaws', 'signed', 'trainer', 'fling', 'api', 's3', 'cloudfront', 'download', 'upload', 'execute-api', 'flingtrainer']

urls: set[str] = set()
for chunk in iter_readable_process_memory(pid):
    text = chunk.decode('latin1', 'ignore')
    for m in url_re.findall(text):
        urls.add(m.rstrip('\x00'))

print(f"Found {len(urls)} unique URLs total")
print()

filtered = sorted(u for u in urls if any(k in u.lower() for k in keywords))
print(f"Filtered ({len(filtered)}):")
for u in filtered:
    print(u)
