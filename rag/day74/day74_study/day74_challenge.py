# day74_challenge.py
# 주제:[Challenge] 여행 안내 정보 출처 검증
# 목표: 질문-문서 간의 근거를 검증하는 간단한 평가 루틴을 구현합니다.
# 제공 문서: 기차 출발 플랫폼(3번), 수하물 보관(안내데스크), 셔틀버스 간격(20분).

# 요구사항:
# ① 질문과 기대 문서 ID 4쌍 생성(미등록 질문 1개 포함)
# ② 검색 후 1위 결과 비교
# ③ 정확/오류 건수 출력
# ④ 근거 없음은 미등록 질문에서만 정답 처리
# ⑤ 잘못된 답변이 발생할 수 있는 원인을 설명.

# 완료 기준: 전체 테스트 수와 각 결과를 재현할 수 있습니다.

import re
from dataclasses import dataclass

from util.print_util import pp


@dataclass
class Document:
    doc_id: str
    title: str
    text: str


documents = [
    ("T1", "기차 플랫폼", "기차 출발 플랫폼은 3번입니다."),
    ("T2", "수하물 보관", "수하물 보관은 안내데스크에서 신청합니다."),
    ("T3", "셔틀버스 간격", "셔틀버스 운행 간격은 20분입니다."),
]

DOCS = [Document(*doc) for doc in documents]


# 토큰화 함수
def tokenize(text):
    return re.findall(r'[가-힣A-Za-z0-9]+', text.lower())


tests = [
    ("기차 출발 플랫폼은 어디에 있어요?", "T1"),
    ("수하물 보관은 어디서 신청해요?", "T2"),
    ("셔틀버스 간격은 몇 분이에요?", "T3"),
    ("오늘 식사 메뉴가 뭐예요?", None),
]


# 문서 단어로 문장 유사도 점수 구하는 함수
def similart_score(question, docs):
    q_word = set(tokenize(question))
    ranked = []

    for doc in docs:
        word = set(tokenize(doc.title + " " + doc.text))
        score = len(q_word & word)

        if score > 0:
            ranked.append((score, doc))

    ranked.sort(key=lambda pair: (-pair[0], pair[1].doc_id))

    return ranked


# 문자열로 만드는 함수
def make_str_list(question):
    ranked = similart_score(question, DOCS)

    if not ranked:
        return '결과 없음', []

    context = '\n'.join(
        f'[{doc.doc_id}] {doc.title}: {doc.text}'
        for score, doc in ranked
    )

    return context, [doc.doc_id for score, doc in ranked]


def main():
    correct_count = 0
    incorrect_count = 0

    for question, expected_id in tests:
        context, ids = make_str_list(question)

        if ids:
            result_id = ids[0]
        else:
            result_id = None

        pp('[질문]', question)
        pp('[검색 결과]', context)
        pp('[기대 문서 ID]', expected_id)
        pp('[검색 1위 문서 ID]', result_id)

        if result_id == expected_id:
            correct_count += 1
            pp('[평가 결과]', '정확')
        else:
            incorrect_count += 1
            pp('[평가 결과]', '오류')

    pp('[전체 테스트 수]', len(tests))
    pp('[정확 건수]', correct_count)
    pp('[오류 건수]', incorrect_count)
    pp('[정확도]', correct_count / len(tests) * 100)

    pp('[오류 발생 원인]',
       '단어의 일치 개수만 비교하기 때문에 동의어, 오타, 조사 차이 등을 '
       '인식하지 못하고 관련 없는 문서가 검색될 수 있습니다.')


if __name__ == '__main__':
    main()