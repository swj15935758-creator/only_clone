# 실습 대상 Linux 배포판
FROM ubuntu:24.04
# 과정 시작 전 필요한 명령과 Python을 한 번에 설치
RUN apt-get update && apt-get install -y --no-install-recommends python3 procps less curl ca-certificates && rm -rf /var/lib/apt/lists/*
# 모든 실습은 /lab 아래에서 진행
WORKDIR /lab
# 샘플 데이터 및 실습 프로그램 준비
COPY data/ /lab/data/
COPY day86_ex.py /lab/day86_ex.py
# exec로 접근할 수 있도록 컨테이너 유지
CMD ["sleep", "infinity"]
