# day82_application.py
# 쇼핑 정책 검색 평가 및 CSV 작성

import csv
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

BASE = Path(__file__).resolve().parent

MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

policies = [
    ("p1", "shipping", "일반 배송은 결제 후 영업일 2~3일 소요된다."),
    ("p2", "shipping", "도서산간 지역은 추가 배송비가 발생한다."),
    ("p3", "return", "단순 변심 반품은 배송 완료 후 7일 이내 접수한다."),
    ("p4", "return", "파손 상품은 사진 첨부 후 반품을 신청한다."),
    ("p5", "exchange", "사이즈 교환은 재고 확인 후 가능하다."),
    ("p6", "exchange", "교환 배송비는 사유에 따라 달라진다."),
]

docs = [
    Document(
        page_content = t,
        metadata = {'policy_id': ident, 'policy_type': kind}
    ) for ident, kind, t in policies
]

emb = HuggingFaceEmbeddings(
    model_name = MODEL,
    model_kwargs = {'device': 'cpu'}
)

store = Chroma.from_documents(
    documents = docs,
    embedding = emb,
    collection_name = 'shopping_policy'
)

cases = [
    ('반품은 며칠 안에?', 'p3'),
    ('산간지역 배송 비용', 'p2'),
    ('사이즈 교환 가능 여부', 'p5')
]

report = []

for question, expected in cases:
    for limit in (1, 3):
        hits = store.similarity_search(question, k=limit)
        found = [d.metadata['policy_id'] for d in hits]
        report.append({
            'question': question,
            'limit': limit,
            'expected': expected,
            'found_ids': ';'.join(found),
            'hit': int(expected in found)
        })

ret = store.similarity_search('반품 신청', k=3, filter={'policy_type': 'return'})

pp('반품 정책: ', [d.metadata['policy_id'] for d in ret])

out = BASE / 'shopping_policy_eval.csv'

with out.open('w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=report[0].keys())
    writer.writeheader()
    writer.writerows(report)

pp('평가 파일: ', out.name)