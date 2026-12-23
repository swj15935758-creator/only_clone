# day83_basic.py
# 주제:[Basic 과제: 도서관 대출 통계 도구] 도서관 대출 데이터(가상)를 SQLite에 저장하고 카테고리별 대출 건수를 조회합니다.

import json
import sqlite3  # sqlite 데이터 베이스
from pathlib import Path
from urllib.parse import quote  # 파일경로 특수문자를 URL 형식으로 변환

from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool  # 함수를 LangChain Tool로 등록

from util.print_util import pp

# 요구사항
# books(book_id, category, title), loans(loan_id, book_id, loan_date) 테이블을 구성하세요.
# 임의의 책 5권·대출 8건을 입력하세요.
# 질문 "카테고리별 대출"을 승인된 SQL ID(category_loans)로 매핑하세요.
# GROUP BY + JOIN 결과를 LangChain Tool로 호출하세요.
# 존재하지 않는 질의 ID는 명확한 오류로 거부하세요.

# 힌트: COUNT(*)와 JOIN books ON books.book_id=loans.book_id를 사용합니다.

BASE= Path(__file__).resolve().parent
DB= BASE / 'library.db' # sqlite 데이터 베이스 파일명

def seed(): # db 생성 및 데이터 생성 함수
    """도서 목록과 대출 이력은 모두 가상의 자료입니다."""
    with sqlite3.connect(DB) as conn:
        conn.executescript("DROP TABLE IF EXISTS loans; "
                           "DROP TABLE IF EXISTS books; "
                           "CREATE TABLE books (book_id INTEGER PRIMARY KEY, "
                           "category TEXT, title TEXT); "
                           "CREATE TABLE loans (loan_id INTEGER PRIMARY KEY, "
                           "book_id INTEGER, loan_date TEXT);")
        conn.executemany("INSERT INTO books VALUES (?, ?, ?)", [
            (1, "과학", "별"), (2, "과학", "지구"),
            (3, "문학", "산책"), (4, "문학", "편지"),
            (5, "역사", "유적")])
        conn.executemany("INSERT INTO loans VALUES (?, ?, ?)", [
            (i, b, "2026-11-01")
            for i, b in enumerate([1, 1, 2, 3, 3, 4, 5, 5], 1)]) 

# 1. db 커낵션 함수
def connect_readonly():
    uri = "file:" + quote(str(DB)) + "?mode=ro" # 경로 문자열 + 읽기 전용 모드
    conn = sqlite3.connect(uri, uri=True)
    conn.execute('PRAGMA query_only = ON') # 데이터 변경 SQL 추가 차단(INSERT, UPDATE, DELETE, CREATE, DROP, ALTER 등)
    conn.row_factory= sqlite3.Row # 조회 결과를 컬럼명으로 접근 가능하도록 하는 설정
    return conn

# 2. 승인한 쿼리 + 승인된 것만 조회 함수



QUERY = {
    "category_loans": (
        "SELECT books.category, COUNT(*) AS loan_count " # 카테고리별 대출 건수  # noqa: ISC004
        "FROM loans "
        "JOIN books ON books.book_id = loans.book_id " # 도서와 대출 테이블 연결
        "GROUP BY books.category " # 카테고리별 그룹화
        "ORDER BY loan_count DESC" # 대출 건수 내림차순
    )
}

def execute_approve(query_id):
    if query_id not in QUERY:
        raise ValueError('승인 안된 쿼리 아이디')

    sql = QUERY[query_id] # 쿼리 ID에 해당하는 SQL 문자열 획득

    with connect_readonly() as conn:
        # SQL 구문을 실행해 얻은 각 행을 딕셔너리로 변경하고 리스트로 만듬
        rows = [dict(row) for row in conn.execute(sql).fetchall()]

        if len(rows) > 100: # 결과 행의 수가 100건 초과 라면
            raise ValueError('결과 행 제한(100건)을 초과함')
    return {
        'query_id': query_id, # 실행한 쿼리ID
        'rows': rows, # SQL 조회 결과 행들
        'row_count': len(rows) # 조회된 행의 수
    }

# 3. 분류 하는 함수
def classify_question(question):
    text = question.strip().replace('  ', ' ') # 공백 정리

    if '카테고리별' in text and '대출' in text: # 질문에 카테고리별과 대출이라는 단어가 모두 포함되어 있다면
        return { # 카테고리별 대출 건수를 조회할 쿼리 ID 반환
            'query_id': 'category_loans'
        }

    raise ValueError('지원하지 않는 질문 유형임')

# 4. LLM이 이해햐는 Tool 을 만듬()
@tool
def library_report(query_id:str) ->str:
    '''승인된 쿼리 ID로 카테고리별 대출 건수를 집계하여 JSON 문자열로 반환'''
    payload= execute_approve(query_id)
    return json.dumps(payload,ensure_ascii=False)

# 입력 딕셔너리를 툴에 전달해 실행후 그걸 반환하는 함수
def call_report(request):
    result = library_report.invoke(request)
    return json.loads(result)

# 5. 체인 생성 함수
def build_chain():
    return(RunnableLambda(classify_question) | RunnableLambda(call_report))

def main():
    seed()

    chain = build_chain()

    question = '카테고리별 대출'
    result = chain.invoke(question)

    pp('[질문]', question)
    pp('[조회 결과]', result)

    try:
        library_report.invoke({'query_id': 'unknown'})
    except ValueError as exc:
        pp('[정상 거부]', str(exc))


if __name__ == '__main__':
    main()