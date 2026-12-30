# day86_ex.py
# Linux에서 로그를 읽고 오류 건수를 집계

import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
log_path = BASE / "data" / "service.log"  # 샘플 로그 파일

lines = log_path.read_text(encoding="utf-8").splitlines()  # 줄 단위 읽기

errors = [line for line in lines if " ERROR " in line]  # 오류 로그만 추출

report_dir = BASE / "reports"  # 저장 폴더
report_dir.mkdir(exist_ok=True)  # 없으면 생성
report = report_dir / "errors.txt"  # 오류 저장 파일
report.write_text("\n".join(errors) + "\n", encoding="utf-8")  # 출력 저장

print(f"환경: {os.getenv('APP_ENV', 'local')}")  # 환경변수 없으면 local
print(f"전체 로그: {len(lines)}건 / 오류: {len(errors)}건")  # 집계 출력
print(f"저장: {report}")  # 결과 경로 확인
