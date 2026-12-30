# Python 3.12 기반 이미지
FROM python:3.12-slim
# 컨테이너 내부 작업 디렉터리
WORKDIR /app
# 불필요한 Python 캐시 생성 방지 및 즉시 로그 출력
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# 저장 경로 지정
ENV DATA_DIR=/data
# 사용자 소스 복사 (외부 의존성 없음)
COPY day85_ex.py .
# 컨테이너 내부 포트 문서화 (호스트 공개는 -p 필요)
EXPOSE 8000
# 컨테이너 기본 실행 명령
CMD ["python", "day85_ex.py"]
