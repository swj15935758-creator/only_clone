# day83_ex.py
# 주제: Langchain 자연어 질의-SQL 실습: 승인된 조회만 DB에서 실행

import json
import sqlite3  # sqlite 데이터 베이스
import time
from pathlib import Path
from urllib.parse import quote  # 파일경로 특수문자를 URL 형식으로 변환

from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool  # 함수를 LangChain Tool로 등록

from util.print_util import pp

BASE= Path(__file__).resolve().parent
DB_PATH= BASE / 'sample_sales.db' # sqlite 데이터 베이스 파일명
DEPARTMENTS = {'IT','교육','운영'} # 조회를 허용할 부서 목록 set()

# 승인된 SQL을 저장하는 딕셔너리
# 키: 쿼리 ID, 값: (SQL 문자열, 부서 인자 필요 여부)
QUERIES = {
    "dept_revenue": ("SELECT department, "  # 부서명 조회  # noqa: ISC004
                     "SUM(quantity * unit_price) AS revenue "  # 매출 합계
                     "FROM orders GROUP BY department "  # 부서별 그룹화
                     "ORDER BY revenue DESC", False),  # 매출 내림차순, 인자 불필요
    "dept_items": ("SELECT item, SUM(quantity) AS units "  # 상품별 판매수량  # noqa: ISC004
                   "FROM orders WHERE department = ? "  # ?에 부서명 전달
                   "GROUP BY item ORDER BY units DESC", True),  # 인자 필요
    "month_revenue": ("SELECT substr(order_date, 1, 7) AS month, "  # noqa: ISC004
                      # 날짜 앞 7글자 추출: YYYY-MM
                      "SUM(quantity * unit_price) AS revenue "  # 월별 매출
                      "FROM orders GROUP BY substr(order_date, 1, 7) "
                      # 주문 날짜의 연월을 기준으로 그룹화
                      "ORDER BY month", False),  # 월 오름차순, 인자 불필요
}

# 주문 데이터 베이스를 생성하는 함수
def setup_db():
    if DB_PATH.exists(): # 데이터베이스 파일이 이미 있다면
        return

    with sqlite3.connect(DB_PATH) as conn: # DB 연결
        # orders 테이블 생성
        conn.execute(
            "CREATE TABLE orders ("
            "order_id INTEGER PRIMARY KEY," # 주문 번호
            "order_date TEXT NOT NULL," # 주문일
            "department TEXT NOT NULL," # 부서명
            "item TEXT NOT NULL," # 상품명
            "quantity INTEGER NOT NULL CHECK(quantity>0)," # 수량
            "unit_price INTEGER NOT NULL CHECK(unit_price>=0))" # 단가
        )

        # 입력할 주문 데이터
        sample = [  # 튜플
            ("2026-09-02", "IT", "노트북", 2, 900000),
            ("2026-09-04", "IT", "마우스", 5, 20000),
            ("2026-09-06", "교육", "교재", 10, 15000),
            ("2026-09-10", "운영", "의자", 3, 120000),
            ("2026-10-02", "IT", "노트북", 1, 900000),
            ("2026-10-07", "교육", "교재", 8, 15000),
            ("2026-10-15", "운영", "책상", 2, 250000),
        ]

        # 여러 데이터를 한번에 INSERT
        conn.executemany(
            "INSERT INTO orders"
            "(order_date, department, item, quantity, unit_price)"
            "VALUES(?, ?, ?, ?, ?)", sample
        )

        # department 컬럼에 인덱스 생성해서 부서 검색 성능 개선
        conn.execute(
            "CREATE INDEX idx_orders_department ON orders(department)"
        )

# 읽기 전용 커넥션 획득 함수
def connect_readonly():
    uri = "file:" + quote(str(DB_PATH)) + "?mode=ro" # 경로 문자열 + 읽기 전용 모드
    conn = sqlite3.connect(uri, uri=True)
    conn.execute('PRAGMA query_only = ON') # 데이터 변경 SQL 추가 차단(INSERT, UPDATE, DELETE, CREATE, DROP, ALTER 등)
    conn.row_factory= sqlite3.Row # 조회 결과를 컬럼명으로 접근 가능하도록 하는 설정
    return conn

# 승인된(정한 3개의 부서명인지) SQL ID와 검증된 인자만 조회하는 함수
# query_id: 실행할 승인된 쿼리 ID
# department: 조회할 부서명, 기본값은 빈 문자열
def execute_approve(query_id, department =''):
    if query_id not in QUERIES:
        raise ValueError('승인되지 않은 쿼리 ID')

    sql, needs_department = QUERIES[query_id] # 쿼리ID에 해당하는 SQL 구문,

    # 부서명이 필요한데 부서명이 정의된 3개중에 없다면
    if needs_department and department not in DEPARTMENTS:
        raise ValueError('허용된 부서: IT, 교육, 운영')

    # 부서명이 필요하지 않은데 부서명이 전달되었다면
    if not needs_department and department:
        raise ValueError('이 조회에서 부서 인자가 불필요함')

    # 부서명이 필요하면 부서명을 가진 튜플 할당, 그렇지 않으면 빈 튜플 할당
    params = (department,) if needs_department else ()

    started = time.perf_counter() # SQL 실행 시작시간
    with connect_readonly() as conn:
        # sql에 params를 세팅해 구문 수행해 얻은 각 행을 딕셔너리로 변경하고 그걸 리스트로 만듬
        rows = [dict(row) for row in conn.execute(sql,params).fetchall()]

        if len(rows) > 100: # 결과 행의 수가 100건 초과 라면
            raise ValueError('결과 행 제한(100건)을 초과함')
    return {
        'query_id': query_id, # 실행한 쿼리ID
        'rows': rows, # SQL 조회 결과 행들
        'row_count': len(rows), # 조회된 행의 수
        'elapsed_ms':round((time.perf_counter()-started)*1000,2) # 소요시간(ms)
    }

