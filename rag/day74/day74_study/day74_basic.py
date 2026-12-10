# day74_basic.py
# [Basic] 도서관 이용정보 검색 미니 시스템

# 목표: RAG의 Retrieval 단계만 구현합니다. 실습의 교육센터 정책과 다른 주제입니다.
# 제공 문서: 도서관 개관시간(월~금 08:00~22:00), 열람실 좌석 예약(최대 3시간), 도서 대출(최대 5권).
# 요구사항:
# ① 문서 ID·제목·본문 구성
# ② 사용자 질문의 단어를 분리해 일치 단어 수로 정렬
# ③ 검색 결과와 문서 ID를 출력
# ④ 없는 질문은 검색 결과 없음 출력.

# 완료 기준: 질문을 바꾸면 검색 결과가 달라지고 없는 질문은 빈 결과로 처리됩니다.

import re
from dataclasses import dataclass

from util.print_util import pp


# 문서 클래스 정의
@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    text: str


# 문서 데이터 정의
records = [
    Document("L1", "개관시간", "도서관 개관시간 월요일 금요일 08:00 22:00"),
    Document("L2", "열람실", "열람실 좌석 예약 최대 3시간"),
    Document("L3", "도서대출", "도서 대출 최대 5권"),
]


# 토크나이징 함수 정의
def tokenize(text: str) -> list:
    return re.findall(r'[가-힣A-Za-z0-9]+', text.lower())


# 검색 함수
def retrieval(question, docs):
    q_words = set(tokenize(question))
    ranked = []

    for doc in docs:
        words = set(tokenize(doc.title + " " + doc.text))
        score = len(q_words & words)  # 교집합의 크기를 점수로 사용

        if score > 0:
            ranked.append((score, doc))

    ranked.sort(key=lambda pair: (-pair[0], pair[1].doc_id))

    return ranked

# 검색 결과를 LLM에 전달할 문서 컨텍스트 문자열로 변환하는 함수
def answer(question):
    ranked = retrieval(question, records)

    if not ranked:
        return "검색 결과 없음", []

    context = '\n'.join(
        f'[{doc.doc_id}] {doc.title}: {doc.text}'
        for score, doc in ranked
    )

    return context, [doc.doc_id for score, doc in ranked]


def main():
    questions = [
        '도서관 개관시간이 어떻게 되나요?',
        '열람실 좌석 예약은 어떻게 하나요?',
        '도서 대출은 몇 권까지 가능한가요?',
        '도서관에서 커피를 마실 수 있나요?'
    ]

    for q in questions:
        result, ids = answer(q)

        pp(f"질문: {q}")
        pp(f"답변: {result}")
        pp('[근거문서 출처]', ids)


if __name__ == "__main__":
    main()