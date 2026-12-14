# day76_challenge.py
# [Challenge] 전자상거래 상품 검색 실험
# 주제: 상품 설명 기반 검색, 가격 및 재고 필터, 순위 실험

import csv
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from util.print_util import pp

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'outputs'

# 요구사항
# 상품 10건 이상과 쿼리 5건을 별도 구조로 정의합니다.
# 텍스트 유사도 검색을 구현하고 카테고리, 재고 여부를 필터링합니다.
# 가격 상한 조건을 선택적으로 적용합니다.
# k=1,3,5에 대해 Hit@k, Recall@k, Precision@k를 비교합니다.
# 0점 유사도 결과를 제외하는 min_score 인자를 구현합니다.
# 전체 및 재고 필터 적용 시 점수 차이를 CSV로 저장합니다.


PRODUCTS = [
    ("P01", "키보드", 29000, True, "무선 키보드 사무용 조용한 타건"),
    ("P02", "키보드", 89000, True, "기계식 키보드 게임 RGB"),
    ("P03", "마우스", 20000, True, "무선 마우스 휴대용"),
    ("P04", "마우스", 65000, False, "게임 마우스 고감도"),
    ("P05", "모니터", 189000, True, "사무용 모니터 24인치"),
    ("P06", "모니터", 320000, True, "게임 모니터 고주사율"),
    ("P07", "헤드셋", 59000, True, "화상회의 헤드셋 마이크"),
    ("P08", "헤드셋", 99000, False, "게임 헤드셋 서라운드"),
    ("P09", "웹캠", 48000, True, "화상회의 웹캠 고화질"),
    ("P10", "스피커", 45000, True, "데스크톱 스피커 사무용"),
    ("P11", "키보드", 38000, False, "유선 키보드 사무용"),
]

PRODUCTS_DICT = [{  # PRODUCTS를 딕셔너리 리스트로 변환
    'product_id': d[0],
    'prodict_type': d[1],
    'product_price': d[2],
    'product_stock': d[3],
    'product_explain': d[4]
} for d in PRODUCTS]


QUERIES = [
    ("무선 키보드 사무용", ["P01"], "키보드", 50000),
    ("게임 모니터", ["P06"], "모니터", 400000),
    ("화상회의 헤드셋", ["P07"], "헤드셋", 70000),
    ("무선 마우스", ["P03"], "마우스", 30000),
    ("고화질 웹캠", ["P09"], "웹캠", 50000),
]

QUERIES_DICT = [{  # QUERIES를 딕셔너리 리스트로 변환
    'question_id': f'Q{i:02d}',
    'product_explain': d[0],
    'product_id': d[1],
    'prodict_type': d[2],
    'product_price': d[3]
} for i, d in enumerate(QUERIES, start=1)]


# 상품 검색 클래스
class LocalRetriever:

    def __init__(self, documents):
        self.documents = list(documents)

        # TF-IDF 벡터화 설정
        self.vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b\w+\b",
            ngram_range=(1, 2)
        )

        # 상품 설명 추출
        texts = [d['product_explain'] for d in self.documents]

        # TF-IDF 학습 및 상품 벡터 행렬 생성
        self.matrix = self.vectorizer.fit_transform(texts)

    # 질문, 반환 개수, 필터, 가격 상한, 최소 유사도 적용
    def invoke(self,
query,k=1,filters=None,max_price=None,min_score=0.0):
        if k < 1:
            raise ValueError('k는 1 이상이어야 함')

        if min_score < 0:
            raise ValueError('min_score는 0 이상이어야 함')

        if max_price is not None and max_price < 0:
            raise ValueError('max_price는 0 이상이어야 함')

        # 필터가 없다면 전체 상품을 대상으로 검색
        filters = filters or {}

        # 모든 필터 조건과 가격 상한을 만족하는 상품 인덱스 추출
        allowed = [
            i for i, d in enumerate(self.documents)
            if all(
                d.get(key) == value
                for key, value in filters.items()
            )
            and (
                max_price is None
                or d['product_price'] <= max_price
            )
        ]

        # 검색 가능한 상품이 없다면 빈 리스트 반환
        if not allowed:
            return []

        # 질문 벡터 생성
        query_vector = self.vectorizer.transform([query])

        # 질문과 후보 상품 간 코사인 유사도 계산
        scores = cosine_similarity(query_vector,self.matrix[allowed]).ravel()

        # 0점 유사도 및 최소 유사도 미만 상품 제외
        ranking = sorted(
            [
                (i, score)
                for i, score in zip(allowed, scores)
                if score > 0 and score >= min_score
            ],
            key=lambda p: (-p[1],self.documents[p[0]]['product_id']))

        # 상위 k개 상품과 유사도 점수 반환
        return [{
            **self.documents[i],
            'score': round(float(score), 4)
        } for i, score in ranking[:k]]


