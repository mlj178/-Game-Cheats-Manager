from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

from gcm_batch.catalog import build_manifest, freeze_manifest, load_all
from gcm_batch.fling_workflow import run_fling_workflow
from gcm_batch.http import classify_url
from gcm_batch.runner import RunPaths, candidate_methods, load_manifest, run_task
from gcm_batch.security import ScanResult
from gcm_batch.storage import file_sha256, load_latest_events


DEFAULT_DB_DIR = Path(r"C:\Users\17242\AppData\Roaming\GCM Settings\db")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Game Cheats Manager deterministic batch downloader")
    commands = parser.add_subparsers(dest="command", required=True)

    manifest = commands.add_parser("manifest", help="freeze the fixed 14-sample manifest")
    manifest.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    manifest.add_argument("--output", type=Path, default=Path("工作流数据/14样本任务.jsonl"))
    manifest.add_argument("--snapshot-dir", type=Path, default=Path("工作流数据/索引快照"))

    probe = commands.add_parser("probe", help="show deterministic method routing without downloading")
    probe.add_argument("--manifest", type=Path, default=Path("工作流数据/14样本任务.jsonl"))
    probe.add_argument("--gcm-base-url", default=os.environ.get("GCM_BASE_URL"))
    probe.add_argument("--signed-url-endpoint", default=os.environ.get("GCM_SIGNED_URL_ENDPOINT"))
    probe.add_argument("--client-api-key", default=os.environ.get("GCM_CLIENT_API_KEY"))

    run = commands.add_parser("run", help="download one category or all categories serially")
    run.add_argument("--manifest", type=Path, default=Path("工作流数据/14样本任务.jsonl"))
    run.add_argument("--result", type=Path, default=Path("工作流数据/14样本结果.jsonl"))
    run.add_argument("--work-dir", type=Path, default=Path("工作流数据/临时下载"))
    run.add_argument("--library-dir", type=Path, default=Path("修改器库"))
    run.add_argument("--category", default="all")
    run.add_argument("--gcm-base-url", default=os.environ.get("GCM_BASE_URL"))
    run.add_argument("--signed-url-endpoint", default=os.environ.get("GCM_SIGNED_URL_ENDPOINT"))
    run.add_argument("--client-api-key", default=os.environ.get("GCM_CLIENT_API_KEY"))
    run.add_argument("--skip-scan", action="store_true", help="record an explicit scan skip; never executes payloads")

    summary = commands.add_parser("summary", help="write latest terminal state summary")
    summary.add_argument("--result", type=Path, default=Path("工作流数据/14样本结果.jsonl"))
    summary.add_argument("--output", type=Path, default=Path("工作流数据/14样本汇总.json"))

    fling = commands.add_parser(
        "fling-workflow",
        help="freeze, resume, and report the complete FLiNG catalog",
    )
    fling.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    fling.add_argument("--manifest", type=Path, default=Path("工作流数据/风灵全量任务.jsonl"))
    fling.add_argument("--result", type=Path, default=Path("工作流数据/风灵全量结果.jsonl"))
    fling.add_argument("--report", type=Path, default=Path("工作流数据/风灵下载汇总.md"))
    fling.add_argument("--work-dir", type=Path, default=Path("工作流数据/风灵临时下载"))
    fling.add_argument("--library-dir", type=Path, default=Path("修改器库"))
    fling.add_argument("--refresh-manifest", action="store_true")
    fling.add_argument(
        "--skip-scan",
        action="store_true",
        help="record an explicit scan skip; never executes payloads",
    )
    fling.add_argument("--workers", type=int, default=1, help="maximum concurrent downloads")
    return parser


def create_manifest(db_dir: Path, output: Path, snapshot_dir: Path) -> list[object]:
    indexes = load_all(db_dir)
    tasks = build_manifest(indexes)
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}
    for name in indexes:
        source = db_dir / name
        before = file_sha256(source)
        destination = snapshot_dir / name
        shutil.copy2(source, destination)
        after = file_sha256(source)
        if before != after:
            raise RuntimeError(f"source_database_changed_during_snapshot:{name}")
        hashes[name] = before
    freeze_manifest(tasks, output)
    (snapshot_dir / "sha256.json").write_text(
        json.dumps(hashes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return tasks


def write_summary(result_path: Path, output: Path) -> dict[str, object]:
    latest = load_latest_events(result_path)
    tasks = [event.to_dict() for _, event in sorted(latest.items())]
    counts = dict(sorted(Counter(event.state for event in latest.values()).items()))
    summary: dict[str, object] = {"total": len(tasks), "counts": counts, "tasks": tasks}
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, output)
    return summary


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "manifest":
        tasks = create_manifest(args.db_dir, args.output, args.snapshot_dir)
        print(f"manifest: {len(tasks)} tasks -> {args.output}")
        return 0

    if args.command == "probe":
        tasks = load_manifest(args.manifest)
        rows = []
        for task in tasks:
            rows.append(
                {
                    "sample_id": task.sample_id,
                    "category": task.category,
                    "game_name": task.game_name,
                    "official_type": classify_url(task.official_url) if task.official_url else "none",
                    "methods": [
                        name
                        for name, _ in candidate_methods(
                            task,
                            args.gcm_base_url,
                            signed_url_endpoint=args.signed_url_endpoint,
                            client_api_key=args.client_api_key,
                        )
                    ],
                }
            )
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    if args.command == "run":
        tasks = load_manifest(args.manifest)
        if args.category != "all":
            tasks = [task for task in tasks if task.category == args.category]
            if not tasks:
                raise SystemExit(f"unknown_or_empty_category:{args.category}")
        paths = RunPaths(args.work_dir, args.library_dir, args.result)
        scanner = (
            (lambda _path: ScanResult(True, "skipped_by_flag", 0, "scan_explicitly_skipped"))
            if args.skip_scan
            else None
        )
        results = []
        for task in tasks:
            kwargs = {
                "gcm_base_url": args.gcm_base_url,
                "signed_url_endpoint": args.signed_url_endpoint,
                "client_api_key": args.client_api_key,
            }
            if scanner is not None:
                kwargs["scanner"] = scanner
            result = run_task(task, paths, **kwargs)
            results.append(result)
            print(f"[{task.sample_id}] {task.category} {task.game_name}: {result['state']}")
        failed = sum(result["state"] in {"failed_final", "security_blocked"} for result in results)
        return 2 if failed else 0

    if args.command == "fling-workflow":
        def show_progress(task, outcome):
            print(
                f"[{task.sample_id}] {task.display_name or task.game_name}: "
                f"{outcome.get('state', 'unknown')}"
            )

        code, counts = run_fling_workflow(
            db_dir=args.db_dir,
            manifest_path=args.manifest,
            result_path=args.result,
            report_path=args.report,
            work_dir=args.work_dir,
            library_dir=args.library_dir,
            refresh_manifest=args.refresh_manifest,
            skip_scan=args.skip_scan,
            progress=show_progress,
            workers=args.workers,
        )
        print(json.dumps(counts, ensure_ascii=False))
        return code

    summary = write_summary(args.result, args.output)
    print(json.dumps({"total": summary["total"], "counts": summary["counts"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
