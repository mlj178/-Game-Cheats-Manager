import json
from pathlib import Path

db_dir = Path(r"C:\Users\17242\AppData\Roaming\GCM Settings\db")

# 统计各文件
files = {
    "gcm_trainers.json": "GCM原创 + 社区收编",
    "fling_main.json": "风灵月影(主)",
    "fling_archive.json": "风灵月影(归档)",
    "xiaoxing.json": "小幸",
    "cheat_table.json": "CT表"
}

print("=" * 60)
print("本地 db 文件统计")
print("=" * 60)

total = 0
for filename, desc in files.items():
    filepath = db_dir / filename
    if filepath.exists():
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            count = len(data)
            total += count
            print(f"{filename}: {count} 条 ({desc})")
    else:
        print(f"{filename}: 文件不存在")

print(f"\n总计: {total} 条")

# 详细分析 gcm_trainers.json 的 origin 分布
print("\n" + "=" * 60)
print("gcm_trainers.json 按 origin 分类")
print("=" * 60)

gcm_file = db_dir / "gcm_trainers.json"
with open(gcm_file, 'r', encoding='utf-8') as f:
    gcm_data = json.load(f)

origin_count = {}
for item in gcm_data:
    origin = item.get('origin', 'unknown')
    origin_count[origin] = origin_count.get(origin, 0) + 1

for origin, count in sorted(origin_count.items()):
    print(f"origin={origin}: {count} 条")
