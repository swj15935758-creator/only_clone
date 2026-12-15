# day77_challenge.py
# 주제: Challenge 과제 | 스마트팜 운영 매뉴얼 RAG 검증

# 상황: 센서 점검 매뉴얼의 근거를 포함해 정비 질문에 답합니다.

# 요구사항
# 5개 이상의 매뉴얼 문서와 8개 평가 질문을 만듭니다.
# 검색 실패 / 근거 문장 없는 생성 실패 / 출처 불일치를 구별합니다.
# 응답별로 '검색실패', '생성실패', '출처실패', '정상' 중 하나를 부여합니다.
# 문서에 없는 고장 원인은 '찾을 수 없음'으로 처리합니다.
# 결과를 output/challenge_eval.csv와 output/challenge_summary.txt로 저장합니다.
# 단순 핵심 문구 일치 방식의 한계를 요약 보고서에 명시합니다.

# 검증: 예외 입력 처리, 실패 유형 우선순위, 근거 없는 답변 억제

import csv
from pathlib import Path

from dotenv import load_dotenv

from util.print_util import pp

load_dotenv()

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

DOCS = [
    {"id": "S01", "title": "온도센서 점검", "text": "온도센서는 매주 월요일 점검한다."},
    {"id": "S02", "title": "습도센서 교정", "text": "습도센서 오차가 5%를 넘으면 재교정한다."},
    {"id": "S03", "title": "관수 펌프 관리", "text": "관수 펌프는 매월 필터를 청소한다."},
    {"id": "S04", "title": "조도센서 관리", "text": "조도센서 표면은 마른 천으로 닦는다."},
    {"id": "S05", "title": "환기팬 이상 대응", "text": "환기팬 이상 소음은 관리자에게 보고한다."},
]

INDEX = {"온도": "S01", "습도": "S02", "펌프": "S03", "조도": "S04", "팬": "S05"}

TESTS = [
    ("온도센서 점검 요일?", "온도", "S01", "월요일", "none"),
    ("습도센서 재교정 조건?", "습도", "S02", "5%", "none"),
    ("관수 펌프 필터 청소 시점?", "펌프", "S03", "매월", "none"),
    ("조도센서 세척 방법?", "조도", "S04", "마른 천", "none"),
    ("환기팬 이상 시 조치?", "팬", "S05", "관리자", "none"),
    ("온도센서 점검일 재확인?", "온도", "S01", "월요일", "bad_search"),
    ("습도센서 오차 기준 재확인?", "습도", "S02", "5%", "bad_answer"),
    ("환기팬 이상 소음 재확인?", "팬", "S05", "관리자", "bad_citation"),
]


def build_eval_set(tests):
    return [
        {
            "question": question,
            "query": query,
            "expected_id": expected_id,
            "expected_phrase": expected_phrase,
            "fault_mode": fault_mode,
        }
        for question, query, expected_id, expected_phrase, fault_mode in tests
    ]


# 키워드 기반 문서 검색 (예외 입력 방어 포함)
def retrieve(query, docs=DOCS, index=INDEX):
    if not isinstance(query, str) or not query.strip():
        return []
    ids = [doc_id for key, doc_id in index.items() if key in query]
    unique_ids = list(dict.fromkeys(ids))
    return [doc for doc in docs if doc["id"] in unique_ids]


# 검색된 문서를 컨텍스트 문자열로 구성
def build_context(docs):
    if not docs:
        return "(검색된 문서 없음)"
    return "\n\n".join(
        f"[{doc['id']} | {doc['title']}]\n{doc['text']}" for doc in docs
    )


# 근거 문서 기반 답변 생성 (근거 없음 억제 및 실패 시나리오 포함)
def generate_answer(question, docs, fault_mode="none"):
    if not docs:
        return "찾을 수 없음"

    if fault_mode == "bad_answer":
        return f"습도센서 관련 점검 항목만 확인하세요. [{docs[0]['id']}]"

    if fault_mode == "bad_citation":
        return " ".join(doc["text"] for doc in docs)

    return " ".join(f"{doc['text']} [{doc['id']}]" for doc in docs)


# 실패 유형 판정 우선순위: 검색실패 -> 생성실패 -> 출처실패 -> 정상
def classify_failure(retrieval_ok, answer_ok, citation_ok):
    if not retrieval_ok:
        return "검색실패"
    if not answer_ok:
        return "생성실패"
    if not citation_ok:
        return "출처실패"
    return "정상"


