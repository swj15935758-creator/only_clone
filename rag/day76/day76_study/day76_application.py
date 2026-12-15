# day76_application.py
# 주제:[Application] 사내 IT 헬프데스크 검색 평가
# 사내 IT 장애 대응 문서 검색 품질 측정

# 요구사항
# 서로 다른 서비스 유형의 대응 문서 8건 이상을 구성합니다.
# ticket_id, service, urgency 필드를 포함합니다.
# 서로 다른 문의 5개에 정답 문서 ID를 사전 지정합니다.
# k=1, k=3을 비교해 Hit@k와 Recall@k를 계산합니다.
# service 필터를 적용한 경우도 비교하고 CSV 저장합니다.
# 필터 누락 위험과 접근 권한 필터의 차이를 설명합니다.

import csv  # noqa: I001
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from util.print_util import pp


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'outputs'


# 대응 문서 데이터
DOCS = [
    ("H1", "계정", "high", "계정 잠금 해제 인증"),
    ("H2", "계정", "low", "비밀번호 초기화 방법"),
    ("H3", "네트워크", "high", "와이파이 연결 장애"),
    ("H4", "네트워크", "high", "VPN 접속 오류 해결"),
    ("H5", "메일", "low", "메일 첨부파일 용량 제한"),
    ("H6", "메일", "high", "메일 수신 지연 점검"),
    ("H7", "PC", "low", "프린터 드라이버 설치"),
    ("H8", "PC", "high", "노트북 부팅 실패 복구"),
    ("H9", "네트워크", "low", "네트워크 공유폴더 권한"),
]

# 문서 데이터를 딕셔너리 리스트로 변환
DOCS_DICT = [{
    'ticket_id': d[0],
    'service': d[1],
    'urgency': d[2],
    'text': d[3]
} for d in DOCS]


# 질문 및 정답 문서 데이터
QUESTIONS = [
    ("VPN 접속 오류", ["H4"], "네트워크"),
    ("비밀번호 초기화", ["H2"], "계정"),
    ("메일 수신 지연", ["H6"], "메일"),
    ("프린터 드라이버", ["H7"], "PC"),
    ("와이파이 연결 장애", ["H3"], "네트워크"),
]

# 질문 데이터를 딕셔너리 리스트로 변환
QUESTIONS_DICT = [{
    'id': f'Q{i:02d}',
    'text': d[0],
    'gold': d[1],
    'service': d[2]
} for i, d in enumerate(QUESTIONS, start=1)]


# 문서 검색 클래스
class LocalRetriever:

    def __init__(self, documents):
        self.documents = list(documents)

        # TF-IDF 벡터화 설정
        self.vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b\w+\b",
            ngram_range=(1, 2)
        )

        # 문서 본문 추출
        texts = [d['text'] for d in self.documents]

        # TF-IDF 학습 및 문서 벡터 행렬 생성
        self.matrix = self.vectorizer.fit_transform(texts)

    # 질문, 반환 개수, 필터를 적용하는 검색 메서드
    def invoke(self, query, k=1, filters=None):
        if k < 1:
            raise ValueError('k는 1 이상이어야 함')

        # 필터가 없다면 전체 문서를 대상으로 검색
        filters = filters or {}

        # 모든 필터 조건을 만족하는 문서의 인덱스 추출
        allowed = [
            i for i, d in enumerate(self.documents)
            if all(
                d.get(key) == value
                for key, value in filters.items()
            )
        ]

        # 검색 가능한 문서가 없다면 빈 리스트 반환
        if not allowed:
            return []

        # 질문 벡터 생성
        query_vector = self.vectorizer.transform([query])

        # 질문과 후보 문서 간 코사인 유사도 계산
        scores = cosine_similarity(
            query_vector,
            self.matrix[allowed]
        ).ravel()

        # 유사도 내림차순, 문서 ID 오름차순 정렬
        ranking = sorted(
            zip(allowed, scores),
            key=lambda p: (
                -p[1],
                self.documents[p[0]]['ticket_id']
            )
        )

        # 상위 k개 문서와 유사도 점수 반환
        return [{
            **self.documents[i],
            'score': round(float(score), 4)
        } for i, score in ranking[:k]]


# 검색 품질 평가 함수
def evaluate(retrieved_ids, gold_ids):
    gold = set(gold_ids)
    found = set(retrieved_ids)

    # 정답 문서와 검색 문서의 일치 개수
    match_count = len(gold & found)

    # 정답 문서를 하나라도 찾았는가?
    hit = int(match_count > 0)

    # 전체 정답 문서 중 얼마나 찾았는가?
    recall = match_count / len(gold) if gold else 0.0

    # 검색 결과 중 정답 문서의 비율은 얼마인가?
    precision = (
        match_count / len(retrieved_ids)
        if retrieved_ids else 0.0
    )

    return {
        'hit': hit,
        'recall': round(recall, 4),
        'precision': round(precision, 4)
    }


