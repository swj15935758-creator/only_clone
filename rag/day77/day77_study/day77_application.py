# day77_application.py
# 주제:Application 과제 | 공연장 FAQ 근거 기반 답변 평가

# 상황: 공연장 고객 FAQ에서 좌석·취소·입장 정책을 답변합니다.


import csv
import os
import re
from pathlib import Path

import chromadb
import fitz  # pdf 텍스트 추출
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from util.print_util import pp

# 요구사항
# 서로 다른 공연장 운영 문서 4개를 작성합니다.
# 6개의 평가 질문마다 expected_id와 expected_phrase를 기록합니다.
# 문서를 먼저 검색한 뒤, 해당 문서의 근거 문장만 골라 답변합니다.
# retrieval_ok, answer_ok, citation_ok를 각각 계산합니다.
# 결과를 output/application_eval.csv로 저장하고 각 지표 비율을 표시합니다.
# 의도적으로 검색 오류를 1건 포함해 검색 실패가 관찰되도록 합니다.

# 검증: 6개 행 출력, 검색 오류 1건 기록, 지표 분리

# 1.검색 2.근거문장만 답변 + 출처 3. 저장및 지표 비율 표시 4. 평가 5. 호출 x?
ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'output'
OUT.mkdir(exist_ok=True)
TOP_K = 3

DOCS = [
    {"id": "P01", "title": "좌석", "text": "좌석 변경은 공연 2일 전까지 가능합니다."},
    {"id": "P02", "title": "취소", "text": "취소 수수료는 공연 7일 전까지 0원입니다."},
    {"id": "P03", "title": "입장", "text": "입장은 공연 30분 전부터 가능합니다."},
    {"id": "P04", "title": "물품", "text": "객석 안에 음식물 반입은 금지됩니다."},
]

TESTS = [ # 평가 질문
    ("좌석 변경 가능 시점?", "좌석", "P01", "2일 전"),
    ("좌석 변경은 언제까지?", "좌석", "P01", "2일 전"),
    ("취소 수수료 무료 시점?", "취소", "P02", "7일 전"),
    ("입장 시작 시간?", "입장", "P03", "30분 전"),
    ("음식물 반입 가능 여부?", "음식물", "P04", "금지"),
    ("객석 음식물 규정?", "잘못된 검색어", "P04", "금지"),
]
TESTS_SET = [{
    'id': t[2],
    'title': t[1],
    'query': t[1],
    'question': t[0],
    'phrase': t[3],
} for t in TESTS]

INDEX = {"좌석": "P01", "취소": "P02", "입장": "P03", "음식물": "P04"}


# 질의 문자열의 키워드로 문서를 검색하고 근거 문서를 반환하는 함수
def retrieve(query, docs, index):
    ids = [doc_id for key, doc_id in index.items() if key in query]
    unique_ids = list(dict.fromkeys(ids)) # 중복 제거 하면서 등장 순서 유지
    return [doc for doc in docs if doc['id'] in unique_ids]


# 검색된 문서의 근거 문장과 [문서ID]로 답변을 생성하는 함수
def make_answer(docs):
    if not docs:
        return "근거를 찾을 수 없음"
    return " ".join(f"{doc['text']} [{doc['id']}]" for doc in docs)


def evaluate_one(item, docs, answer):
    expected_id = item['id']
    retrieval_ok = any(d['id'] == expected_id for d in docs) # or이랑 비슷 all 은 and 랑 비슷
    answer_ok = item['phrase'] in answer
    citation_ok = f'[{expected_id}]' in answer
    proxy_ok = all([retrieval_ok, answer_ok, citation_ok])
    return {
        'question': item['question'],
        'expected_id': expected_id,
        'retrieval_ok': int(retrieval_ok),
        'answer_ok': int(answer_ok),
        'citation_ok': int(citation_ok),
        'proxy_ok': int(proxy_ok),
        'answer': answer,
    }


# 고정 평가셋을 처리하고 CSV 결과를 반환하는 함수
def run_evaluation(tests_set, docs, index):
    rows = []
    for item in tests_set:
        found_docs = retrieve(item['query'], docs, index)
        answer = make_answer(found_docs)
        row = evaluate_one(item, found_docs, answer)
        rows.append(row)
        pp(f"질문: {item['question']}")
        pp(f"답변: {answer}")
        pp(f"검색: {row['retrieval_ok']}")
        pp(f"생성: {row['answer_ok']}")
        pp(f"출처: {row['citation_ok']}")
    return rows


# 평가 결가와 실패 유형을 CSV로 저장하는 함수
def save_results(rows):
    file = OUT / 'application_eval.csv'
    with file.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    n = len(rows)
    pp(f"검색 적중률: {sum(r['retrieval_ok'] for r in rows) / n:.1%}")
    pp(f"핵심 답변 포함률: {sum(r['answer_ok'] for r in rows) / n:.1%}")
    pp(f"출처 일치율: {sum(r['citation_ok'] for r in rows) / n:.1%}")
    pp(f"복합 대리지표: {sum(r['proxy_ok'] for r in rows) / n:.1%}")
    pp(f"CSV 저장: {file}")


def main():
    rows = run_evaluation(TESTS_SET, DOCS, INDEX)
    save_results(rows)


if __name__ == '__main__':
    main()