# day83_challenge.py
# 주제:[Challenge 과제: 교육장 설비 점검 데이터 분석] 점검 이력(가상)의 설비별 불량률을 조회하는 감사 가능한 SQL 서비스.

import json
import sqlite3  # SQLite 데이터베이스 연결 및 SQL 실행 모듈
import time
from pathlib import Path
from urllib.parse import quote  # 파일 경로의 특수문자를 URL 인코딩하는 함수

from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool  # 함수를 LangChain Tool로 등록

from util.print_util import pp

# inspections(id, device, checked_at, status) 테이블에 PASS/FAIL 12건 이상 저장하세요.
# "설비별 불량률", "특정 설비 이력"을 서로 다른 승인된 SQL로 구현하세요.
# 허용 설비만 파라미터 바인딩으로 조회하고 결과는 최대 10건으로 제한하세요.
# @tool + RunnableLambda 체인을 구현하고 JSON 결과(쿼리 ID·행 수·행 목록) 출력.
# 조회 실행 시간을 기록하고, 잘못된 설비·미지원 질문을 거부하세요.
# SQL 실행 결과와 Python 직접 집계가 동일한지 assert로 검증하세요.

# 주의: 비율 계산 시 0건 처리, SQLite 읽기 전용 모드, 임의 SQL 실행 금지.

BASE = Path(__file__).resolve().parent
DB = BASE / 'inspection.db' # SQLite 데이터베이스 파일 경로

DEVICES = {'프로젝터', '프린터', '공기청정기'} # 조회를 허용할 설비 목록

def seed():
    with sqlite3.connect(DB) as conn:
        conn.execute("DROP TABLE IF EXISTS inspections")
        conn.execute("CREATE TABLE inspections (id INTEGER PRIMARY KEY, "
                     "device TEXT, checked_at TEXT, "
                     "status TEXT CHECK(status IN ('PASS', 'FAIL')))")
        records = [
            ("프로젝터", "PASS"), ("프로젝터", "FAIL"),
            ("프로젝터", "PASS"), ("프로젝터", "PASS"),
            ("프린터", "FAIL"), ("프린터", "FAIL"),
            ("프린터", "PASS"), ("프린터", "FAIL"),
            ("공기청정기", "PASS"), ("공기청정기", "PASS"),
            ("공기청정기", "PASS"), ("공기청정기", "FAIL")]
        conn.executemany("INSERT INTO inspections "
                         "(device, checked_at, status) VALUES (?, ?, ?)",
                         [(d, f"2026-11-{i:02d}", s)
                          for i, (d, s) in enumerate(records, 1)])


# 1. 읽기 전용 DB 연결 함수
def connect_readonly():
    uri = "file:" + quote(str(DB)) + "?mode=ro" # 읽기 전용 DB 연결 URI 생성
    conn = sqlite3.connect(uri, uri=True)
    conn.execute('PRAGMA query_only = ON') # 데이터 변경 SQL 추가 차단
    conn.row_factory = sqlite3.Row # 조회 결과를 컬럼명으로 접근 가능하도록 설정
    return conn


# 승인된 SQL을 쿼리 ID별로 관리하는 딕셔너리
# 키: 쿼리 ID, 값: (SQL 문자열, 설비명 인자 필요 여부)
QUERIES = {
    "device_failure_rate": (
        "SELECT device, "  # noqa: ISC004
        "COUNT(*) AS total_count, " # 전체 점검 건수
        "SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) AS fail_count, "
        "ROUND(COALESCE("
        "SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) "
        "* 100.0 / NULLIF(COUNT(*), 0), 0), 2) AS failure_rate "
        "FROM inspections "
        "GROUP BY device "
        "ORDER BY failure_rate DESC, device "
        "LIMIT 10", False # 설비명 인자 불필요
    ),
    "device_history": (
        "SELECT id, device, checked_at, status "  # noqa: ISC004
        "FROM inspections "
        "WHERE device = ? " # 사용자에게 전달받은 설비명 바인딩
        "ORDER BY checked_at DESC, id DESC "
        "LIMIT 10", True # 설비명 인자 필요
    )
}


