# day79_basic.py
# 실내 식물 관리 체인 : API 호출 없이 Runnable 구조 검증

from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

from util.print_util import pp


def plant_model(value):
    message = value.to_messages()[-1].content # 사용자 메세지 획득
    return AIMessage(content=f'[모의 출력] {message}')

def main():

    prompt = ChatPromptTemplate.from_messages([
        ('system', '너는 실내 식물 관리 안내 담당자야'),
        ('human', '식물: {plant}\n배치 위치: {location}')
    ])

    # 프롬프트 > 모델 > 파서 순으로 체인 구성
    chain = prompt | RunnableLambda(plant_model) | StrOutputParser()

    for data in [
        {'plant': '스킨답서스', 'location': '북향 거실'},
        {'plant': '산세베리아', 'location': '사무실 창가'}
    ]:
        result = chain.invoke(data)
        pp(result)
        pp({
            'input': data,
            'output_type': type(result).__name__
        })


if __name__ == '__main__':
    main()
