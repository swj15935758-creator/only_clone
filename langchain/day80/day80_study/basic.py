# day80_basic.py
# 채용 공고 JSON으로 정규화

import json
import re

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field

from util.print_util import pp


# 검증 모델
class JobSchema(BaseModel):
    company: str = Field(min_length=1, description='회사')
    role: str = Field(min_length=1, description='직무')
    remote: bool = Field(description='원격 근무 가능 여부')

# JSON 출력 파서
parser = JsonOutputParser(pydantic_object=JobSchema)

prompt = PromptTemplate.from_template(
    '채용 공고를 다음 JSON 형식으로 정리해.\n{schema}\n'
    '<공고>{post}</공고>'
).partial(schema=parser.get_format_instructions())

def fake_llm(value):
    # <공고></공고> 내의 텍스트 추출
    text = re.search(r'<공고>(.*?)</공고>', value.to_string(), re.S).group(1)
    company, role = text.split(' / ')[:2] # 첫번째가 회사, 두번째가 직무
    return json.dumps(
        {
            'company': company,
            'role': role,
            'remote': '재택' in text
        },
        ensure_ascii=False # ASCII 변환하지 않음
    )

def check(value):
    return JobSchema.model_validate(value).model_dump()

chain = prompt | RunnableLambda(fake_llm) | parser | RunnableLambda(check)

posts = [
    '세모테크 / 데이터 분석가 / 재택 가능',
    '미래랩 / 백엔드 개발자 / 출근 근무'
]

pp('공고 JSON 변환')

for result in chain.batch([{'post': item} for item in posts]):
    pp(result)