# 2. 쿼리 ID와 설비명을 검증하고 승인된 SQL만 실행하는 함수
def execute_approve(query_id, device=''):
    if query_id not in QUERIES:
        raise ValueError('승인되지 않은 쿼리 ID')

    sql, needs_device = QUERIES[query_id] # SQL 문자열과 설비명 필요 여부 획득

    if needs_device and device not in DEVICES:
        raise ValueError('허용된 설비: 프로젝터, 프린터, 공기청정기')

    if not needs_device and device:
        raise ValueError('이 조회에서 설비명 인자가 불필요함')

    params = (device,) if needs_device else () # 설비명 필요 여부에 따라 파라미터 구성

    started = time.perf_counter() # 조회 실행 시작 시간

    with connect_readonly() as conn:
        rows = [dict(row) for row in conn.execute(sql, params).fetchall()]

        if len(rows) > 10:
            raise ValueError('결과 행 제한(10건)을 초과함')

    return {
        'query_id': query_id, # 실행한 쿼리 ID
        'rows': rows, # SQL 조회 결과 행 목록
        'row_count': len(rows), # 조회 결과 행 수
        'elapsed_ms': round((time.perf_counter() - started) * 1000, 2)
    }


# 3. 자연어 질문을 분류하고 승인된 쿼리 ID로 매핑하는 함수
def classify_question(question):
    text = question.strip().replace('  ', ' ')

    if '설비별' in text and '불량률' in text:
        return {
            'query_id': 'device_failure_rate',
            'device': ''
        }

    if '이력' in text:
        for name in sorted(DEVICES, key=len, reverse=True):
            if name in text:
                return {
                    'query_id': 'device_history',
                    'device': name
                }

        raise ValueError('허용된 설비명이 필요함')

    raise ValueError('지원하지 않는 질문 유형임')


# SQL 조회 함수를 LangChain Tool로 변환
@tool
def inspection_report(query_id: str, device: str = '') -> str:
    '''승인된 쿼리 ID로 설비별 불량률 또는 특정 설비의 점검 이력을 JSON으로 조회'''
    payload = execute_approve(query_id, device)
    return json.dumps(payload, ensure_ascii=False)


# 4. Tool을 호출하고 조회 결과를 딕셔너리로 반환하는 함수
# request: 쿼리 ID와 조회할 설비명을 담은 딕셔너리
def call_report(request):
    result = inspection_report.invoke(request)
    return json.loads(result)


# 5. 조회 결과를 JSON 문자열로 포맷하는 함수
def format_result(payload):
    return json.dumps(payload, ensure_ascii=False, indent=4)


# 6. 분류 → 조회 → 포맷 순서로 체인을 구성하는 함수
def build_chain():
    return (
        RunnableLambda(classify_question) # 자연어 질문 분류
        | RunnableLambda(call_report) # Tool 호출 및 SQL 조회
        | RunnableLambda(format_result) # 조회 결과 JSON 포맷
    )


# 7. SQL 조회 결과와 Python 직접 집계 결과를 비교하는 함수
def verify_results():
    sql_result = execute_approve('device_failure_rate')

    with connect_readonly() as conn:
        records = [
            dict(row)
            for row in conn.execute(
                "SELECT device, status FROM inspections"
            ).fetchall()
        ]

    python_result = {}

    for record in records:
        device = record['device']
        status = record['status']

        if device not in python_result:
            python_result[device] = {
                'total_count': 0,
                'fail_count': 0
            }

        python_result[device]['total_count'] += 1

        if status == 'FAIL':
            python_result[device]['fail_count'] += 1

    for device, counts in python_result.items():
        total = counts['total_count']
        fail = counts['fail_count']

        counts['failure_rate'] = round(
            fail / total * 100, 2
        ) if total > 0 else 0.0

    sql_rows = {
        row['device']: {
            'total_count': row['total_count'],
            'fail_count': row['fail_count'],
            'failure_rate': row['failure_rate']
        }
        for row in sql_result['rows']
    }

    assert sql_rows == python_result, 'SQL과 Python 집계 결과가 일치하지 않음'

    pp('[검증 완료] SQL과 Python 집계 결과 일치')


# 메인 함수: DB 초기화, 체인 실행 및 결과 검증
def main():
    seed()

    chain = build_chain()

    questions = [
        '설비별 불량률',
        '프로젝터 점검 이력',
        '프린터 점검 이력',
        '공기청정기 점검 이력'
    ]

    results = chain.batch(questions)

    for question, result in zip(questions, results):
        pp('[질문]', question)
        pp('[조회 결과]', result)

    verify_results()

    for bad in ['컴퓨터 점검 이력', '설비 삭제']:
        try:
            chain.invoke(bad)
        except ValueError as exc:
            pp('[정상 거부]', str(exc))

    try:
        inspection_report.invoke({
            'query_id': 'device_history',
            'device': '컴퓨터'
        })
    except ValueError as exc:
        pp('[잘못된 설비 거부]', str(exc))


if __name__ == '__main__':
    main()