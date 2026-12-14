# day76_basic.py
# 주제:[Basic] 여행지 안내문 검색 품질 비교 | 국내 관광지 설명문 6건의 키워드 검색

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from util.print_util import pp


PLACES = [
    {"id": "T1", "region": "강원", "type": "해변", "text": "바다 해변 산책 일출"},
    {"id": "T2", "region": "강원", "type": "산", "text": "숲 등산 산책 계곡"},
    {"id": "T3", "region": "부산", "type": "해변", "text": "바다 산책 야경"},
    {"id": "T4", "region": "제주", "type": "해변", "text": "바다 해안길 산책"},
    {"id": "T5", "region": "서울", "type": "공원", "text": "도심 강변 자전거 산책"},
    {"id": "T6", "region": "경북", "type": "유적", "text": "유적 역사 산책"},
]


class LocalRetriever:

    def __init__(self, documents):
        self.documents = list(documents)

        self.vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b\w+\b",  # 토큰 패턴
            ngram_range=(1, 2)  # 단어 1개나 연속된 단어 2개 조합을 추출
        )

        texts = [
            d["region"] + " " + d["text"]
            for d in self.documents
        ]

        self.matrix = self.vectorizer.fit_transform(texts)

    # 질문 및 반환 개수 필터를 적용하는 메서드
    def invoke(self, query, k=3, filters=None):
        if k < 1:
            raise ValueError("k는 1 이상이어야 함")

        filters = filters or {}

        allowed = [
            i for i, d in enumerate(self.documents)
            if all(d.get(key) == value for key, value in filters.items())
        ]

        if not allowed:
            return []

        query_vector = self.vectorizer.transform([query])  # 질문 벡터

        # 질문과 후보 문서 간 코사인 유사도 계산
        scores = cosine_similarity(
            query_vector, self.matrix[allowed]
        ).ravel()

        ranking = sorted(
            zip(allowed, scores),
            key=lambda p: (-p[1], self.documents[p[0]]["id"])
        )

        return [
            {
                **self.documents[i],
                "score": round(float(score), 4)
            }
            for i, score in ranking[:k]
        ]


def main():
    retriever = LocalRetriever(PLACES)

    pp("[여행지 안내문 검색 품질 비교]")

    pp("[Top-1 검색 결과]")

    for doc in retriever.invoke(
        "바다 산책",
        k=1
    ):
        pp(f"{doc['id']} | {doc['text']} | 점수={doc['score']}")

    pp("[Top-3 검색 결과]")

    for doc in retriever.invoke(
        "바다 산책",
        k=3
    ):
        pp(f"{doc['id']} | {doc['text']} | 점수={doc['score']}")

    pp("[지역 필터 검색 결과]")

    for doc in retriever.invoke(
        "바다 산책",
        k=3,
        filters={"region": "강원"}
    ):
        pp(f"{doc['id']} | {doc['text']} | 점수={doc['score']}")

    pp("Top-1은 유사도가 가장 높은 문서 하나를 반환합니다.")
    pp("Top-3은 유사도가 높은 문서 세 개까지 반환합니다.")
    pp("지역 필터를 적용하면 해당 지역의 문서만 검색됩니다.")


if __name__ == "__main__":
    main()