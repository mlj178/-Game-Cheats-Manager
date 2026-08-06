"""Final verification: check default author for each origin."""
import json

db_path = r'C:\Users\17242\AppData\Roaming\GCM Settings\db'

# Check each JSON file for author field presence
for fname in ['gcm_trainers.json', 'fling_main.json', 'fling_archive.json', 'xiaoxing.json', 'cheat_table.json']:
    with open(f'{db_path}\\{fname}', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    has_author = sum(1 for e in data if e.get('author'))
    has_custom_name = sum(1 for e in data if e.get('custom_name'))
    has_custom_name_zh = sum(1 for e in data if e.get('custom_name_zh'))
    
    # Get origins
    origins = set(e.get('origin', '') for e in data)
    
    print(f'{fname}:')
    print(f'  Total: {len(data)}, with author: {has_author}, with custom_name: {has_custom_name}, with custom_name_zh: {has_custom_name_zh}')
    print(f'  Origins: {origins}')
    
    # Check if fling entries have author
    if 'fling' in fname.lower():
        fling_with_author = [e for e in data if e.get('author')]
        if fling_with_author:
            print(f'  Fling entries WITH author: {len(fling_with_author)}')
            for e in fling_with_author[:2]:
                print(f'    {e["game_name"]}: author={e["author"]}')
        else:
            print(f'  No fling entries have author field -> default "风灵"')
    print()

# Also check: the Ancestors Legacy entry - is it in fling_main?
print('=== Searching for Ancestors Legacy in all files ===')
for fname in ['gcm_trainers.json', 'fling_main.json', 'fling_archive.json', 'xiaoxing.json', 'cheat_table.json']:
    with open(f'{db_path}\\{fname}', 'r', encoding='utf-8') as f:
        data = json.load(f)
    for e in data:
        if 'Ancestors Legacy' in e.get('game_name', ''):
            print(f'  Found in {fname}: {json.dumps(e, ensure_ascii=False)}')

# Check GTA Vice City
print('\n=== Searching for GTA Vice City in all files ===')
for fname in ['gcm_trainers.json', 'fling_main.json', 'fling_archive.json', 'xiaoxing.json', 'cheat_table.json']:
    with open(f'{db_path}\\{fname}', 'r', encoding='utf-8') as f:
        data = json.load(f)
    for e in data:
        if 'Vice City' in e.get('game_name', ''):
            print(f'  Found in {fname}: {json.dumps(e, ensure_ascii=False)}')
