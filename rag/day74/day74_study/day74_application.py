# day74_application.py
# [Application] 사내 IT 헬프데스크 근거 응답

# 목표: 검색 문서를 답변에 연결하고, 근거가 없으면 답변을 보류합니다.
# 제공 문서: 비밀번호 초기화(셀프서비스 포털), VPN 접속(보안팀 승인), 장비 수리(헬프데스크 접수).
# 요구사항:
# ① 질문 3개 처리
# ② 관련 원문을 답변의 문장으로 사용
# ③ [문서 ID] 표시
# ④ 답이 없는 질문에 '자료 없음' 출력
# ⑤ 일반 추정 답변을 강제로 생성하지 않기.
# 완료 기준: 근거 문서의 문장이 수정되면 결과 문장도 수정됩니다.

import os
import re
from dataclasses import dataclass

from dotenv import load_dotenv
from openai import OpenAI

from util.print_util import pp

load_dotenv()


@dataclass(frozen=True)
class Document:
    doc_id: str  # 문서 ID
    title: str  # 문서 제목
    text: str  # 문서 내용


knowledge = [
    Document("H1", "비밀번호 초기화", "비밀번호 초기화는 셀프서비스 포털에서 합니다."),
    Document("H2", "VPN 접속", "VPN 접속은 보안팀 승인이 필요합니다."),
    Document("H3", "장비 수리", "장비 수리는 헬프데스크에 접수합니다."),
]


# 1단계 토크나이저 함수
def tokenize(text):
    return re.findall(r'[가-힣A-Za-z0-9]+', text.lower())


# 2단계 문서 검색 함수
def retrieve(question, knowledge):
    q_words = set(tokenize(question))
    ranked = []

    for doc in knowledge:
        words = set(tokenize(doc.title + " " + doc.text))
        score = len(q_words & words)  # 교집합의 크기를 유사도로 사용

        if score > 0:
            ranked.append((score, doc))

    ranked.sort(key=lambda pair: (-pair[0], pair[1].doc_id))

    return ranked


# 3단계 검색 결과를 LLM에 전달할 문서 컨텍스트 문자열 조인
def context_join(ranked):
    return '\n'.join(
        f'[{doc.doc_id}] {doc.title}: {doc.text}'
        for score, doc in ranked
    )


# 4단계 LLM 응답 생성 함수
def call_llm(question, context=None):
    client = OpenAI()
    system = '너는 사내 IT 헬프데스크 근무자야.\n'

    if context is not None:
        system += (
            "아래 [참고문서]만 근거로 답변해.\n"
            "관련 문서의 원문을 그대로 답변에 사용해.\n"
            "답변에 [문서 ID]를 표시해.\n"
            "답이 없는 질문에는 '자료 없음'을 출력해.\n"
            "일반적인 지식이나 추정으로 답변하지 마.\n"
            f'[참고문서]\n{context}'
        )

    response = client.responses.create(
        model=os.getenv('OPENAI_CHAT_MODEL', 'gpt-4.1-mini'),  # 모델 이름
        instructions=system,  # 시스템 프롬프트
        input=question  # 사용자 질문
    )

    return response.output_text


def answer_rag(question):
    ranked = retrieve(question, knowledge)

    if not ranked:
        return "자료 없음", []

    context = context_join(ranked)
    generated = call_llm(question, context)

    return generated, [doc.doc_id for score, doc in ranked]


def main():
    questions = [
        "VPN 접속 승인은 어디서 받아?",
        "장비 수리 어디에서 접수 받아?",
        "사내 와이파이 사용 방법은 무엇인가요?"
    ]

    for q in questions:
        pp(['질문', q])
        answer, ids = answer_rag(q)
        pp(f'[응답] {answer}')
        pp(f'[id] {ids}')


if __name__ == '__main__':
    main()