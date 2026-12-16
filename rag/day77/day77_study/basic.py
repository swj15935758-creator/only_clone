# day77_basic.py
# 도서관 규정 근거 기반 FAQ

from util.print_util import pp, up

DOCS = [
    {"id": "L01", "title": "대출 안내", "text": "한 사람당 5권까지 14일간 대출할 수 있습니다."},
    {"id": "L02", "title": "연체 안내", "text": "연체하면 연체 일수만큼 대출이 정지됩니다."},
    {"id": "L03", "title": "반납 안내", "text": "외부 반납함은 24시간 이용할 수 있습니다."},
]

KEYS = {"대출": "L01", "연체": "L02", "반납": "L03"}

# 질문에 들어간 규정 키워드를 인덱스에서 찾아 문서들을 반환하는 함수
def search(question):
    doc_ids = [doc_id for key, doc_id in KEYS.items() if key in question]
    return [doc for doc in DOCS if doc['id'] in doc_ids]

# 근거가 없는 질문은 거절하고 찾은 문서의 내용과 ID만 출력하는 함수
def answer(question):
    docs = search(question)
    if not docs:
        return '찾을 수 없음'
    doc = docs[0]
    context = f"[{doc['id']}] {doc['title']}: {doc['text']}"
    pp(f'컨텍스트: {context}')
    return f"{doc['text']} [{doc['id']}]"

if __name__ == '__main__':
    questions = [
        '대출 기준은?',
        '연체되면?',
        '반납함 이용 시간은?',
        '주차 요금은?'
    ]
    for question in questions:
        pp(f'질문: {question} / 답변: {answer(question)}')