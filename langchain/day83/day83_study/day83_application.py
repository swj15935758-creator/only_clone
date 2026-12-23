# day83_application.py
# 주제:[Application 과제: 체육시설 예약 현황] 시설 예약 데이터(가상)의 월별 이용 횟수를 조회하는 자연어 질의 체인.

import json
import sqlite3  # SQLite 데이터베이스 연결 및 SQL 실행 모듈
from pathlib import Path
from urllib.parse import quote  # 파일 경로의 특수문자를 URL 인코딩하는 함수

from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool  # 함수를 LangChain Tool로 등록

from util.print_util import pp

# reservations(id, facility, booked_at, people) 테이블을 만들고 9건 이상 입력하세요.
# "시설별 예약"과 "월별 예약" 두 유형을 승인된 SQL에 매핑하세요.
# @tool과 RunnableLambda 3단계(분류→조회→포맷)로 체인을 작성하세요.
# 조회 연결은 mode=ro, PRAGMA query_only=ON을 적용하세요.
# 체인에 2개 질문을 입력하고 결과 건수 합계를 검증하세요.
# "예약 삭제" 요청은 거부되도록 만드세요.

BASE= Path(__file__).resolve().parent
DB= BASE / 'gym.db' # SQLite 데이터베이스 파일 경로

# 실습용 DB 테이블을 초기화하고 예약 데이터를 생성하는 함수
def seed():
    with sqlite3.connect(DB) as conn:
        conn.execute("DROP TABLE IF EXISTS reservations")
        conn.execute("CREATE TABLE reservations (id INTEGER PRIMARY KEY, "
                     "facility TEXT, booked_at TEXT, people INTEGER)")
        data = [("체육관", "2026-09-01", 5),
                ("수영장", "2026-09-02", 3),
                ("체육관", "2026-09-03", 7),
                ("테니스장", "2026-09-05", 2),
                ("수영장", "2026-10-01", 4),
                ("수영장", "2026-10-06", 2),
                ("체육관", "2026-10-08", 8),
                ("테니스장", "2026-10-10", 2),
                ("체육관", "2026-10-11", 5)]
        conn.executemany("INSERT INTO reservations "
                         "(facility, booked_at, people) VALUES (?, ?, ?)", data)


# 1. 읽기 전용 DB 연결 함수
def connect_readonly():
    uri = "file:" + quote(str(DB)) + "?mode=ro" # DB 파일 경로에 읽기 전용 모드를 지정한 URI 생성
    conn = sqlite3.connect(uri, uri=True)
    conn.execute('PRAGMA query_only = ON') # 데이터 변경 SQL 추가 차단(INSERT, UPDATE, DELETE, CREATE, DROP, ALTER 등)
    conn.row_factory= sqlite3.Row # 조회 결과를 컬럼명으로 접근 가능하도록 하는 설정
    return conn

# 승인된 SQL을 쿼리 ID별로 관리하는 딕셔너리
QUERIES = {
    "facility_reservations": (
        "SELECT facility, COUNT(*) AS reservation_count " # 시설별 예약 건수
        "FROM reservations "
        "GROUP BY facility " # 시설별 그룹화
        "ORDER BY reservation_count DESC" # 예약 건수 내림차순
    ),
    "month_reservations": (
        "SELECT substr(booked_at, 1, 7) AS month, " # 예약 날짜에서 연월 추출
        "COUNT(*) AS reservation_count " # 월별 예약 건수
        "FROM reservations "
        "GROUP BY substr(booked_at, 1, 7) " # 연월별 그룹화
        "ORDER BY month" # 월 오름차순
    )
}

# 2. 쿼리 ID를 검증하고 승인된 SQL만 실행하는 함수
def execute_approve(query_id):
    if query_id not in QUERIES:
        raise ValueError('승인되지 않은 쿼리 ID')

    sql = QUERIES[query_id] # 쿼리 ID에 해당하는 SQL 문자열 획득

    with connect_readonly() as conn:
        # SQL 실행 결과의 각 행을 딕셔너리로 변환하여 리스트로 구성
        rows = [dict(row) for row in conn.execute(sql).fetchall()]

        if len(rows) > 100: # 조회 결과의 행 수가 100건을 초과하면 거부
            raise ValueError('결과 행 제한(100건)을 초과함')

    return {
        'query_id': query_id, # 실행한 쿼리 ID
        'rows': rows, # SQL 조회 결과 행들을 담은 리스트
        'row_count': len(rows) # 그룹별 집계 결과의 행 수
    }

