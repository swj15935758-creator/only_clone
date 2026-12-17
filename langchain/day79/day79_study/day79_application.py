# day79_application.py
# 주제:Application: 도서관 도서 안내 메시지 체인
# 목표: 도서관의 도서별 안내 메시지를 만드는 애플리케이션에서 전처리와 체인을 조합합니다.


import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI
from openai import OpenAI

from util.print_util import pp

# 조건
# book, section, status 데이터를 입력으로 받습니다.
# RunnableLambda로 세 값의 앞뒤 공백을 제거하고 필수 값이 비면 ValueError를 발생시킵니다.
# ChatPromptTemplate으로 서가 위치와 대출상태 안내 형식을 정의합니다.
# AIMessage를 반환하는 모의 모델과 StrOutputParser를 연결합니다.
# 정상 입력 2건과 빈 책 제목 1건을 실행하며 오류를 안전하게 표시합니다.
# 실제 API 응답과 모의 응답의 차이를 README 또는 코드 주석으로 설명합니다.

# 완료 기준: 파이프라인 순서가 전처리 → Prompt → Model → Parser인 것을 확인합니다.

data = [
    {
    "book":"  해~리포터  ",
    "section": "  시사  ",
    "status" : "  대출가능  ",
    },
    {
    "book":"나만이 없는 거리에",
    "section": "현대, 판타지 소설",
    "status" : "대출불가",
    },
    {
    "book":"   ",
    "section": "판타지",
    "status" : "존재하지 않는 책입니다 이책을 보셨다면 당장 사서에게 이사실을 알리세요.",
    },
]

def normalize(data):
    normalized = {
        'book': data['book'].strip(),
        'section': data['section'].strip(),
        'status' : data['status'].strip()
    }

    for key, value in normalized.items():
        if not value:
            raise ValueError(f'{key} 값이 비어 있습니다.')

    return normalized

# 실제 API 모델은 프롬프트를 기반으로 응답을 생성하지만 모의 모델은 정해진 조건에 따라 응답을 반환합니다.
def fake_model(prompt_value):
    message = prompt_value.to_messages()[1].content
    if '대출가능' in message:
        answer = '대출이 가능합니다.'
    elif '대출불가' in message:
        answer = '대출이 불가합니다.'
    else:
        answer = '없는 도서 입니다'
    return AIMessage(content=f'{message}\n안내: {answer}')


def run_library():
    parser = StrOutputParser()
    prompt = ChatPromptTemplate.from_messages([
        ('system', '넌 도서관 안내 도우미야'),
        ('human','책: {book}이고, 분야 :{section}, 대출상태:{status}')
    ])

    model = RunnableLambda(fake_model)

    library_chain = prompt | model | parser
    normalized_chain = RunnableLambda(normalize) | library_chain

    for item in data:
        try:
            result = normalized_chain.invoke(item)
            pp('모의 응답:', result)
            pp('반환 자료형:', type(result).__name__)
            pp('문자열 여부:', isinstance(result, str))
        except ValueError as exc:
            pp('입력 오류:', exc)


if __name__ == '__main__':
    run_library()