# CSV 저장 함수
def write_csv(path, rows, fields):
    with path.open(
        'w',
        encoding='utf-8-sig',
        newline=''
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        # CSV 컬럼 이름 작성
        writer.writeheader()

        # CSV 데이터 작성
        writer.writerows(rows)


# 검색 품질 비교 실험 함수
def run_experiments(retriever):
    detail = []   # 질문별 상세 평가 결과
    summary = []  # 실험 설정별 평균 평가 결과

    # 실험 이름, 반환 개수, 서비스 필터 사용 여부
    experiments = [
        ('k1_all', 1, False),
        ('k3_all', 3, False),
        ('k1_service', 1, True),
        ('k3_service', 3, True)
    ]

    for name, k, use_service in experiments:
        rows = []

        for item in QUESTIONS_DICT:

            # 서비스 필터 사용 여부에 따라 필터 생성
            filters = (
                {'service': item['service']}
                if use_service else {}
            )

            # 관련 문서 검색
            result = retriever.invoke(
                item['text'],
                k=k,
                filters=filters
            )

            # 검색 결과의 문서 ID 추출
            ids = [doc['ticket_id'] for doc in result]

            # 검색 결과 평가
            metrics = evaluate(ids, item['gold'])

            # 질문별 상세 평가 결과
            row = {
                'experiment': name,
                'question_id': item['id'],
                'query': item['text'],
                'k': k,
                'filter': json.dumps(
                    filters,
                    ensure_ascii=False
                ),
                'retrieved_ids': ';'.join(ids),
                'gold_ids': ';'.join(item['gold']),
                **metrics
            }

            detail.append(row)
            rows.append(row)

        # 실험별 전체 질문 수
        count = len(rows)

        # 실험별 평균 평가 지표 계산
        avg = {
            metric: round(
                sum(r[metric] for r in rows) / count,
                4
            )
            for metric in ('hit', 'recall', 'precision')
        }

        # 실험별 요약 결과 저장
        summary.append({
            'experiment': name,
            'k': k,
            'filter_enabled': use_service,
            **avg
        })

        pp(
            f"{name}: "
            f"Hit={avg['hit']:.2f}, "
            f"Recall={avg['recall']:.2f}, "
            f"Precision={avg['precision']:.2f}"
        )

    return detail, summary





# 메인 실행 함수
def main():
    # 결과 저장 폴더 생성
    OUTPUT.mkdir(parents=True, exist_ok=True)

    # 문서 검색기 객체 생성
    retriever = LocalRetriever(DOCS_DICT)

    pp('[사내 IT 헬프데스크 검색 평가]')
    print('전체 문서 수:', len(DOCS_DICT))
    pp('전체 질문 수:', len(QUESTIONS_DICT))

    # 서비스 필터를 적용한 검색 예시
    pp('[VPN 접속 오류 검색 결과]')

    for doc in retriever.invoke(
        'VPN 접속 오류',
        k=3,
        filters={'service': '네트워크'}
    ):
        pp(
            f"{doc['ticket_id']} | "
            f"{doc['service']} | "
            f"{doc['urgency']} | "
            f"{doc['text']} | "
            f"점수={doc['score']}"
        )

    # 검색 품질 비교 실험
    pp('[검색 품질 비교 실험]')

    detail, summary = run_experiments(retriever)

    # 상세 평가 CSV 컬럼
    detail_fields = [
        'experiment',
        'question_id',
        'query',
        'k',
        'filter',
        'retrieved_ids',
        'gold_ids',
        'hit',
        'recall',
        'precision'
    ]

    # 요약 평가 CSV 컬럼
    summary_fields = [
        'experiment',
        'k',
        'filter_enabled',
        'hit',
        'recall',
        'precision'
    ]

    # 상세 평가 결과 CSV 저장
    write_csv(
        OUTPUT / 'day76_helpdesk_detail.csv',
        detail,
        detail_fields
    )

    # 요약 평가 결과 CSV 저장
    write_csv(
        OUTPUT / 'day76_helpdesk_summary.csv',
        summary,
        summary_fields
    )

    pp('[CSV 저장 완료]')
    print('상세 평가 결과 수:', len(detail))
    print('요약 평가 결과 수:', len(summary))
    pp('저장 경로:', OUTPUT)

    # 필터 누락 위험 및 접근 권한 필터 설명
    pp('[필터 누락 위험]')

    print(
        '서비스 필터가 누락되면 다른 서비스 유형의 '
        '문서가 검색 결과에 포함될 수 있습니다.'
    )

    print(
        '관련 없는 문서가 검색되면 검색 정확도가 '
        '낮아지고 잘못된 장애 대응 방법을 안내할 수 있습니다.'
    )

    pp(
        '반대로 잘못된 서비스 필터를 적용하면 '
        '정답 문서가 검색 대상에서 제외될 수 있습니다.'
    )

    pp('[서비스 필터와 접근 권한 필터의 차이]')

    print(
        '서비스 필터는 관련 서비스의 문서만 검색하여 '
        '검색 품질을 높이기 위한 필터입니다.'
    )

    print(
        '접근 권한 필터는 사용자가 열람할 권한이 있는 '
        '문서만 검색하도록 제한하는 보안 필터입니다.'
    )

    print(
        '서비스 필터는 상황에 따라 생략할 수 있지만, '
        '접근 권한 필터는 권한 제한이 있는 시스템에서 '
        '반드시 적용해야 합니다.')



if __name__ == '__main__':
    main()