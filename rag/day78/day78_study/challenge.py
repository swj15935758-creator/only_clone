# day78_challenge.py
# 접근 제어가 있는 공공시설 근거 응답

import json
import re
from pathlib import Path

from util.print_util import pp, up

ROOT = Path(__file__).resolve().parent

# public 행 로딩 함수
def load_public():
    path = ROOT / 'data' / 'facility_docs.json'
    rows = json.loads(path.read_text(encoding='utf-8'))
    return [row for row in rows if row.get('access')=='public']

# 정규표현식으로 한글, 숫자 토큰 추출 후 겹치는 토큰 수 계산하는 함수
def retriever(question, docs, k=2):
    words = set(re.findall(r'[가-힣A-Za-z0-9]+', question))
    if not words:
        return []
    scored = []
    for doc in docs:
        doc_words = set(re.findall(r'[가-힣A-Za-z0-9]+', doc['text']))
        score = len(words & doc_words)
        if score:
            scored.append((score, doc))
    scored.sort(key=lambda item: (-item[0], item[1]['id']))
    return [doc for _, doc in scored[:k]]

# 검색 전략을 주입받아 근거 없는 응답을 방지하는 함수
def answer(question, search_function):
    found = search_function(question)
    if not found:
        return {
            'question': question,
            'answer': '확인 가능한 근거 없음',
            'citations': []
        }
    return {
        'question': question,
        'answer': found[0]['text'],
        'citations': [{'id': d['id'], 'source': d['source']} for d in found]
    }


def main():

    public = load_public()

    questions = [
        '수영장은 매주 월요일 휴관하나요?',
        '주차장은 무료인가요?',
        '비밀번호는 무엇인가요?',
        ''
    ]

    report = [answer(q, lambda text: retriever(text, public)) for q in questions]

    output = ROOT / 'output' / 'facility_report.json'
    output.parent.mkdir(exist_ok=True)

    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    for result in report:
        pp(result)

    pp('공개 문서만 검색했고, 비공개 문서는 검색 대상에서 제외함')


if __name__ == '__main__':
    main()