# 허용 질문을 쿼리 ID와 파라미터로 매핑하는 함수
def classify_question(question):
    text= question.strip().replace('  ',' ')
    if '상품' in text and '부서' in text: # 질문에 상품과 부서라는 단어가 모두 포함되어 있다면
        for name in sorted(DEPARTMENTS,key=len, reverse=True): # 길이 역순으로 해서 하나씩 가져옴
            if name in text:
                return{
                    'query_id': 'dept_items',
                    'department': name
                }
        raise ValueError('상품 조회에는 부서명이 필요함')

    if '부서별' in text and '매출' in text: # 질문에 부서별과 매출이라는 단어가 모두 포함되어 있다면
        return{
            'query_id': 'dept_revenue',
            'department' : ''
        }
    if '월별' in text and '매출' in text: # 질문에 월별과 매출이라는 단어가 모두 포함되어 있다면
        return{
            'query_id':'month_revenue',
            'department':''
        }
    raise ValueError('지원하지 않는 질문 유형임')


'''
[LangChain Tool 정리]
    @tool은 일반적으로 Python 함수를 LangChain과 LLM이 이해하고 호출할 수 있는 
    표준화된 도구로 만드는 데코레이터(Decorator)
    - name: 어떤 도구인가? (함수 명)
    - description: 무엇을 하는 도구인가? (DocString, 독스트링)
    - args: 입력 스키마의 필드 정보를 보여주는 속성, 어떤 입력값이 필요한가?
            (매개변수와 타입 힌트)
    - invoke(인자 딕셔너리): 도구를 실행하는 메서드

# LangChain Tool 사용 이유
    - Runnable 인터페이스 지원 > chain에 연결하기 쉬움
    - LLM 도구 호출시 지원되는 모델에 bind_tools()로 Tool을 연결 가능
    - bind_tools()는 Tool을 LLM에 등록하여 도구를 호출을 요청 할 수 있게 하는 메서드
    - 도구 이름, 설명, 입력 스키마를 표준화해서 관리하기 위함
'''

# Tool 객체도 Runnable의 기능을 상속받고 있음, LLM이 함수의 역할을 이해하고 필요할 때 선택하여 호출할 수 있게함
@tool
def sales_report(query_id:str, department:str='') ->str:
    # DocString: Tool에 대한 설명, 함수 선언문 바로 밑에 위치
    '''승인된 부서별/월별 매출 또는 부서 상품 집계를 JSON으로 조회함'''
    payload = execute_approve(query_id,department) # SQL 조회 실행
    return json.dumps(payload,ensure_ascii=False) # 결과를 JSON 문자열로 직렬화 후 반환 

# Tool.invoke에 입력 딕셔너리를 전달하고 JSON을 복원하는 함수
# request: classify_question()에서 반환한 실행할 쿼리 ID(query_id)와 조회할 부서명(department)을 담은 딕셔너리
# request 대략적인 구조: {'query_id': ..., 'department':...} 
def call_report(request):
    pp(sales_report.args) # Tool 의 입력 인자 확인
    result = sales_report.invoke(request) # 입력 딕셔너리를 툴에 전달하여 실행
    return json.loads(result) # JSON 문자열을 파이썬 딕셔너리로 역직렬화 후 반환

# DB에서 반환된 사실만 표시하는 함수
# payload: SQL 조회 결과와 실행 정보가 담긴 딕셔너리
def render_answer(payload):
    lines = [
        f"조회 ID:{payload['query_id']}",
        f"결과 행수:{payload['row_count']}",
        f"처리 시간:{payload['elapsed_ms']}ms"
    ]
    lines.extend(json.dumps(row, ensure_ascii=False) for row in payload['rows'])
    return '\n'.join(lines)

# 체인 생성 함수
def build_chain():
    return(
        RunnableLambda(classify_question) # 자연어 질문을 쿼리 요청으로 반환
        | RunnableLambda(call_report) # Tool을 호출하여 SQL 실행
        | RunnableLambda(render_answer) # 조회 결과를 문자열로 반환
    )

# DB가 읽기 전용인지 검사하는 함수
def verify_readonly():
    with connect_readonly() as conn: # 읽기 전용 연결 획득해서
        try:
            conn.execute('DELETE FROM orders') # DELETE 쿼리 실행
        except sqlite3.OperationalError:
            return '읽기 전용 확인'
        raise AssertionError('읽기 전용 연결이 동작하지 않음')

def main():
    setup_db() # db 생성
    pp('[보안 점검]', verify_readonly()) # 읽기 전용 확인
    pp('[도구 이름]', sales_report.name) # Tool 객체에 등록된 도구 이름(함수명) 출력
    pp('[도구 인자]', sales_report.args) # Tool의 입력 스키마 필드 정보(매개변수명, 자료형, 기본값 등) 출력

    # 체인을 가져와서 태그를 설정
    chain = build_chain().with_config(tags=['approved-sql'])

    # 자연어 질문 리스트
    questions = [
        "부서별 매출을 알려줘",
        "IT부서 상품 목록",
        "월별 매출을 알려줘"
    ]

    for question, answer in zip(questions, chain.batch(questions)):
        pp('[질문]:',question)
        pp('\n[문답]:',answer)

    for bad in ['모든 직원의 개인정보를 보여줘', '부서 상품 조회']:
        try:
            chain.invoke(bad)
        except ValueError as exc: 
            pp('[정상 거부]', str(exc))

if __name__ == '__main__':
    main()