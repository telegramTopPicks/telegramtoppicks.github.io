"""From repo root: python3 _intake/merge.py telegram-ko-599-categories.txt combot-korean-groups-602-links.txt"""
import json, re, sys
from pathlib import Path
from collections import Counter

def merge(directory, combot, live):
    records = {}
    counts = Counter()
    for src, path in [('directory', directory), ('combot', combot)]:
        kind = 'group' if src == 'combot' else None
        category = None
        for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if not line:
                continue
            if src == 'directory' and 't.me/' not in line:
                if m := re.fullmatch(r'\d+\. (.+?) · [\d,]+개', line):
                    category, kind = m[1], None
                if m := re.fullmatch(r'\[(채널|그룹) \d+개\]', line):
                    kind = 'group' if m[1]=='그룹' else 'channel'
                continue
            name, _, url = line.rpartition(' | ')
            m = re.fullmatch(r'https://t\.me/([a-zA-Z0-9_]{1,32})/?', url)
            if not m or not kind or (src=='directory' and not (name and category)):
                raise ValueError('Invalid input: '+line)
            key = m[1].lower()
            counts[src] += 1
            item = records.setdefault(key, dict(id=key,kind=kind,sources=[]))
            if item['kind'] != kind:
                item['kind'] = 'conflict'
            if category:
                item.update(category=category)
            if src not in item['sources']:
                item['sources'].append(src)
    existing = {x['id'].lower() for x in live}
    pending = [v for k,v in sorted(records.items()) if k not in existing]
    return dict(inputs=dict(counts),duplicates=sum(counts.values())-len(records),
                registered=len(records)-len(pending),pending=len(pending),
                types=dict(Counter(v['kind'] for v in pending)), candidates=pending)

if __name__ == '__main__':
    data = merge(*sys.argv[1:],json.loads(Path('_data/channels.json').read_text()))
    if data['inputs'] != {'directory':599,'combot':602}:
        raise ValueError(data['inputs'])
    Path('_intake/pending.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',', ':'))+'\n')
    print({k:v for k,v in data.items() if k!='candidates'})