# 검색 적중, 정답 포함, 출처 일치를 분리 채점
def evaluate_one(item, docs, answer):
    expected_id = item["expected_id"]
    expected_phrase = item["expected_phrase"]

    retrieval_ok = any(d["id"] == expected_id for d in docs)
    answer_ok = (
        bool(expected_phrase)
        and (answer != "찾을 수 없음")
        and (expected_phrase in answer)
    )
    citation_ok = f"[{expected_id}]" in answer
    proxy_ok = all([retrieval_ok, answer_ok, citation_ok])
    status = classify_failure(retrieval_ok, answer_ok, citation_ok)

    return {
        "question": item["question"],
        "query": item["query"],
        "expected_id": expected_id,
        "expected_phrase": expected_phrase,
        "fault_mode": item["fault_mode"],
        "retrieval_ok": int(retrieval_ok),
        "answer_ok": int(answer_ok),
        "citation_ok": int(citation_ok),
        "proxy_ok": int(proxy_ok),
        "status": status,
        "answer": answer,
    }


# 고정 평가셋 실행
def run_evaluation(eval_set, docs=DOCS, index=INDEX):
    rows = []
    for item in eval_set:
        effective_query = "" if item["fault_mode"] == "bad_search" else item["query"]
        found_docs = retrieve(effective_query, docs, index)
        _ = build_context(found_docs)
        answer = generate_answer(item["question"], found_docs, fault_mode=item["fault_mode"])
        row = evaluate_one(item, found_docs, answer)
        rows.append(row)

        pp(f"질문: {row['question']}")
        pp(f"답변: {row['answer']}")
        pp(f"검색: {row['retrieval_ok']}")
        pp(f"생성: {row['answer_ok']}")
        pp(f"출처: {row['citation_ok']}")
        pp(f"분류: {row['status']}")
    return rows


# 평가 결과(CSV) 및 요약 보고서(TXT) 저장
def save_results(rows):
    csv_file = OUT / "challenge_eval.csv"
    txt_file = OUT / "challenge_summary.txt"

    with csv_file.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    n = len(rows)
    retrieval_rate = sum(r["retrieval_ok"] for r in rows) / n if n else 0.0
    answer_rate = sum(r["answer_ok"] for r in rows) / n if n else 0.0
    citation_rate = sum(r["citation_ok"] for r in rows) / n if n else 0.0
    proxy_rate = sum(r["proxy_ok"] for r in rows) / n if n else 0.0

    status_counts = {
        "정상": sum(1 for r in rows if r["status"] == "정상"),
        "검색실패": sum(1 for r in rows if r["status"] == "검색실패"),
        "생성실패": sum(1 for r in rows if r["status"] == "생성실패"),
        "출처실패": sum(1 for r in rows if r["status"] == "출처실패"),
    }

    summary_text = "\n".join([
        "[스마트팜 운영 매뉴얼 RAG 검증 요약]",
        f"평가 문항 수: {n}",
        f"검색 적중률: {retrieval_rate:.1%}",
        f"핵심 답변 포함률: {answer_rate:.1%}",
        f"출처 일치율: {citation_rate:.1%}",
        f"복합 대리지표: {proxy_rate:.1%}",
        "",
        "[분류별 건수]",
        f"- 정상: {status_counts['정상']}건",
        f"- 검색실패: {status_counts['검색실패']}건",
        f"- 생성실패: {status_counts['생성실패']}건",
        f"- 출처실패: {status_counts['출처실패']}건",
        "",
        "[단순 핵심 문구 일치 방식의 한계]",
        "- 표현/동의어 차이로 의미가 같아도 문자열이 다르면 오답 처리될 수 있음.",
        "- 부정어나 조건 반전('5%를 넘어도 재교정하지 않음')처럼 뜻이 뒤집혀도 핵심 문구만 포함되면 통과할 수 있음.",
        "- 짧은 어구나 숫자 조각이 다른 맥락에 우연히 포함되어 사실 정합성을 놓칠 수 있음.",
    ])

    txt_file.write_text(summary_text, encoding="utf-8")

    pp(f"검색 적중률: {retrieval_rate:.1%}")
    pp(f"핵심 답변 포함률: {answer_rate:.1%}")
    pp(f"출처 일치율: {citation_rate:.1%}")
    pp(f"복합 대리지표: {proxy_rate:.1%}")
    pp(f"CSV 저장: {csv_file}")
    pp(f"요약 저장: {txt_file}")


def main():
    pp("[근거 없는 고장 원인 예외 처리]")
    missing_docs = retrieve("양액기 EC 센서 고장 원인")
    pp(generate_answer("양액기 EC 센서 고장 원인이 뭐예요?", missing_docs))

    pp("[평가 실행]")
    eval_set = build_eval_set(TESTS)
    save_results(run_evaluation(eval_set, DOCS, INDEX))


if __name__ == "__main__":
    main()