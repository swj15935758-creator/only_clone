# day79_basic.py
# 주제:Basic: 실내 식물 관리 안내 체인
# 목표: LangChain을 사용해 실내 식물의 관리 안내 문장을 생성하는 템플릿-모델-파서 구조를 작성합니다.

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
from openai import OpenAI

from util.print_util import pp

# 조건
# ChatPromptTemplate.from_messages()로 system/human 메시지를 구성합니다.
# 입력값은 plant, location이며, 템플릿 변수와 dict 키가 일치해야 합니다.
# API 없이 실행할 수 있도록 RunnableLambda와 AIMessage를 사용한 모의 모델을 만듭니다.
# StrOutputParser로 결과를 문자열로 반환합니다.
# 식물 2종에 대해 chain.invoke() 결과를 출력합니다.
# 모의 응답임을 콘솔에 명시합니다.

# 완료 기준: 두 입력을 모두 처리하고 결과가 str임을 확인합니다.




def without_api_run():

    parser = StrOutputParser()
    prompt = ChatPromptTemplate.from_messages([
        ('system', '넌 식물 관리 서식지 안내 직원이야'),
        ('human','식물명: {plant}이고, 식물의 현재 서식지:{location}야')
    ])

    inputs = [
        {
            'plant' : '연꽃',
            'location': '무안 회산백련지'
        },
        {
            'plant' : '몬스테라',
            'location': '멕시코 남부와 중앙아메리카'
        }
    ]

    def fake_model(prompt_value):
        message = prompt_value.to_messages()[1].content

        if '연꽃' in message:
            answer = '연꽃은 충분한 햇빛과 물이 필요합니다.'
        elif '몬스테라' in message:
            answer = '몬스테라는 밝은 간접광에서 관리하고 흙이 마르면 물을 주세요.'
        else:
            answer = '식물의 특성에 맞게 관리하세요.'

        return AIMessage(content=answer)

    model = RunnableLambda(fake_model)

    plant_chain = prompt | model | parser

    for item in inputs:
        result = plant_chain.invoke(item)
        pp('모의 응답:', result)
        pp('반환 자료형:', type(result).__name__)


if __name__ == '__main__':
    without_api_run()