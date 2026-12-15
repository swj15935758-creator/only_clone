# day77_basic.py
# 주제:Basic 과제 | 도서관 이용 규정 안내 봇

# 상황: 지역 도서관에서 이용자에게 대출·반납 규정을 안내합니다.

# 요구사항
# 도서관 규정 3건을 (id, title, text) 딕셔너리로 직접 정의합니다.
# 예시: 대출 1인 5권/14일, 연체 시 연체 일수만큼 대출 정지, 반납함 24시간 이용.
# 질문과 관련된 문서를 키워드로 선택하고 문서 ID/제목이 있는 컨텍스트를 만듭니다.
# 해당 내용을 답하고 [문서ID]를 출력합니다.
# 자료가 없는 '주차 요금' 질문에는 반드시 '찾을 수 없음'을 반환합니다.
# 최소 4개 질문의 결과를 터미널에 출력합니다.

from sentence_transformers import SentenceTransformer

from util.print_util import pp

DOCS = [
    {"id": "L01", "title": "대출 안내", "text": "한 사람당 5권까지 14일간 대출할 수 있습니다."},
    {"id": "L02", "title": "연체 안내", "text": "연체하면 연체 일수만큼 대출이 정지됩니다."},
    {"id": "L03", "title": "반납 안내", "text": "외부 반납함은 24시간 이용할 수 있습니다."},
]

KEYS = {"대출": "L01", "연체": "L02", "반납": "L03"}

QUESTION = [
    "한사람당 몇권까지 며칠동안 대출 가능해요?",
    "외부 반납되요?",
    "연체하면 어떻게 되나요?",
    "화장실이 어디에요?",
    "주차 요금 알려주세요.",
]

# 임베딩 모델 로드 함수
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def get_model():
    return SentenceTransformer(MODEL_NAME)


# 1. 서치
def search(question, docs, keys):
    matched_ids = []
    for keyword, doc_id in keys.items():
        if keyword in question and doc_id not in matched_ids:
            matched_ids.append(doc_id)

    return [doc for doc in docs if doc["id"] in matched_ids]


# 2. 컨텍스트
# 검색 결과를 LLM에 전달할 문맥으로 구성하는 함수
def make_context(results):
    return "\n\n".join(
        f"[{item['id']} | {item['title']}] {item['text']}" for item in results
    )


def answer_question(question, docs, keys):
    results = search(question, docs, keys)
    if not results:
        return "찾을 수 없음"

    context = make_context(results)
    doc_ids = " ".join(f"[{item['id']}]" for item in results)
    return f"{context} {doc_ids}"


def main():
    for question in QUESTION:
        pp(f"질문: {question}")
        pp(f"답변: {answer_question(question, DOCS, KEYS)}")


if __name__ == "__main__":
    main()