# 3. 자연어 질문을 분류하고 승인된 쿼리 ID로 매핑하는 함수
def classify_question(question):
    text = question.strip().replace('  ', ' ') # 문자열 양끝 공백 제거 및 연속된 두 칸 공백을 한 칸으로 변경

    if '삭제' in text: # 질문에 삭제라는 단어가 포함되어 있다면 거부
        raise ValueError('예약 삭제 요청은 허용되지 않음')

    if '시설별' in text and '예약' in text: # 시설별 예약 조회 유형으로 분류
        return {
            'query_id': 'facility_reservations' # 시설별 예약 조회 쿼리 ID 매핑
        }

    if '월별' in text and '예약' in text: # 월별 예약 조회 유형으로 분류
        return {
            'query_id': 'month_reservations' # 월별 예약 조회 쿼리 ID 매핑
        }

    raise ValueError('지원하지 않는 질문 유형임')

# SQL 조회 함수를 LLM이 이해하고 호출을 요청할 수 있는 LangChain Tool로 변환
@tool
def reservation_report(query_id: str) -> str:
    '''승인된 쿼리 ID로 시설별 또는 월별 예약 건수를 집계하여 JSON 문자열로 반환'''
    payload = execute_approve(query_id) # 승인된 SQL 실행 및 조회 결과 획득
    return json.dumps(payload, ensure_ascii=False) # 조회 결과를 JSON 문자열로 직렬화하여 반환

# 4. Tool을 호출하고 조회 결과를 딕셔너리로 반환하는 함수
# request: classify_question()에서 반환한 쿼리 ID를 담은 딕셔너리
def call_report(request):
    result = reservation_report.invoke(request) # 쿼리 요청 딕셔너리를 Tool에 전달하여 실행
    return json.loads(result) # JSON 문자열을 파이썬 딕셔너리로 역직렬화하여 반환

# 5. 조회 결과를 포맷하고 전체 예약 건수를 계산하는 함수
# payload: SQL 조회 결과와 쿼리 ID, 결과 행 수를 담은 딕셔너리
def format_result(payload):
    lines = [
        f"조회 ID: {payload['query_id']}",
        f"결과 행수: {payload['row_count']}"
    ]

    # 조회 결과의 각 행을 JSON 문자열로 변환하여 리스트에 추가
    lines.extend(
        json.dumps(row, ensure_ascii=False)
        for row in payload['rows']
    )

    total = sum(row['reservation_count'] for row in payload['rows']) # 그룹별 예약 건수의 합계 계산

    lines.append(f'전체 예약 건수: {total}') # 전체 예약 건수를 출력 목록에 추가

    return {
        'answer': '\n'.join(lines), # 조회 결과를 줄바꿈으로 연결한 문자열
        'total': total # 검증에 사용할 전체 예약 건수
    }

# 6. 분류 → 조회 → 포맷 순서로 체인을 구성하는 함수
def build_chain():
    return (
        RunnableLambda(classify_question) # 자연어 질문 분류 및 쿼리 ID 매핑
        | RunnableLambda(call_report) # Tool 호출 및 SQL 조회 결과 반환
        | RunnableLambda(format_result) # 조회 결과 포맷 및 전체 예약 건수 계산
    )

# 7. 각 조회 결과의 전체 예약 건수를 검증하는 함수
def verify_results(results):
    for result in results:
        assert result['total'] == 9, '예약 건수 합계가 일치하지 않음' # 전체 예약 건수가 초기 데이터 9건과 일치하는지 검증

    pp('[검증 완료] 시설별 및 월별 예약 건수 합계 일치')


# 메인 함수: DB 초기화, 체인 실행 및 결과 검증
def main():
    seed() # DB 테이블 초기화 및 예약 데이터 생성

    chain = build_chain() # 분류 → 조회 → 포맷 체인 생성

    questions = [
        '시설별 예약',
        '월별 예약'
    ]

    results = chain.batch(questions) # 여러 질문을 체인으로 처리하고 결과를 리스트로 반환

    for question, result in zip(questions, results): # 질문과 해당 조회 결과를 순서대로 묶어서 반복
        pp('[질문]', question)
        pp('[조회 결과]', result['answer'])

    verify_results(results) # 각 조회 결과의 전체 예약 건수 검증

    try:
        chain.invoke('예약 삭제') # 허용되지 않은 질문을 전달하여 거부 여부 확인
    except ValueError as exc:
        pp('[정상 거부]', str(exc))


if __name__ == '__main__':
    main()