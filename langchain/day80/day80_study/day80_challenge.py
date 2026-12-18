# day80_challenge.py
# 주제:[Challenge | 행사 운영 메모 2단계 검토 파이프라인]

# 목표: 운영 메모를 사실 추출 → 위험 유형 분류 → 검토 경로 추천으로 연결합니다.

# 입력 예: "행사장 바닥에 전선이 노출되어 있습니다."

# 1단계 출력: fact(str), risk(안전/일정/기타)

# 2단계 출력: action(안전점검/일정확인/일반확인), needs_approval(bool)

import json
import re
from pathlib import Path

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field

from util.print_util import pp

# 필수 구현:
# 단계마다 PromptTemplate, JsonOutputParser, Pydantic 스키마를 만드세요.
# RunnableLambda를 이용해 각각의 모의 모델을 구현하세요.
# LCEL로 2단계를 연결하고 RunnablePassthrough.assign으로 원문을 보존하세요.
# batch로 3건을 처리하세요.
# 허용되지 않은 위험유형을 거절하는 오류 실험을 추가하세요.
# 출력은 사람의 검토 후보일 뿐 실제 조치가 아님을 명시하세요.

# 완료 기준: 원문, 사실, 위험 유형, 검토 경로와 승인 필요 여부가 출력됩니다.

# 확장: 전체 처리 결과를 JSONL 파일로 저장해 보세요.


# 1단계 검증용 스키마
class FactSchema(BaseModel):
    fact: str = Field(min_length=1)
    risk: str = Field(description='안전/일정/기타')


# 2단계 검증용 스키마
class ReviewSchema(BaseModel):
    action: str = Field(description='안전점검/일정확인/일반확인')
    needs_approval: bool


# JSON > 파이썬 데이터
fact_parser = JsonOutputParser(pydantic_object=FactSchema)
review_parser = JsonOutputParser(pydantic_object=ReviewSchema)


# 1단계 프롬프트
fact_prompt = PromptTemplate.from_template(
    '다음 운영 메모에서 사실과 위험 유형을 추출해\n'
    '위험 유형은 안전/일정/기타 중 하나로 분류해\n'
    '{format_instructions}\n'
    '<본문>{text}</본문>\nJSON 형식으로만 출력해'
).partial(format_instructions=fact_parser.get_format_instructions())


# 2단계 프롬프트
review_prompt = PromptTemplate.from_template(
    '사실과 위험 유형을 바탕으로 검토 경로와 승인 필요 여부를 판단해\n'
    '{format_instructions}\n'
    '<사실>{fact}</사실>\n'
    '<위험>{risk}</위험>\n'
    'JSON 형식으로만 출력해'
).partial(format_instructions=review_parser.get_format_instructions())


action_map = {
    '안전': '안전점검',
    '일정': '일정확인',
    '기타': '일반확인'
}


# 1단계 모의 모델
def mock_fact(prompt_value):
    message = prompt_value.to_string()
    match = re.search(r'<본문>(.*?)</본문>', message, flags=re.S)
    text = match.group(1).strip() if match else ''

    if not text:
        raise ValueError('운영 메모가 비어 있음')

    fact = text

    risk = (
        '안전' if any(word in text for word in ('전선', '화재', '누전', '위험'))
        else '일정' if any(word in text for word in ('일정', '지연', '시간', '변경'))
        else '기타'
    )

    return json.dumps(
        {'fact': fact, 'risk': risk},
        ensure_ascii=False
    )


# 2단계 모의 모델
def mock_review(prompt_value):
    message = prompt_value.to_string()

    match = re.search(r'<위험>(.*?)</위험>', message, flags=re.S)
    risk = match.group(1).strip() if match else ''

    if risk not in action_map:
        raise ValueError('허용되지 않는 위험 유형')

    action = action_map[risk]

    # 안전 및 일정 관련 위험은 사람의 승인이 필요하다고 판단
    needs_approval = risk in {'안전', '일정'}

    return json.dumps(
        {'action': action, 'needs_approval': needs_approval},
        ensure_ascii=False
    )


# 모델 생성 함수
def build_models():
    return RunnableLambda(mock_fact), RunnableLambda(mock_review)


# 1단계 파이댄틱 스키마 검증
def validate_fact(value):
    result = FactSchema.model_validate(value).model_dump()

    if result['risk'] not in {'안전', '일정', '기타'}:
        raise ValueError('허용되지 않는 위험 유형')

    return result


# 2단계 파이댄틱 스키마 검증
def validate_review(value):
    result = ReviewSchema.model_validate(value).model_dump()

    if result['action'] not in {'안전점검', '일정확인', '일반확인'}:
        raise ValueError('허용되지 않는 검토 경로')

    return result


def main():
    fact_model, review_model = build_models()

    fact_chain = (
        fact_prompt |
        fact_model |
        fact_parser |
        RunnableLambda(validate_fact)
    )

    review_chain = (
        review_prompt |
        review_model |
        review_parser |
        RunnableLambda(validate_review)
    )

    texts = [
        '행사장 바닥에 전선이 노출되어 있습니다.',
        '행사 시작 시간이 30분 지연되었습니다.',
        '행사 안내 책자를 추가로 준비했습니다.'
    ]

    pp('1. 원문과 2단계 검토 결과 보존')

    # 첫 번째 assign: 원문 보존 및 사실 추출 결과 추가
    # 두 번째 assign: fact_result를 2단계 체인에 전달하고 검토 결과 추가
    enriched = (
        RunnablePassthrough.assign(fact_result=fact_chain) |
        RunnablePassthrough.assign(
            review_result=RunnableLambda(
                lambda d: d['fact_result']
            ) | review_chain
        )
    )

    results = enriched.batch([{'text': t} for t in texts])

    for item in results:
        pp(item)

    pp('2. 허용되지 않은 위험 유형 오류 실험')

    raw = '{"fact": "행사 운영 메모", "risk": "재정"}'
    parsed = fact_parser.parse(raw)

    try:
        validate_fact(parsed)
    except ValueError as e:
        pp('비즈니스 규칙 오류:', str(e))

    pp('3. 검토 결과 안내')
    pp('출력은 사람의 검토 후보일 뿐 실제 조치가 아닙니다.')

    pp('4. JSONL 파일 저장')

    output_path = Path(__file__).resolve().parent / 'output'
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / 'review_results.jsonl'

    with file_path.open('w', encoding='utf-8') as f:
        for item in results:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')

    pp('저장 경로:', str(file_path))


if __name__ == '__main__':
    main()