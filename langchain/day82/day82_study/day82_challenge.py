# day82_challenge.py
# 주제:[Challenge] IT 채용공고 매칭 검색 + 다양성 비교

# 목표: 채용공고 8개에서 스킬 질의에 대한 검색 결과 다양성을 평가합니다.

import json
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DB_DIR = BASE / 'db' / 'job_search' # 저장위치
OUT_DIR = BASE / 'output' # 결과저장위치

# 임베딩 모델명
MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

COLLECTION = 'job_search' # 크로마 컬렉션명

QUERY = 'Python 데이터 분석'

items = [# id, company_name, job_role, remote, content
    ("a", "넥스트데이터", "데이터 분석", "yes", "Python SQL 통계 대시보드"),
    ("b", "바이트랩", "데이터 엔지니어", "no", "Python ETL 데이터 파이프라인"),
    ("c", "클라우드팜", "백엔드", "yes", "FastAPI Python PostgreSQL"),
    ("d", "리서치웍스", "데이터 과학", "yes", "Python 머신러닝 모델 평가"),
    ("e", "비전AI", "컴퓨터비전", "no", "PyTorch 영상 분류"),
    ("f", "모델로직", "ML 엔지니어", "yes", "Python MLOps 모델 서빙"),
    ("g", "코드메이트", "프론트엔드", "no", "JavaScript React UI"),
    ("h", "인사이트닷", "BI 분석", "no", "SQL 지표 설계 시각화"),
]

# 요구사항:
# 직무·근무형태·기업명 메타데이터를 가진 Document 8개를 생성합니다.
# Chroma를 별도 persist_directory에 저장하고 재실행 시 재사용합니다.
# 'Python 데이터 분석' 질의로 similarity와 MMR 결과를 비교합니다.
# remote='yes' 필터를 이용한 결과도 제시합니다.
# 결과 목록을 JSON 파일로 저장하고 각 결과의 회사명·직무를 표시합니다.
# MMR의 결과가 항상 다르지는 않다는 점을 보고서에 서술합니다.

# 1. 인덱싱
def index_items(items):
    indexed = []

    for item in items:
        indexed.append({
            'doc_id': item[0],
            'company_name': item[1],
            'job_role': item[2],
            'remote': item[3],
            'content': item[4]
        })

    return indexed

# 2. 청크 구성
def build_chunks(indexed):
    return [
        Document(
            page_content=item['content'],
            metadata={
                'doc_id': item['doc_id'],
                'company_name': item['company_name'],
                'job_role': item['job_role'],
                'remote': item['remote']
            }
        )
        for item in indexed
    ]

# 3. 임베딩
def h_f_embeddings(MODEL,query):
    embedding = HuggingFaceEmbeddings(
        model_name=MODEL,
        model_kwargs={'device':'cpu'}
    )

    vector = embedding.embed_query(query)
    pp('임베딩 차원:', len(vector))

    return embedding

# 4. 크로마(초기에만 저장 그후 재사용)
def get_store(embedding,docs):
    DB_DIR.mkdir(parents=True,exist_ok=True)
    marker = DB_DIR / '.indexed'

    if not marker.exists():
        store = Chroma.from_documents(
            documents=docs,
            embedding=embedding,
            ids=[d.metadata['doc_id'] for d in docs],
            collection_name=COLLECTION,
            persist_directory=str(DB_DIR)
        )

        marker.write_text(MODEL,encoding='utf-8')
        pp('새 인덱스를 구성했음:', len(docs), '개')

    else:
        if marker.read_text(encoding='utf-8') != MODEL:
            raise RuntimeError('임베딩 모델이 달라 새 컬랙션 구성이 필요함')

        store = Chroma(
            collection_name=COLLECTION,
            persist_directory=str(DB_DIR),
            embedding_function=embedding
        )

        pp('저장된 인덱스에 재연결')

    return store

# 5. 검색 mmr, simility
def search_similarity(store,query,k=3):
    retriever = store.as_retriever(
        search_type='similarity',
        search_kwargs={
            'k':k
        }
    )

    ranked = retriever.invoke(query)

    return ranked


def search_mmr(store,query,k=3):
    retriever = store.as_retriever(
        search_type='mmr',
        search_kwargs={
            'k':k,
            'fetch_k':8,
            'lambda_mult':0.5
        }
    )

    ranked = retriever.invoke(query)

    return ranked

# 6. 필터  remote='yes'
def search_filter(store,query,k=3):
    filtered = store.similarity_search(
        query,
        k=k,
        filter={'remote':'yes'}
    )

    return filtered

# 7. 검색 결과 구성
def build_results(docs):
    rows = []

    for rank, doc in enumerate(docs,start=1):
        rows.append({
            'rank': rank,
            'doc_id': doc.metadata['doc_id'],
            'company_name': doc.metadata['company_name'],
            'job_role': doc.metadata['job_role'],
            'remote': doc.metadata['remote'],
            'content': doc.page_content
        })

    return rows

# 8. 검색 결과 비교
def compare_results(similarity,mmr,filtered):
    similarity_ids = [doc['doc_id'] for doc in similarity]
    mmr_ids = [doc['doc_id'] for doc in mmr]
    filtered_ids = [doc['doc_id'] for doc in filtered]

    result = {
        'query': QUERY,
        'similarity': similarity,
        'mmr': mmr,
        'filtered': filtered,
        'comparison': {
            'similarity_ids': similarity_ids,
            'mmr_ids': mmr_ids,
            'filtered_ids': filtered_ids,
            'same_order': similarity_ids == mmr_ids,
            'same_documents': set(similarity_ids) == set(mmr_ids)
        },
        'report': (
            'MMR은 질문과의 관련성과 문서 간 중복도를 함께 고려한다. '
            '후보 문서의 유사도와 lambda_mult 설정에 따라 '
            'Similarity 검색과 동일한 문서가 선택될 수 있으므로 '
            'MMR의 결과가 항상 다른 것은 아니다.'
        )
    }

    return result

# 9. 검색 결과 출력
def show_results(result):
    pp('\n질문:', result['query'])

    for search_type in ('similarity','mmr','filtered'):
        pp(f'\n[{search_type} 검색 결과]')

        for doc in result[search_type]:
            pp(
                doc['rank'],
                doc['doc_id'],
                doc['company_name'],
                doc['job_role'],
                doc['remote']
            )

    pp('\n[검색 결과 비교]')
    pp(result['comparison'])

    pp('\n[보고서]')
    pp(result['report'])

# 10. JSON 저장
def write_json(path,result):
    OUT_DIR.mkdir(parents=True,exist_ok=True)

    with path.open('w',encoding='utf-8') as f:
        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=4
        )

    pp('JSON 저장:', path.name)


def main():
    indexes = index_items(items) # 인덱싱
    chunks = build_chunks(indexes) # 청크 구성
    embedding = h_f_embeddings(MODEL,QUERY) # 임베딩
    store = get_store(embedding,chunks) # 크로마 db 저장 및 생성

    similarity = search_similarity(store,QUERY) # 유사도
    mmr = search_mmr(store,QUERY) # mmr
    filtered = search_filter(store,QUERY) # 필터링

    similarity_rows = build_results(similarity) # 유사도 데이터 준비
    mmr_rows = build_results(mmr) # mmr 데이터 준비
    filtered_rows = build_results(filtered) # 필터 데이터 준비

    result = compare_results( # 값비교
        similarity_rows,
        mmr_rows,
        filtered_rows
    )

    show_results(result) # 결과 보여주기
    write_json(OUT_DIR / 'job_search_results.json',result) #저장


if __name__=='__main__':
    main()