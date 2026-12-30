# day85_ex.py
# Docker 컨테이너에서 실행하는 간단한 HTTP 서비스

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

APP_NAME = "Docker 실습"  # 앱 이름
DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))  # 볼륨 연결 대상 경로
COUNTER = DATA_DIR / "visits.txt"  # 방문 횟수 저장 파일


# 방문 횟수를 파일에 저장하고 반환하는 함수
def count_visit():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    count = int(COUNTER.read_text()) if COUNTER.exists() else 0  # 기존 횟수 조회
    count += 1  # 방문 횟수 증가
    COUNTER.write_text(str(count), encoding="utf-8")  # 변경 결과 저장
    return count

# 요청 핸들러 클래스
class Handler(BaseHTTPRequestHandler):
    # GET 요청을 받아 JSON을 반환하는 메서드
    def do_GET(self):
        if self.path == "/health":  # 상태 점검은 횟수에 포함하지 않음
            status, data = 200, {"status": "ok"}
        elif self.path == "/":  # 메인 페이지 방문
            status, data = 200, {"app": APP_NAME, "visits": count_visit()}
        else:  # 등록되지 않은 경로
            status, data = 404, {"error": "not found"}
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")  # 한글 JSON
        self.send_response(status)  # HTTP 응답 상태
        self.send_header("Content-Type", "application/json; charset=utf-8")  # MIME 타입
        self.send_header("Content-Length", str(len(body)))  # 응답 길이
        self.end_headers()  # 헤더 전송 완료
        self.wfile.write(body)  # 응답 본문 전송


if __name__ == "__main__":
    # 컨테이너 외부에서 접근하려면 내부 서버는 0.0.0.0에 바인딩
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    print("http://localhost:8000 시작", flush=True)  # 시작 로그 출력
    try:
        server.serve_forever()  # HTTP 요청 대기
    except KeyboardInterrupt:
        pass  # Ctrl+C로 종료
    finally:
        server.server_close()  # 소켓 정리
