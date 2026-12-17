# day78_application.py
# 행사 데이터 ID 기반 증분 변경 목록

import json
from pathlib import Path

from util.print_util import pp, up

ROOT = Path(__file__).resolve().parent

# ID 기반 사전 로딩 함수
def load_map(filename):
    path = ROOT / 'data' / filename
    rows = json.loads(path.read_text(encoding='utf-8'))
    if len(rows) != len({row['id'] for row in rows}):
        raise ValueError('행사 ID 중복')
    return {row['id']: row for row in rows}

# 구ID / 신ID 비교 함수
def compare(old, new):
    old_ids, new_ids = set(old), set(new)
    added = sorted(new_ids - old_ids) # 새로 추가된 ID
    removed = sorted(old_ids - new_ids) # 삭제된 ID
    updated = sorted(i for i in old_ids&new_ids if old[i] != new[i]) # 내용이 변경된 같은 ID
    return {
        'added': [new[i] for i in added],
        'updated': [{'before': old[i], 'after': new[i]} for i in updated],
        'removed': [old[i] for i in removed],
        'counts': {
            'added': len(added),
            'updated': len(updated),
            'removed': len(removed)
        }
    }


def main():

    old = load_map('events_previous.json')
    new = load_map('events_current.json')
    report = compare(old, new)

    output = ROOT / 'output' / 'event_changes.json'
    output.parent.mkdir(exist_ok=True)

    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    pp(report['counts'])
    pp(f'저장 완료: {output.name}')


if __name__ == '__main__':
    main()

