"""Extract the complete get_signed_download_url function from memory."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from gcm_batch.extract_config import iter_readable_process_memory

pid = 5408

# Search for the complete function implementation
print("=== Searching for get_signed_download_url implementation ===")
for chunk in iter_readable_process_memory(pid):
    idx = chunk.find(b"get_signed_download_url")
    while idx >= 0:
        # Get a very large context
        context_start = max(0, idx - 200)
        context_end = min(len(chunk), idx + 2000)
        context = chunk[context_start:context_end].decode('latin1', errors='replace')
        print(f"\n--- Offset {idx} ---")
        print(context)
        print("---")
        idx = chunk.find(b"get_signed_download_url", idx + 1)

# Search for the actual request code with x-api-key
print("\n\n=== Searching for x-api-key usage context ===")
for chunk in iter_readable_process_memory(pid):
    idx = chunk.find(b"x-api-key")
    while idx >= 0:
        context_start = max(0, idx - 500)
        context_end = min(len(chunk), idx + 500)
        context = chunk[context_start:context_end].decode('latin1', errors='replace')
        print(f"\n--- Offset {idx} ---")
        print(context)
        print("---")
        idx = chunk.find(b"x-api-key", idx + 1)

# Search for filePath parameter usage
print("\n\n=== Searching for filePath usage context ===")
for chunk in iter_readable_process_memory(pid):
    idx = chunk.find(b"filePath")
    while idx >= 0:
        context_start = max(0, idx - 300)
        context_end = min(len(chunk), idx + 300)
        context = chunk[context_start:context_end].decode('latin1', errors='replace')
        print(f"\n--- Offset {idx} ---")
        print(context)
        print("---")
        idx = chunk.find(b"filePath", idx + 1)

# Search for signedUrl response parsing
print("\n\n=== Searching for signedUrl parsing context ===")
for chunk in iter_readable_process_memory(pid):
    idx = chunk.find(b"signedUrl")
    while idx >= 0:
        context_start = max(0, idx - 300)
        context_end = min(len(chunk), idx + 300)
        context = chunk[context_start:context_end].decode('latin1', errors='replace')
        print(f"\n--- Offset {idx} ---")
        print(context)
        print("---")
        idx = chunk.find(b"signedUrl", idx + 1)
