# day82_application.py
# 주제:[Application] 쇼핑몰 반품·배송 정책 검색 실험

# 목표: 고객센터 정책 지식베이스에 검색 성능 비교를 적용합니다.

# 요구사항:
# 배송/반품/교환 정책 Document를 최소 6개 생성합니다.
# 반품/배송 질의 3개를 설정하고 기대 정답 doc_id를 직접 정합니다.
# k=1, 3의 Hit@k를 각각 계산하여 CSV로 내보냅니다.
# policy_type='return' 필터를 적용하여 문서 ID 결과를 비교합니다.
# 실습의 학교 안내 데이터·쿼리·CSV 컬럼 설계를 그대로 복사하지 않습니다.

import csv
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DB_DIR = BASE / 'db' / 'shop_search' # 저장위치
OUT_DIR = BASE /'output' # 결과저장위치

# 임베딩 모델명
MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

COLLECTION = 'shop_search' # 크로마 컬렉션명


policies = [
    ("p1", "shipping", "일반 배송은 결제 후 영업일 2~3일 소요된다."),
    ("p2", "shipping", "도서산간 지역은 추가 배송비가 발생한다."),
    ("p3", "return", "단순 변심 반품은 배송 완료 후 7일 이내 접수한다."),
    ("p4", "return", "파손 상품은 사진 첨부 후 반품을 신청한다."),
    ("p5", "exchange", "사이즈 교환은 재고 확인 후 가능하다."),
    ("p6", "exchange", "교환 배송비는 사유에 따라 달라진다."),
]


cases = [("반품은 며칠 안에?", "p3"),
         ("산간지역 배송 비용", "p2"),
         ("파손 상품 반품 방법", "p4")]

# 1. 인덱싱
def index_policies(policies):
    indexed_docs = []

    for policy in policies:
        indexed_docs.append({
            'id': policy[0],
            'policy_type': policy[1],
            'content': policy[2]
        })
    return indexed_docs # 인덱싱한 문서

def index_cases(cases):
    indexed_queries = []

    for case in cases:
        indexed_queries.append({
            'id': case[1],
            'query': case[0],
        })
    return indexed_queries # 인덱싱한 문서


# 2. 청크 구성
def build_chunks(policies):
    return [ # 청크 반환
        Document(
            page_content=policy['content'],
            metadata={
                'doc_id':policy['id'],
                'policy_type':policy['policy_type'],
            }
        ) for policy in policies
    ]

# 3. 임베딩
def h_f_embeddings(MODEL,query):
    embedding = HuggingFaceEmbeddings(
        model_name=MODEL,
        model_kwargs={'device':'cpu'} # CPU 사용해서 임베딩
    )
    vector = embedding.embed_query(query)
    pp('백터의 차원수:',len(vector))
    return embedding

# 4. 크로마
def get_store(embedding,chunks,title): # 모델과 문서를 넣으면 -> store 반환
    store = Chroma.from_documents(
        documents=chunks, # 저장할 Document 객체 리스트
        embedding=embedding, # 문서를 백터로 변환할 임베딩 객체
        ids=[d.metadata['doc_id'] for d in chunks], # 문서별 ID
        collection_name=COLLECTION # 벡터를 관리할 컬렉션명
    )

    pp(f'{title}새 인덱스를 구성:{len(chunks)}개')

    return store

# 5. experience_search 검색 k=1, 3의 Hit@k를 각각 계산하여 CSV로 내보냅니다.
def experience_search(store,queries):
    rows = []

    for query in queries:
        ranked_1 = store.similarity_search(
            query['query'],
            k=1
        )

        ranked_3 = store.similarity_search(
            query['query'],
            k=3
        )

        ids_1 = [doc.metadata['doc_id'] for doc in ranked_1]
        ids_3 = [doc.metadata['doc_id'] for doc in ranked_3]

        hit_1 = int(query['id'] in ids_1)
        hit_3 = int(query['id'] in ids_3)

        rows.append({
            'question': query['query'],
            'expected_id': query['id'],
            'result_k1': ','.join(ids_1),
            'result_k3': ','.join(ids_3),
            'hit_at_1': hit_1,
            'hit_at_3': hit_3
        })

        pp('질문:', query['query'])
        pp('k=1:', ids_1, 'Hit@1:', hit_1)
        pp('k=3:', ids_3, 'Hit@3:', hit_3)

    return rows

# 6. csv 저장
def write_csv(path,rows):
    OUT_DIR.mkdir(parents=True,exist_ok=True)

    with path.open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)
    pp('CSV 저장', path.name)

# 7. 필터 적용
def search_filter(store,query,k):
    filtered = store.similarity_search(
        query,
        k=k,
        filter={'policy_type':'return'}
    )

    return filtered

# 8. 문서 id 결과 비교
def compare_results(store,queries):
    for query in queries:
        ranked = store.similarity_search(
            query['query'],
            k=3
        )

        filtered = search_filter(
            store,
            query['query'],
            k=3
        )

        ranked_ids = [doc.metadata['doc_id'] for doc in ranked]
        filtered_ids = [doc.metadata['doc_id'] for doc in filtered]

        pp('\n질문:', query['query'])
        pp('필터 적용 전:', ranked_ids)
        pp('필터 적용 후:', filtered_ids)


def main():
    index_docs = index_policies(policies) # 색인
    queries = index_cases(cases) # 색인
    chunks = build_chunks(index_docs) # 청크만들기
    embedding = h_f_embeddings(MODEL,queries[0]['query']) # 임베딩
    store = get_store(embedding,chunks,'쇼핑몰 정책 ') # 크로마 저장

    rows = experience_search(store,queries) # 실험
    write_csv(OUT_DIR / 'shop_evaluation.csv',rows) # csv 저장

    compare_results(store,queries) # 결과 비교


if __name__=='__main__':
    main()