# 품질 평가 함수
def evaluate(retrived_ids, gold_ids):
    gold = set(gold_ids)       # 정답 상품 ID
    found = set(retrived_ids)  # 검색된 상품 ID

    # 교집합 상품 일치 개수
    match_count = len(gold & found)

    # 정답 상품을 찾았는지 확인
    hit = int(match_count > 0)

    # 전체 정답 상품 중 검색된 정답 상품의 비율
    recall = match_count / len(gold) if gold else 0.0

    # 전체 검색 상품 중 정답 상품의 비율
    precision = (
        match_count / len(retrived_ids)
        if retrived_ids else 0.0
    )

    return {
        'hit': hit,
        'recall': round(recall, 4),
        'precision': round(precision, 4)
    }


# CSV 저장 함수
def write_csv(path, rows, fields):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        # CSV 컬럼 이름 작성
        writer.writeheader()

        # CSV 데이터 작성
        writer.writerows(rows)


# 검색 품질 비교 실험 함수
def run_experiments(retriever):
    detail = []   # 질문별 상세 평가 결과
    summary = []  # 실험 설정별 평균 평가 결과

    # 실험 이름, 반환 개수, 재고 필터 사용 여부
    experiments = [
        ('k1_all', 1, False),
        ('k3_all', 3, False),
        ('k5_all', 5, False),
        ('k1_stock', 1, True), # 필터 들어감
        ('k3_stock', 3, True),
        ('k5_stock', 5, True)
    ]

    for name, k, use_stock in experiments:
        rows = []

        for item in QUERIES_DICT:

            # 재고 필터 사용 여부에 따라 필터 생성
            filters = (
                {'product_stock': True}
                if use_stock else {}
            )

            # 관련 상품 검색
            result = retriever.invoke(item['product_explain'],k=k,filters=filters,min_score=0.0)

            # 검색 결과의 상품 ID 추출
            ids = [doc['product_id'] for doc in result]

            # 검색 결과의 유사도 점수 추출
            scores = [doc['score'] for doc in result]

            # 검색 결과 평가
            metrics = evaluate(ids, item['product_id'])

            # 질문별 상세 평가 결과
            row = {
                'experiment': name,
                'question_id': item['question_id'],
                'query': item['product_explain'],
                'k': k,
                'filter': json.dumps(
                    filters,
                    ensure_ascii=False
                ),
                'retrieved_ids': ';'.join(ids),
                'gold_ids': ';'.join(item['product_id']),
                'scores': ';'.join(str(score) for score in scores),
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
            'filter_enabled': use_stock,
            **avg
        })

        pp(
            f"{name}: "
            f"Hit={avg['hit']:.2f}, "
            f"Recall={avg['recall']:.2f}, "
            f"Precision={avg['precision']:.2f}"
        )

    return detail, summary
def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    retriever = LocalRetriever(PRODUCTS_DICT)

    pp('[전자상거래 상품 검색 실험]')
    pp('전체 상품 수:', len(PRODUCTS_DICT))
    pp('전체 질문 수:', len(QUERIES_DICT))

    # 재고 필터 적용 검색
    pp('[재고 필터 적용 검색 결과]')

    for doc in retriever.invoke(
        '무선 키보드 사무용',
        k=3,
        filters={'product_stock': True}
    ):
        pp(
            f"{doc['product_id']} | "
            f"{doc['prodict_type']} | "
            f"{doc['product_stock']} | "
            f"{doc['product_price']} | "
            f"{doc['product_explain']} | "
            f"점수={doc['score']}"
        )

    # 카테고리, 재고, 가격 필터 적용 검색
    pp('[카테고리 및 가격 필터 적용 검색 결과]')

    for item in QUERIES_DICT:

        pp(f"검색 질문: {item['product_explain']}")

        for doc in retriever.invoke(
            item['product_explain'],
            k=3,
            filters={
                'prodict_type': item['prodict_type'],
                'product_stock': True
            },
            max_price=item['product_price'],
            min_score=0.0
        ):
            pp(
                f"{doc['product_id']} | "
                f"{doc['prodict_type']} | "
                f"{doc['product_stock']} | "
                f"{doc['product_price']} | "
                f"{doc['product_explain']} | "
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
        'scores',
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
        OUTPUT / 'day76_product_detail.csv',
        detail,
        detail_fields
    )

    # 요약 평가 결과 CSV 저장
    write_csv(
        OUTPUT / 'day76_product_summary.csv',
        summary,
        summary_fields
    )

    pp('[CSV 저장 완료]')
    pp('상세 평가 결과 수:', len(detail))
    pp('요약 평가 결과 수:', len(summary))
    pp('저장 경로:', OUTPUT)


if __name__ == '__main__':
    main()