# day79_challenge.py
# 주제:기
# 목표: 면접 주제별 질문 가이드를 만드는 재사용 가능한 체인 빌더를 작성합니다.

# 조건
# 함수 build_guide_chain(model)이 ChatPromptTemplate, model, StrOutputParser를 연결해 반환합니다.
# 입력은 role, skill, difficulty이며, difficulty는 기초/실무/심화 중 하나만 허용합니다.
# RunnableLambda로 입력 유효성을 검사하고 공백을 정리합니다.
# 적어도 3개 입력 사례를 처리하고 문자열 결과를 얻습니다.
# 잘못된 난이도 입력을 보내 ValueError를 확인합니다.
# --real 플래그가 제공되면 .env의 OPENAI_API_KEY로 ChatOpenAI를 사용하며 기본 모드는 모의 실행입니다.
# 실제 모드 실행에는 유효한 API 키와 비용이 발생할 수 있음을 안내합니다.

# 완료 기준: 모델 교체가 다른 컴포넌트의 수정 없이 가능합니다.

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

from util.print_util import pp

# 조건
# build_guide_chain(model)이 ChatPromptTemplate, model, StrOutputParser를 연결해 반환합니다.
# 입력은 role, skill, difficulty이며, difficulty는 기초/실무/심화 중 하나만 허용합니다.
# RunnableLambda로 입력 유효성을 검사하고 공백을 정리합니다.
# 적어도 3개 입력 사례를 처리하고 문자열 결과를 얻습니다.
# 잘못된 난이도 입력을 보내 ValueError를 확인합니다.
# --real 플래그가 제공되면 .env의 OPENAI_API_KEY로 ChatOpenAI를 사용하며 기본 모드는 모의 실행입니다.
# 실제 모드 실행에는 유효한 API 키와 비용이 발생할 수 있음을 안내합니다.

# 완료 기준: 모델 교체가 다른 컴포넌트의 수정 없이 가능합니다.

data = [
    {
        'role': '  AI 개발자  ',
        'skill': '  Python  ',
        'difficulty': '  기초  '
    },
    {
        'role': '데이터 엔지니어',
        'skill': 'SQL',
        'difficulty': '실무'
    },
    {
        'role': 'AI 개발자',
        'skill': 'LangChain',
        'difficulty': '심화'
    },
    {
        'role': '백엔드 개발자',
        'skill': 'FastAPI',
        'difficulty': '최상급'
    }
]


def normalize(data):
    normalized = {
        'role': data.get('role', '').strip(),
        'skill': data.get('skill', '').strip(),
        'difficulty': data.get('difficulty', '').strip()
    }

    for key, value in normalized.items():
        if not value:
            raise ValueError(f'{key} 값이 비어 있습니다.')

    if normalized['difficulty'] not in ('기초', '실무', '심화'):
        raise ValueError('난이도는 기초/실무/심화 중 하나만 가능합니다.')

    return normalized


# 실제 모델은 API를 통해 답변을 생성하고 모의 모델은 정해진 조건에 따라 답변을 반환합니다.
def fake_model(prompt_value):
    message = prompt_value.to_messages()[1].content

    if '난이도: 기초' in message:
        answer = '해당 기술의 기본 개념과 사용 목적을 설명하세요.'
    elif '난이도: 실무' in message:
        answer = '해당 기술을 실무에 적용한 사례와 문제 해결 방법을 설명하세요.'
    elif '난이도: 심화' in message:
        answer = '해당 기술의 내부 동작 원리와 성능 최적화 방법을 설명하세요.'
    else:
        raise ValueError('잘못된 난이도입니다.')

    return AIMessage(content=f'{message}\n면접 질문: {answer}')


def build_guide_chain(model):
    parser = StrOutputParser()

    prompt = ChatPromptTemplate.from_messages([
        ('system', '넌 기술 면접 질문을 작성하는 면접관이야.'),
        ('human', '직무: {role}\n기술: {skill}\n난이도: {difficulty}')
    ])

    guide_chain = prompt | model | parser

    normalized_chain = RunnableLambda(normalize) | guide_chain

    return normalized_chain


def build_model(real=False):
    if real:
        load_dotenv(Path(__file__).resolve().parent / '.env')

        if not os.getenv('OPENAI_API_KEY'):
            raise ValueError('OPENAI_API_KEY가 설정되지 않았습니다.')

        pp('실제 API 모드: 유효한 API 키가 필요하며 비용이 발생할 수 있습니다.')

        model = ChatOpenAI(
            model=os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'),
            temperature=0,
            max_retries=2,
            timeout=30
        )
    else:
        pp('모의 실행 모드: 실제 API를 호출하지 않습니다.')
        model = RunnableLambda(fake_model)

    return model


def main():
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument('--real', action='store_true')
    args = argument_parser.parse_args()

    try:
        model = build_model(args.real)
    except ValueError as exc:
        pp('모델 생성 오류:', exc)
        return

    chain = build_guide_chain(model)

    for item in data:
        try:
            result = chain.invoke(item)
            pp('면접 질문 가이드:', result)
            pp('반환 자료형:', type(result).__name__)
            pp('문자열 여부:', isinstance(result, str))
        except ValueError as exc:
            pp('입력 오류:', exc)


if __name__ == '__main__':
    main()