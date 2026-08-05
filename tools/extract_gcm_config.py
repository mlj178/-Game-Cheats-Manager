from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError

from gcm_batch.extract_config import find_config_candidates, iter_readable_process_memory
from gcm_batch.runner import get_signed_download_url


def _fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--file-path", required=True)
    args = parser.parse_args()

    candidates = find_config_candidates(iter_readable_process_memory(args.pid))
    endpoints = [value for value in candidates.endpoints if "execute-api." in value]
    if not endpoints:
        endpoints = candidates.endpoints
    api_keys = sorted(
        (value for value in candidates.api_keys if value.isalnum()),
        key=len,
        reverse=True,
    )
    if not (1 <= len(endpoints) <= 8):
        print(json.dumps({"ok": False, "reason": "endpoint_candidate_count", "count": len(endpoints)}))
        return 2
    if not (1 <= len(api_keys) <= 16):
        print(json.dumps({"ok": False, "reason": "key_candidate_count", "count": len(api_keys)}))
        return 2

    attempts: list[dict[str, object]] = []
    selected: tuple[str, str] | None = None
    for endpoint in endpoints:
        for key in api_keys:
            attempt = {"endpoint": _fingerprint(endpoint), "key": _fingerprint(key)}
            try:
                signed = get_signed_download_url(endpoint, key, args.file_path, timeout=15)
                if not signed.lower().startswith("https://"):
                    raise ValueError("non_https_signed_url")
            except HTTPError as exc:
                attempt.update(outcome="http_error", status=exc.code)
            except (URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                attempt.update(outcome=type(exc).__name__)
            else:
                attempt.update(outcome="validated")
                selected = (endpoint, key)
                attempts.append(attempt)
                break
            attempts.append(attempt)
        if selected:
            break

    if selected is None:
        print(json.dumps({"ok": False, "reason": "no_valid_pair", "attempts": attempts}))
        return 3

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".tmp")
    if output.exists() or temp.exists():
        print(json.dumps({"ok": False, "reason": "refuse_overwrite"}))
        return 4
    payload = {"signed_url_endpoint": selected[0], "client_api_key": selected[1]}
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, output)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise

    print(
        json.dumps(
            {
                "ok": True,
                "endpoint": _fingerprint(selected[0]),
                "key": _fingerprint(selected[1]),
                "attempts": attempts,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
