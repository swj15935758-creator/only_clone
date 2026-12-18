# day80_basic.py
# 주제:[Basic | 채용 공고를 구조화된 JSON으로 정리]

import json
import os
import re

from dotenv import load_dotenv
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field, ValidationError

from util.print_util import pp

# 목표: 채용 공고 2건을 PromptTemplate → RunnableLambda → JsonOutputParser
# → Pydantic 검증으로 연결합니다.

# 입력 예: "세모테크 / 데이터 분석가 / 재택 가능"

# 출력 필드: company(str), role(str), remote(bool)

# 필수 구현:
# 공고 텍스트에 포함된 회사명·직무·재택 여부를 파싱하세요.
# 출력 형식 안내를 .partial()로 프롬프트에 추가하세요.
# invoke 또는 batch로 2건을 실행하세요.
# Pydantic 모델로 필수 필드의 타입과 최소 길이를 확인하세요.

# 완료 기준: 서로 다른 2개 공고의 결과가 dict로 출력됩니다.

# 검증용 스키마
class CompanySchema(BaseModel):
    company: str = Field(min_length=1)
    role: str = Field(min_length=1)
    remote: bool

company_parser = JsonOutputParser(pydantic_object=CompanySchema) 

company_prompt = PromptTemplate.from_template(
    '다음 공고에서 회사명, 직무, 재택 여부를 추출해\n'
    '{format_instructions}\n'
    '<공고>{text}</공고>\nJSON으로만 출력해'
).partial(format_instructions=company_parser.get_format_instructions())

# 모델 생성 함수
def build_model():
    return RunnableLambda(mock_company)

# 파이댄틱 스키마 검증
def vaildate_company(value):
    return CompanySchema.model_validate(value).model_dump()


def mock_company(prompt_value):
    message = prompt_value.to_string()
    match = re.search(r'<공고>(.*?)</공고>', message, flags=re.S)
    text = match.group(1).strip() if match else ''

    parts = text.split('/')

    if len(parts) != 3:
        raise ValueError('잘못된 공고 형식')

    company = parts[0].strip()
    role = parts[1].strip()
    remote = parts[2].strip() == '재택 가능'

    return json.dumps(
        {
            'company': company,
            'role': role,
            'remote': remote
        },
        ensure_ascii=False
    )

def main():
    # 모델 로딩
    model = build_model()

    # 파이프 라인
    company_chain = company_prompt | model | company_parser | RunnableLambda(vaildate_company)

    pp(company_chain.invoke("세모테크 / 데이터 분석가 / 재택 가능"))
    pp(company_chain.invoke("네모테크 / 백엔드 개발자 / 재택 불가"))


if __name__ == '__main__':
    main()