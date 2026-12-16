# day77_challenge.py
# 스마트팜 매뉴얼 근거 검증 및 실패 유형 보고서

import csv
from pathlib import Path

from util.print_util import pp

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output'
OUT.mkdir(exist_ok=True)

DOCS = [
    {"id": "S01", "text": "온도센서는 매주 월요일 점검한다."},
    {"id": "S02", "text": "습도센서 오차가 5%를 넘으면 재교정한다."},
    {"id": "S03", "text": "관수 펌프는 매월 필터를 청소한다."},
    {"id": "S04", "text": "조도센서 표면은 마른 천으로 닦는다."},
    {"id": "S05", "text": "환기팬 이상 소음은 관리자에게 보고한다."},
]

INDEX = {"온도": "S01", "습도": "S02", "펌프": "S03", "조도": "S04", "팬": "S05"}

# mode: none=정상, bad_search=검색 실패, bad_answer=생성 실패,
# bad_citation=출처 실패. 장애 주입을 통해 분류기를 재현 가능하게 검증.
TESTS = [
    ("온도센서 점검 요일?", "온도", "S01", "월요일", "none"),
    ("습도센서 재교정 조건?", "습도", "S02", "5%", "none"),
    ("관수 펌프 필터 청소 시점?", "펌프", "S03", "매월", "none"),
    ("조도센서 세척 방법?", "조도", "S04", "마른 천", "none"),
    ("환기팬 이상 시 조치?", "팬", "S05", "관리자", "none"),
    ("온도센서 점검일 재확인?", "온도", "S01", "월요일", "bad_search"),
    ("습도센서 오차 기준 재확인?", "습도", "S02", "5%", "bad_answer"),
    ("환기팬 이상 소음 재확인?", "팬", "S05", "관리자", "bad_citation"),
]

# 검색 함수
def retrieve(query, mode):
    if mode == 'bad_search':
        return []
    doc_id = INDEX.get(query)
    return [doc for doc in DOCS if doc['id']==doc_id]

# 생성 함수
def generate(docs, mode):
    if not docs:
        return '찾을 수 없음'
    doc = docs[0]
    if mode == 'bad_answer':
        return f"해당 기준을 확인하지 못했습니다. [{doc['id']}]"
    if mode == 'bad_citation':
        return f"{doc['text']} [S99]" # S99 : 출처가 없을때 ID로 가정
    return f"{doc['text']} [{doc['id']}]"

# 분류 함수
def classify(retrieval_ok, answer_ok, citation_ok):
    if not retrieval_ok:
        return '검색실패'
    if not answer_ok:
        return '생성실패'
    if not citation_ok:
        return '출처실패'
    return '정상'


def main():

    rows = []

    for question, query, expected_id, phrase, mode in TESTS:
        docs = retrieve(query, mode)
        answer = generate(docs, mode)
        retrieval_ok = any(d['id']==expected_id for d in docs)
        answer_ok = phrase in answer
        citation_ok = f"[{expected_id}]" in answer
        rows.append({
            'question': question,
            'answer': answer,
            'retrieval_ok': int(retrieval_ok),
            'answer_ok': int(answer_ok),
            'citation_ok': int(citation_ok),
            'failure_type': classify(retrieval_ok, answer_ok, citation_ok)
        })

    file = OUT / 'challenge_eval.csv' 

    with file.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    labels = ('정상', '검색실패', '생성실패', '출처실패')

    lines = ['스마트팜 매뉴얼 RAG 장애 유형 분석', '='*35]

    for label in labels:
        lines.append(f"{label}: {sum(r['failure_type']==label for r in rows)}건")

    lines.extend([
        '',
        '평가 한계:',
        '문자열 포함 여부는 의미적 충실도를 검증하지 못함',
        '실제 운영에서는 주장-증거 검토와 사람 검증이 필요함',
        '없은 고장 원인을 임의로 생성하지 않도록 별도 확인 필요함'
    ])

    (OUT / 'challenge_summary.txt').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8'
    )

    pp(f'결과 저장: {file}')


if __name__ == '__main__':
    main()
