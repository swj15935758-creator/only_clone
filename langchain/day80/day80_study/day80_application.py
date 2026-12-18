# day80_application.py
# 주제: [Application | 고객 문의 라우팅]

# 목표: 고객 문의를 JSON으로 분류하고 담당 큐로 보내는 파이프라인을 작성합니다.

# 입력 예: "오늘 환불이 필요합니다."

# 출력 필드: intent(배송/환불/기타), urgent(bool), route(담당팀)

import json
import re

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field

from util.print_util import pp

# 필수 구현:
# PromptTemplate과 JsonOutputParser로 구조화 출력을 구현하세요.
# RunnableLambda로 규칙 기반 모의 분류를 구현하세요.
# batch로 문의 3건을 처리하세요.
# intent와 route 사이의 매핑이 올바른지 검증하세요.
# 긴급 기준(오늘/긴급 포함)을 주석으로 설명하세요.

# 완료 기준: 문의별 원문과 결과 JSON이 함께 출력됩니다.

class DeliverySchema(BaseModel):
    intent: str = Field(description='배송/환불/기타')
    urgent: bool
    route: str = Field(min_length=1)

# Json > 파이썬 데이터
delivery_parser = JsonOutputParser(pydantic_object=DeliverySchema)

# 프롬프트
delivery_prompt = PromptTemplate.from_template(
    '다음 문의에서 종류, 긴급도, 담당팀 분류하도록해\n'
    '{format_instructions}\n'
    '<본문>{text}</본문>\nJSON 형식으로만 출력해'
).partial(format_instructions=delivery_parser.get_format_instructions())

route_map = {
    '배송': '배송팀',
    '환불': '결제팀',
    '기타': '고객지원팀'
}

# 네트워크 없이 검증 가능한 연습용 모델 대체 함수
def mock_company(prompt_value):
    message = prompt_value.to_string() # PromptValue > 문자열
    match = re.search(r'<본문>(.*?)</본문>', message, flags=re.S)
    text = match.group(1).strip() if match else ''

    if not text:
        raise ValueError('문의 내용이 비어 있음')

    intent = (
        '배송' if '배송' in text
        else '환불' if '환불' in text
        else '기타'
    )

    # 오늘 또는 긴급이라는 단어가 포함되면 긴급 문의로 판단
    urgent = any(word in text for word in ['긴급', '오늘'])

    route = route_map[intent]

    return json.dumps(
        {'intent': intent, 'urgent': urgent, 'route': route},
        ensure_ascii=False
    )


# 모델 생성 함수
def build_model():
    return RunnableLambda(mock_company)


# 파이댄틱 스키마 검증
def validate_company(value):
    result = DeliverySchema.model_validate(value).model_dump()

    if result['intent'] not in route_map:
        raise ValueError('허용되지 않는 문의 종류')

    if result['route'] != route_map[result['intent']]:
        raise ValueError('문의 종류와 담당팀이 일치하지 않음')

    return result


def main():
    model = build_model()

    delivery_chain = delivery_prompt | model | delivery_parser | RunnableLambda(validate_company)

    texts = [
        '오늘 환불이 필요합니다.',
        '배송 상태를 확인해주세요.',
        '긴급하게 상담이 필요합니다.'
    ]

    enriched = RunnablePassthrough.assign(result=delivery_chain)

    results = enriched.batch([{'text': t} for t in texts])

    for item in results:
        pp(item)


if __name__ == '__main__':
    main()