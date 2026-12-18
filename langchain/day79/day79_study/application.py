# day79_application.py
# 도서관 안내 : 데이터 검증 단계가 포함된 체인

from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

from util.print_util import pp


def normalize(record):
    keys = ('book', 'section', 'status')
    cleaned = {key: str(record.get(key, '')).strip() for key in keys}
    if any(not value for value in cleaned.values()):
        raise ValueError('도서명, 위치, 상태를 모두 입력해야 함')
    return cleaned

def library_model(value):
    body = value.to_messages()[-1].content 
    return AIMessage(content=f'[모의 도서관 안내]\n{body}')

def main():

    prompt = ChatPromptTemplate.from_messages([
        ('system', '도서관 이용 안내 문장을 구성합니다.'),
        ('human', '도서명: {book}\n서가: {section}\n상태: {status}')
    ])

    chain = RunnableLambda(normalize) | prompt \
        | RunnableLambda(library_model) | StrOutputParser()

    examples = [
        {'book': '파이썬 쿡북', 'section': 'B-03', 'status': '대출가능'},
        {'book': 'AI 디자인', 'section': 'C-12', 'status': '대출중'},
        {'book': '  ', 'section': 'C-14', 'status': '대출가능'}
    ]

    for item in examples:
        try:
            result = chain.invoke(item)
            pp(result)
            pp({'return_type': type(result).__name__})
        except ValueError as exc:
            pp('검증 오류: ', exc)

if __name__ == '__main__':
    main()
