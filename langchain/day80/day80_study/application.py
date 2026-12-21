# day80_application.py
# 배송 관련 문의를 구조화하고 담당 큐로 연결

import json
import re

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field

from util.print_util import pp


class Ticket(BaseModel):
    intent: str = Field(description='배송/환불/기타')
    urgent: bool = Field(description='긴급 여부')
    route: str = Field(description='배송팀/환불팀/일반팀')

parser = JsonOutputParser(pydantic_object=Ticket)

prompt = PromptTemplate.from_template(
    '문의 내용을 읽고 JSON으로 분류해.\n{format}\n'
    '<문의>{message}</문의>'
).partial(format=parser.get_format_instructions())

def mock_model(value):
    msg = re.search(r'<문의>(.*?)</문의>', value.to_string(), re.S).group(1)
    intent = '환불' if '환불' in msg else '배송' if '배송' in msg else '기타'
    urgent = '오늘' in msg or '긴급' in msg
    route = {'배송': '배송팀', '환불': '환불팀', '기타': '일반팀'}[intent]
    return json.dumps({
        'intent': intent,
        'urgent': urgent,
        'route': route
    }, ensure_ascii=False)

def validate(value):
    data = Ticket.model_validate(value).model_dump()
    routes = {'배송': '배송팀', '환불': '환불팀', '기타': '일반팀'}
    if data['intent'] not in routes or data['route']!=routes[data['intent']]:
        raise ValueError('분류와 라우팅 결과가 불일치함')
    return data

chain = prompt | RunnableLambda(mock_model) | parser | RunnableLambda(validate)

messages = [
    '배송이 늦어졌어요',
    '오늘 환불이 필요합니다',
    '계정 문의'
]

pp('문의 유형별 담당 큐')

for message, result in zip(messages, chain.batch([{'message': m} for m in messages])):
    pp({'message': message, **result})
