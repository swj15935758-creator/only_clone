# day79_challenge.py
# 기술면접 가이드 : 입력 검증과 모델 교체를 지원하는 파이프라인

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

from util.print_util import pp


def validate(record):
    keys = ('role', 'skill', 'difficulty')
    data = {key: str(record.get(key, '')).strip() for key in keys}
    if not all(data.values()):
        raise ValueError('필수 입력값이 비어 있음')
    if data['difficulty'] not in {'기초', '실무', '심화'}:
        raise ValueError('난이도는 기초/실무/심화 중 하나여야 함')
    return data


def build_guide_chain(model):
    prompt = ChatPromptTemplate.from_messages([
        ('system', '기술면접 질문을 하나 만들고 확인 기준을 설명합니다.'),
        ('human', '직무: {role}\n기술: {skill}\n난이도: {difficulty}')
    ])
    return RunnableLambda(validate) | prompt | model | StrOutputParser()


def main():

    load_dotenv()

    from langchain_openai import ChatOpenAI

    model = ChatOpenAI(
        model = os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'),
        temperature = 0
    )

    chain = build_guide_chain(model)

    examples = [
        {'role': '백엔드', 'skill': 'REST API', 'difficulty': '기초'},
        {'role': '데이터 분석', 'skill': 'SQL', 'difficulty': '실무'},
        {'role': 'ML 엔지니어', 'skill': 'ML', 'difficulty': '심화'},
        {'role': '백엔드', 'skill': '캐시', 'difficulty': '매우높음'}
    ]

    for item in examples:
        try:
            result = chain.invoke(item)
            pp({'input': item, 'answer': result})
        except ValueError as exc:
            pp('검증 오류: ', exc)


if __name__ == '__main__':
    main()

