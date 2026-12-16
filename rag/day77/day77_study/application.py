# day77_application.py
# 공연장 FAQ 검색 및 생성 평가

import csv
from pathlib import Path

from util.print_util import pp

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output'
OUT.mkdir(exist_ok=True)

DOCS = [
    {"id": "P01", "title": "좌석", "text": "좌석 변경은 공연 2일 전까지 가능합니다."},
    {"id": "P02", "title": "취소", "text": "취소 수수료는 공연 7일 전까지 0원입니다."},
    {"id": "P03", "title": "입장", "text": "입장은 공연 30분 전부터 가능합니다."},
    {"id": "P04", "title": "물품", "text": "객석 안에 음식물 반입은 금지됩니다."},
]

TESTS = [
    ("좌석 변경 가능 시점?", "좌석", "P01", "2일 전"),
    ("좌석 변경은 언제까지?", "좌석", "P01", "2일 전"),
    ("취소 수수료 무료 시점?", "취소", "P02", "7일 전"),
    ("입장 시작 시간?", "입장", "P03", "30분 전"),
    ("음식물 반입 가능 여부?", "음식물", "P04", "금지"),
    ("객석 음식물 규정?", "잘못된 검색어", "P04", "금지"),
]

INDEX = {"좌석": "P01", "취소": "P02", "입장": "P03", "음식물": "P04"}

# 검색어와 매핑되는 문서만 반환하는 Retriever
def retrieve(query):
    doc_id = INDEX.get(query)
    return [doc for doc in DOCS if doc['id']==doc_id]

# 정답 문구를 참조하는 오라클 기준선 함수
def generate(docs, phrase):
    for doc in docs:
        if phrase in doc['text']:
            return f"{doc['text']} [{doc['id']}]"
    return '찾을 수 없음'


def main():

    rows = []

    for question, query, expected_id, phrase in TESTS:
        docs = retrieve(query)
        answer = generate(docs, phrase)
        retrieval_ok = any(doc['id'] == expected_id for doc in docs)
        answer_ok = phrase in answer
        citation_ok = f"[{expected_id}]" in answer
        rows.append({
            'question': question,
            'retrieval_ok': int(retrieval_ok),
            'answer_ok': int(answer_ok),
            'citation_ok': int(citation_ok),
            'answer': answer
        })

    with (OUT / 'application_eval.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    for name in ('retrieval_ok', 'answer_ok', 'citation_ok'):
        pp(f'{name}: {sum(row[name] for row in rows) / len(rows):.1%}')

    for row in rows:
        pp(row)


if __name__ == '__main__':
    main()