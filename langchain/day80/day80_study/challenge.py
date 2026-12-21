# day80_challenge.py
# 행사 운영 메모의 위험 식별/검토 우선순위 파이프라인

import json
import re

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field

from util.print_util import pp


class Extracted(BaseModel):
    fact: str = Field(min_length=1, description='관찰된 사실')
    risk: str = Field(description='안전/일정/기타')

class Reviewed(BaseModel):
    action: str = Field(description='안전점검/일정확인/일반확인')
    needs_approval: bool = Field(description='사람 검토 필요 여부')

extract_parser = JsonOutputParser(pydantic_object=Extracted)
review_parser = JsonOutputParser(pydantic_object=Reviewed)

extract_prompt = PromptTemplate.from_template(
    '메모에서 사실과 위험유형을 추출해.{rules}\n<메모>{memo}</메모>'
).partial(rules=extract_parser.get_format_instructions())

review_prompt = PromptTemplate.from_template(
    '위험 유형을 검토 경로로 분류해.{rules}\n<위험>{risk}</위험>'
).partial(rules=review_parser.get_format_instructions())

def extract_model(value):
    memo = re.search(r'<메모>(.*?)</메모>', value.to_string(), re.S).group(1)
    risk = '안전' if '전선' in memo else '일정' if '지연' in memo else '기타'
    return json.dumps({
        'fact': memo,
        'risk': risk
    }, ensure_ascii=False)

def review_model(value):
    risk = re.search(r'<위험>(.*?)</위험>', value.to_string(), re.S).group(1)
    action = {'안전': '안전점검', '일정': '일정확인', '기타': '일반확인'}[risk]
    return json.dumps({
        'action': action,
        'needs_approval': True
    }, ensure_ascii=False)

def check_extract(data):
    value = Extracted.model_validate(data).model_dump()
    if value['risk'] not in {'안전', '일정', '기타'}:
        raise ValueError('유효하지 않은 위험 유형')
    return value

def check_review(data):
    return Reviewed.model_validate(data).model_dump()

extract_chain = extract_prompt | RunnableLambda(extract_model) | extract_parser \
    | RunnableLambda(check_extract)

review_chain = review_prompt | RunnableLambda(review_model) | review_parser \
    | RunnableLambda(check_review)

# 두 체인을 연결한 파이프라인 생성
pipeline = (
    RunnablePassthrough.assign(extracted=extract_chain) |
    RunnablePassthrough.assign(
        review=RunnableLambda(lambda d: {'risk': d['extracted']['risk']}) | review_chain
    )
)

memos = [
    '행사장 바닥에 전선이 노출되어 있습니다.',
    '리허설 시작이 20분 지연되었습니다.',
    '현수막 설치가 완료되었습니다.'
]

pp('운영 메모 검토')

results = pipeline.batch([{'memo': m} for m in memos])

for result in results:
    pp(result)

pp('예외 및 검증')

try:
    check_extract({'fact': '예시', 'risk': '알수없음'})
except ValueError as exc:
    pp('검증 실패: ', str(exc))
