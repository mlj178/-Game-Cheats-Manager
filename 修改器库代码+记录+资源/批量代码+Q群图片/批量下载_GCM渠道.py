"""
GCM 渠道批量下载器
- 读取 5 个 JSON 索引快照（3652 条）+ translations.json
- 按 05-文件夹命名规则 生成文件夹名
- 走 GCM S3 签名渠道下载到 `修改器库/<文件夹名>/<原始文件名>`
- 支持断点续传、并发、已存在跳过
用法:
    python 批量下载_GCM渠道.py                       # 全量下载(4并发)
    python 批量下载_GCM渠道.py --category gcm        # 只下某来源
    python 批量下载_GCM渠道.py --resume              # 断点续传(跳过已成功)
    python 批量下载_GCM渠道.py --workers 1           # 串行
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

# ===== 配置 =====
GCM_SIGNED_URL_ENDPOINT = "https://api.gamezonelabs.com/downloadurl"
GCM_CLIENT_API_KEY = "t7u1RpTp6f7NFyGfFaRge52ztvs2lMkQ63mEMMAB"
DB_DIR = Path(r"C:\Users\17242\AppData\Roaming\GCM Settings\db")
# 用脚本文件位置定位项目根目录，避免依赖运行时 cwd
SCRIPT_DIR = Path(__file__).resolve().parent
SNAPSHOT_DIR = SCRIPT_DIR / "工作流数据" / "索引快照"
DEFAULT_LIBRARY_DIR = Path(r"E:\修改器库-Game Cheats Manager\修改器库")
DEFAULT_RESULT_PATH = SCRIPT_DIR / "工作流数据" / "GCM全量结果.jsonl"
DEFAULT_REPORT_PATH = SCRIPT_DIR / "下载进度记录.md"

# origin -> 默认作者（无 author 字段时使用）
DEFAULT_AUTHOR = {
    "fling_main": "风灵",
    "fling_archive": "风灵",
    "xiaoxing": "小幸",
    "the_cheat_script": "The Cheat Script",
    "gcm": "GCM",
}

# 下载顺序：量小的先跑，便于早期验证流程
CATEGORY_ORDER = ["gcm", "xiaoxing", "fling_main", "fling_archive", "other", "ct_other", "the_cheat_script"]

# 5 个 JSON 文件（gcm_trainers.json 内含 gcm/other/ct_other 三种 origin）
JSON_FILES = ["gcm_trainers.json", "fling_main.json", "fling_archive.json", "xiaoxing.json", "cheat_table.json"]

_result_lock = threading.Lock()


# ===== 数据加载 =====
def load_translations() -> dict[str, str]:
    """加载 translations.json，返回 en_US(去空格) -> zh_CN 映射"""
    path = DB_DIR / "translations.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    table: dict[str, str] = {}
    for item in data:
        en = (item.get("en_US") or "").strip()
        zh = item.get("zh_CN")
        if en and zh:
            table[en] = zh
    return table


def safe_name(name: str) -> str:
    """Windows 文件夹名安全化：替换不安全字符，去掉尾部空格/点"""
    for ch in [":", "<", ">", '"', "/", "\\", "|", "?", "*"]:
        name = name.replace(ch, "_")
    return name.rstrip(" .")


def build_folder_name(item: dict, translations: dict[str, str]) -> tuple[str, str]:
    """按 05 规则生成文件夹名，返回 (文件夹名, 中文游戏名)"""
    origin = item.get("origin", "")
    author = item.get("author") or DEFAULT_AUTHOR.get(origin, "未知")
    game_name = item.get("game_name", "")
    zh = translations.get(game_name) or game_name
    suffix = item.get("custom_name_zh") or "修改器"
    folder = f"[{author}]《{safe_name(zh)}》{suffix}"
    return folder, zh


def load_all_tasks() -> list[dict]:
    """加载 5 个 JSON，生成全量任务列表（按来源顺序+游戏名排序，固定 sample_id）"""
    translations = load_translations()
    tasks: list[dict] = []
    # 数据源优先用索引快照（冻结副本），快照缺失时回退到 GCM Settings\db 原始数据
    for json_file in JSON_FILES:
        snapshot_path = SNAPSHOT_DIR / json_file
        db_path = DB_DIR / json_file
        path = snapshot_path if snapshot_path.exists() else db_path
        if not path.exists():
            print(f"[警告] 缺失数据文件: {path}")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data:
            origin = item.get("origin", "")
            if origin not in CATEGORY_ORDER:
                continue
            folder, zh = build_folder_name(item, translations)
            tasks.append({
                "game_name": item.get("game_name", ""),
                "origin": origin,
                "gcm_url": item.get("gcm_url", ""),
                "version": item.get("version", ""),
                "author": item.get("author") or DEFAULT_AUTHOR.get(origin, ""),
                "folder": folder,
                "display_name": zh,
                "filename": os.path.basename(item.get("gcm_url", "")),
            })
    order_map = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    tasks.sort(key=lambda t: (order_map.get(t["origin"], 99), t["game_name"]))
    for i, t in enumerate(tasks, 1):
        t["sample_id"] = f"{i:04d}"
    return tasks


# ===== 下载核心 =====
def get_signed_url(file_path_on_s3: str) -> str:
    """请求 GCM 签名接口，返回带签名的下载 URL"""
    url = GCM_SIGNED_URL_ENDPOINT + "?" + urllib.parse.urlencode({"filePath": file_path_on_s3})
    headers = {
        "x-api-key": GCM_CLIENT_API_KEY,
        "User-Agent": "python-requests/2.32.5",
        "Accept-Encoding": "gzip, deflate",
        "Accept": "*/*",
        "Connection": "keep-alive",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = resp.read(1024 * 1024).decode("utf-8")
    data = json.loads(payload)
    signed = data.get("signedUrl")
    if not signed:
        raise ValueError(f"响应无 signedUrl: {data}")
    return signed


def classify_error(e: Exception) -> str:
    """错误原因分类（对应 06 记录表第四节）"""
    msg = str(e).lower()
    if "expired" in msg or "signature" in msg:
        return "签名URL过期"
    if isinstance(e, urllib.error.HTTPError):
        if e.code == 404:
            return "HTTP_404"
        if e.code == 403:
            return "HTTP_403"
        if 500 <= e.code < 600:
            return f"HTTP_{e.code}"
        return f"HTTP_{e.code}"
    if "timeout" in msg or "timed out" in msg:
        return "网络超时"
    if "connection" in msg or "urlopen" in msg:
        return "连接失败"
    if "文件大小为0" in str(e):
        return "文件大小为0"
    return f"其他:{type(e).__name__}"


def download_one(task: dict, library_dir: Path) -> dict:
    """下载单条任务，返回结果 dict"""
    result = {
        "sample_id": task["sample_id"],
        "category": task["origin"],
        "game_name": task["game_name"],
        "display_name": task["display_name"],
        "author": task["author"],
        "version": task["version"],
        "folder": task["folder"],
        "filename": task["filename"],
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    target_dir = library_dir / task["folder"]
    target_file = target_dir / task["filename"]

    # 已存在且 size>0 → 跳过
    if target_file.exists() and target_file.stat().st_size > 0:
        result.update(state="skipped", bytes=target_file.stat().st_size, error="")
        return result

    target_dir.mkdir(parents=True, exist_ok=True)
    try:
        signed = get_signed_url(task["gcm_url"])
        req = urllib.request.Request(signed, headers={"User-Agent": "python-requests/2.32.5"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            content = resp.read()
        if not content:
            raise ValueError("文件大小为0")
        target_file.write_bytes(content)
        result.update(state="success", bytes=len(content), error="")
    except Exception as e:
        result.update(state="failed", bytes=0, error=classify_error(e))
    return result


# ===== 主流程 =====
def load_done_results(result_path: Path) -> dict[str, dict]:
    """读取已有结果 jsonl，返回 sample_id -> 结果（用于 resume）"""
    done: dict[str, dict] = {}
    if not result_path.exists():
        return done
    for line in result_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
            if r.get("state") in ("success", "skipped"):
                done[r["sample_id"]] = r
        except json.JSONDecodeError:
            continue
    return done


def generate_report(tasks: list[dict], result_path: Path, output_path: Path) -> None:
    """按 06 记录表规则生成下载进度记录表（自动覆盖）"""
    # 读取全部结果历史（同一 sample_id 可能多次出现：失败重试）
    history: dict[str, list[dict]] = {}
    if result_path.exists():
        for line in result_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
                history.setdefault(r["sample_id"], []).append(r)
            except json.JSONDecodeError:
                continue

    STATE_ZH = {"success": "成功", "failed": "失败", "skipped": "已跳过"}

    # 逐条确定最终状态
    rows: list[dict] = []
    for t in tasks:
        sid = t["sample_id"]
        recs = history.get(sid, [])
        if recs:
            last = recs[-1]
            state = STATE_ZH.get(last.get("state", ""), "未开始")
            error = last.get("error", "") if state == "失败" else ""
            time = last.get("time", "")
            bytes_val = last.get("bytes", 0) or 0
            retries = sum(1 for r in recs if r.get("state") == "failed")
        else:
            state, error, time, bytes_val, retries = "未开始", "", "", 0, 0
        rows.append({
            "sample_id": sid,
            "category": t["origin"],
            "display_name": t["display_name"],
            "game_name": t["game_name"],
            "author": t["author"],
            "version": t["version"] or "-",
            "folder": t["folder"],
            "state": state,
            "error": error,
            "time": time,
            "bytes": bytes_val,
            "retries": retries,
        })

    # 统计
    total = len(rows)
    counts = {"成功": 0, "失败": 0, "已跳过": 0, "未开始": 0}
    for r in rows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    done_ok_fail = counts["成功"] + counts["失败"]
    success_rate = (counts["成功"] * 100 // done_ok_fail) if done_ok_fail else 0
    last_processed = next((r["sample_id"] for r in reversed(rows) if r["state"] != "未开始"), "")
    times = [r["time"] for r in rows if r["time"]]
    recent = max(times) if times else "-"

    # 按来源分项
    cat_stats: dict[str, dict] = {}
    for r in rows:
        c = r["category"]
        s = cat_stats.setdefault(c, {"total": 0, "成功": 0, "失败": 0, "已跳过": 0, "未开始": 0, "last": ""})
        s["total"] += 1
        s[r["state"]] += 1
        if r["state"] != "未开始":
            s["last"] = r["sample_id"]

    # 失败原因汇总
    fail_reasons: dict[str, int] = {}
    for r in rows:
        if r["state"] == "失败" and r["error"]:
            fail_reasons[r["error"]] = fail_reasons.get(r["error"], 0) + 1

    # 渲染 markdown
    L: list[str] = []
    L.append("# 下载进度记录")
    L.append("")
    L.append("> 自动生成，由 `批量下载_GCM渠道.py` 维护。规则见 `信息/06-批量下载记录表.md`。")
    L.append(f"> 最近更新: {recent}")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## 一、统计汇总区")
    L.append("")
    L.append("| 统计项 | 数值 |")
    L.append("|--------|------|")
    L.append(f"| 总数 | {total} |")
    L.append(f"| 成功 | {counts['成功']} |")
    L.append(f"| 失败 | {counts['失败']} |")
    L.append(f"| 已跳过 | {counts['已跳过']} |")
    L.append(f"| 未开始 | {counts['未开始']} |")
    L.append(f"| 当前进度 | {last_processed or '-'} |")
    L.append(f"| 成功率 | {success_rate}% |")
    L.append(f"| 最近更新 | {recent} |")
    L.append("")
    L.append("### 按来源分项进度")
    L.append("")
    L.append("| 游戏来源 | 总数 | 成功 | 失败 | 已跳过 | 未开始 | 当前进度 |")
    L.append("|----------|------|------|------|--------|--------|----------|")
    for cat in CATEGORY_ORDER:
        s = cat_stats.get(cat)
        if not s:
            continue
        L.append(f"| {cat} | {s['total']} | {s['成功']} | {s['失败']} | {s['已跳过']} | {s['未开始']} | {s['last'] or '-'} |")
    L.append(f"| **合计** | **{total}** | **{counts['成功']}** | **{counts['失败']}** | **{counts['已跳过']}** | **{counts['未开始']}** | **{last_processed or '-'}** |")
    L.append("")

    if fail_reasons:
        L.append("### 失败原因汇总")
        L.append("")
        L.append("| 失败原因 | 数量 |")
        L.append("|----------|------|")
        for reason, cnt in sorted(fail_reasons.items(), key=lambda x: -x[1]):
            L.append(f"| {reason} | {cnt} |")
        L.append("")

    L.append("---")
    L.append("")
    L.append("## 二、详细记录表")
    L.append("")
    for cat in CATEGORY_ORDER:
        cat_rows = [r for r in rows if r["category"] == cat]
        if not cat_rows:
            continue
        L.append(f"### {cat}（{len(cat_rows)} 条）")
        L.append("")
        L.append("| 序号 | 游戏来源 | 游戏中文名称 | 游戏英文名称 | 作者 | 版本 | 文件夹名称 | 下载状态 | 失败原因 | 下载时间 | 文件大小(MB) | 重试次数 | 备注 |")
        L.append("|------|----------|--------------|--------------|------|------|------------|----------|----------|----------|--------------|----------|------|")
        for r in cat_rows:
            size_mb = f"{r['bytes']/1024/1024:.2f}" if r["bytes"] else ""
            L.append(f"| {r['sample_id']} | {r['category']} | {r['display_name']} | {r['game_name']} | {r['author']} | {r['version']} | {r['folder']} | {r['state']} | {r['error']} | {r['time']} | {size_mb} | {r['retries']} |  |")
        L.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines := L), encoding="utf-8")
    print(f"记录表已生成: {output_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GCM 渠道批量下载器")
    parser.add_argument("--library-dir", default=str(DEFAULT_LIBRARY_DIR))
    parser.add_argument("--result", default=str(DEFAULT_RESULT_PATH))
    parser.add_argument("--category", default="all", help="只下某来源: gcm/xiaoxing/fling_main/fling_archive/other/ct_other/the_cheat_script")
    parser.add_argument("--workers", type=int, default=4, help="并发线程数(默认4)")
    parser.add_argument("--resume", action="store_true", help="跳过结果中已成功/已跳过的条目")
    parser.add_argument("--report-path", default=str(DEFAULT_REPORT_PATH), help="记录表输出路径(默认根目录)")
    parser.add_argument("--report-only", action="store_true", help="只生成记录表不下载")
    args = parser.parse_args(argv)

    library_dir = Path(args.library_dir)
    library_dir.mkdir(parents=True, exist_ok=True)
    result_path = Path(args.result)
    result_path.parent.mkdir(parents=True, exist_ok=True)

    tasks = load_all_tasks()

    # 只生成记录表，不下载
    if args.report_only:
        generate_report(tasks, result_path, Path(args.report_path))
        return 0

    if args.category != "all":
        tasks = [t for t in tasks if t["origin"] == args.category]
        if not tasks:
            print(f"[错误] 无匹配来源: {args.category}")
            return 1

    done = load_done_results(result_path) if args.resume else {}
    todo = [t for t in tasks if t["sample_id"] not in done]
    print(f"来源: {args.category} | 任务总数: {len(tasks)} | 已完成: {len(done)} | 待下载: {len(todo)} | 并发: {args.workers}")

    if not todo:
        print("无待下载任务，全部已完成。")
        generate_report(load_all_tasks(), result_path, Path(args.report_path))
        return 0

    stats = {"success": 0, "failed": 0, "skipped": 0}
    # resume 时把已完成的也计入统计
    for r in done.values():
        stats[r["state"]] = stats.get(r["state"], 0) + 1

    with open(result_path, "a", encoding="utf-8") as result_file:
        def handle(result: dict) -> None:
            with _result_lock:
                result_file.write(json.dumps(result, ensure_ascii=False) + "\n")
                result_file.flush()
                stats[result["state"]] = stats.get(result["state"], 0) + 1
                done_now = stats["success"] + stats["failed"] + stats["skipped"]
            msg = f"[{result['sample_id']}] {result['state']:8} {result['folder']}"
            if result.get("error"):
                msg += f" | {result['error']}"
            print(msg)

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(download_one, t, library_dir): t for t in todo}
            for fut in as_completed(futures):
                task = futures[fut]
                try:
                    handle(fut.result())
                except Exception as e:
                    handle({
                        "sample_id": task["sample_id"],
                        "category": task["origin"],
                        "game_name": task["game_name"],
                        "display_name": task["display_name"],
                        "author": task["author"],
                        "version": task["version"],
                        "folder": task["folder"],
                        "filename": task["filename"],
                        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "state": "failed",
                        "bytes": 0,
                        "error": f"其他:{type(e).__name__}",
                    })

    total_done = stats["success"] + stats["failed"] + stats["skipped"]
    print(f"\n===== 汇总 =====")
    print(f"已处理: {total_done}/{len(tasks)}")
    print(f"成功: {stats['success']} | 失败: {stats['failed']} | 跳过: {stats['skipped']}")
    if stats["success"] + stats["failed"]:
        rate = stats["success"] * 100 // (stats["success"] + stats["failed"])
        print(f"成功率: {rate}%")
    print(f"结果文件: {result_path}")
    print(f"下载目录: {library_dir}")
    if stats["failed"]:
        print(f"\n有 {stats['failed']} 条失败，可用 `python 批量下载_GCM渠道.py --resume` 重试。")
    # 下载结束生成进度记录表（全量视图，含未开始项）
    report_tasks = tasks if args.category == "all" else load_all_tasks()
    generate_report(report_tasks, result_path, Path(args.report_path))
    return 0 if stats["failed"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
