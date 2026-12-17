# day78_basic.py
# 도서관 CSV, JSON 통합 검색

import csv
import json
from pathlib import Path

from util.print_util import pp, up

ROOT = Path(__file__).resolve().parent

# 외부 문서 로딩 함수
def load_library():

    csv_path = ROOT / 'data' / 'library_rules.csv'
    json_path = ROOT / 'data' / 'library_notice.json'

    with csv_path.open(encoding='utf-8-sig', newline='') as file:
        rules = list(csv.DictReader(file))

    with json_path.open(encoding='utf-8') as file:
        notices = json.load(file)

    for item in rules:
        item['source'] = csv_path.name

    for item in notices:
        item['source'] = json_path.name

    return rules + notices

# 검색어가 제목 또는 본문에 등장하는 문서를 찾는 함수
def search(rows, keyword):
    return [row for row in rows if keyword in row['title'] + ' ' + row['content']]


def main():

    rows = load_library()

    for keyword in ['반납', '예약', '주차']:
        found = search(rows, keyword)
        pp(f'검색어: {keyword}')
        if not found:
            pp('자료 없음')
        for row in found:
            pp(f"{row['title']} | 출처: {row['source']}")

if __name__ == '__main__':
    main()
