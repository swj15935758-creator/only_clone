# day80_ex.py
# 주제: JSON 구조화 출력 2단계 요약/분류

import json
import os
import re

from dotenv import load_dotenv
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field, ValidationError

from util.print_util import pp


# 요약 스키마 검증용 클래스
class SummarySchema(BaseModel): 
    summary: str = Field(min_length=1, description='본문의 핵심 요약')
    keywords: list[str] = Field(min_length=1, description='핵심 키워드')

# 카테고리 스키마
class CategorySchema(BaseModel):
    category: str = Field(description='기술/교육/기타')
    priority: str = Field(description='높음/보통/낮음')
    reason: str = Field(min_length=1, description='분류 근거')

# JsonOutputParser JSON -> Python 데이터 변환 클래스
# pydantic_object 에는 생성된 객체가 아닌 Ptdantic 클래스 자체를 전달한다
summary_parser = JsonOutputParser(pydantic_object=SummarySchema)
category_parser = JsonOutputParser(pydantic_object=CategorySchema)

# from_template()은 PromptTemplate 객체를 생성 하는데get_format_instructions()가 스키마 기반의 출력 형식 안내 문자열을 반환
summary_prompt = PromptTemplate.from_template(
    '다음 <본문>을 한국어로 간결하게 요약 하세요\n'
    '{format_instructions}\n'
    '<본문>{text}</본문>\nJSON만 출력하세요.'
).partial(format_instructions=summary_parser.get_format_instructions()) # 일부 입력 변수를 미리 설정한 새로운 PromptTemplate 객체 반환

category_prompt = PromptTemplate.from_template(
    '다음 <요약>을 기술/교육/기타로 분류하고 우선순위를 결정하세요\n'
    '{format_instructions}\n'
    '<요약>{summary}</요약>\nJSON만 출력하세요.'
).partial(format_instructions=category_parser.get_format_instructions()) # 일부 입력 변수를 미리 설정한 새로운 PromptTemplate 객체 반환
#  프롬프트는 StringPromptValue 객체를 반환


# 네트워크 없이 검증 가능한 연습용 모델 대체 함수
def mock_summary(prompt_value):
    message = prompt_value.to_string() # PromptValue > 문자열
    match = re.search(r'<본문>(.*?)</본문>', message, flags=re.S)
    text = match.group(1).strip() if match else ''

    if not text:
        raise ValueError('본문이 비어 있음')

    terms = [
        key for key in ('AI', '교육', '자동화', '데이터')
        if key.lower() in text.lower()
    ]

    return json.dumps({ # Python 객체 > JSON 문자열로 직렬화
        'summary': text[:85],
        'keywords': terms or ['일반']},
        ensure_ascii=False
    ) # JSON 형식의 str 반환

def mock_category(prompt_value):
    message = prompt_value.to_string() # PromptValue > 문자열
    match = re.search(r'<요약>(.*?)</요약>', message, flags=re.S)
    summary = match.group(1).strip() if match else ''

    category = (
        '기술' if any(word in summary for word in ('AI', '보안', '자동화', '데이터'))
        else '교육' if '강의' in summary or '교육' in summary
        else '기타'
    )

    priority = '높음' if '보안' in summary else '보통'

    return json.dumps( # Python 객체 > JSON 문자열로 직렬화
        {'category': category, 'priority': priority, 'reason': '규칙 기반 키워드 판정'},
        ensure_ascii=False
    ) # JSON 형식의 str 반환

# 모델 생성 함수
def build_models():
    if os.getenv('USE_REAL_LLM') == '1':
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
            temperature=0
        )
        return llm, llm

    return RunnableLambda(mock_summary), RunnableLambda(mock_category)

# 파서가 만든 dict를 Pydantic 스키마로 검증
def validate_summary(value):
    return SummarySchema.model_validate(value).model_dump()

def validate_category(value):
    result = CategorySchema.model_validate(value).model_dump()

    if result['category'] not in {'기술', '교육', '기타'}:
        raise ValueError('허용되지 않는 카테고리')

    if result['priority'] not in {'높음', '보통', '낮음'}:
        raise ValueError('허용되지 않은 우선순위')

    return result

def main():
    load_dotenv()
    # 모델
    summary_model, category_model = build_models()

    # dict -> StringPromptValue -> str 또는 AIMessage -> dict -> 검증된 dict
    summary_chain = summary_prompt | summary_model | summary_parser | RunnableLambda(validate_summary)
    #  dict -> StringPromptValue -> str 또는 AIMessage -> dict -> 검증된 dict
    category_chain = category_prompt | category_model | category_parser | RunnableLambda(validate_category)

    pp('1. 단일 체인: invoke')
    example = 'AI 데이터 분석 교육에서는 파이썬으로 정제를 자동화 합니다.'
    pp(summary_chain.invoke({'text': example}))

    pp('2. 일괄 실행: batch')
    texts = [
        example,
        '보안로그 분석 자동화로 위험 징후 탐색 합니다.',
        '사내 휴계실 공사가 다음 주에 완료될 예정 입니다.'
    ]

    summaries = summary_chain.batch([{'text': t} for t in texts])

    for item in summaries:
        pp(item)

    pp('3. 2단계 체인 : 요약 > 분류')
    two_step = summary_chain | RunnableLambda(lambda item: {'summary': item['summary']}) | category_chain
    pp(two_step.invoke({'text': texts[1]}))

    pp('4. 원본과 구조화 결과를 함께 보존')
    enriched=(
        RunnablePassthrough.assign(summary = summary_chain) |
        RunnablePassthrough.assign(
            decision = RunnableLambda(lambda d: {'summary': d['summary']['summary']}) | category_chain
        )
    )
    pp(enriched.invoke({'text': texts[0]}))

    pp('5. 예외 확인')
    try:
        summary_chain.invoke({'test': ''})
    except (KeyError, ValueError, ValidationError) as e:
        pp('입력/검증 오류:', str(e)[:120])

    pp('6. JSON과 스키마의 차이')
    raw = '{"category": "기술", "priority": "매우높음", "reason": "예시"}'
    parsed = category_parser.parse(raw) # 파싱결과에 문제 없음
    try:
        validate_category(parsed) # 값이 다른 문제 발생: '높음' 허용, '매우높음' 불허
    except ValueError as e:
        pp('스키마 이후 비즈니스 규칙 오류:', str(e))


if __name__ == '__main__':
    main()    




