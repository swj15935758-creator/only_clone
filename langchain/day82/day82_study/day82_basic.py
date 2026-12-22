# day82_basic.py
# 주제:[Basic] 지역 축제 안내 검색기
# 목표: 실습의 교육 공지와 다른 주제인 지역 축제 정보를 색인합니다.
# 요구사항:
# 축제 정보 Document 5개를 각각 축제명·지역·장르 metadata와 함께 작성합니다.
# 인메모리 Chroma 컬렉션에 저장합니다(영속화 없음).
# 질문 '야외 음악 공연'으로 상위 2개 검색하고 축제명을 출력합니다.
# region='서울' 필터로 상위 2개를 따로 출력합니다.

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

# 임베딩 모델명
MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
COLLECTION = 'festival_search' # 크로마 컬렉션명

QUERY = '야외 음악 공연'

records = [
    ("서울재즈", "서울", "음악", "야외 재즈 공연과 밴드 무대"),
    ("한강페스타", "서울", "체험", "한강에서 즐기는 야외 체험과 전시"),
    ("부산록", "부산", "음악", "해변에서 열리는 록 음악 공연"),
    ("제주푸드", "제주", "음식", "제주 향토 음식 시식 행사"),
    ("대전영화", "대전", "영화", "독립영화 상영과 감독 대화"),
]

# 1. 인덱싱
def index_records(records):
    indexed = []

    for record in records:
        indexed.append({
            'id': record[0],
            'region': record[1],
            'category': record[2],
            'content': record[3]
        })

    return indexed

# 2. 청크 구성
def build_chunks(indexed):
    return [
        Document(
            page_content=record['content'], # 임베딩할 문서의 텍스트
            metadata={
                'doc_id': record['id'],
                'region': record['region'],
                'category': record['category']
            }
        )
        for record in indexed
    ]

# 3. 임베딩
def h_f_embeddings(MODEL,query):
    embedding = HuggingFaceEmbeddings(
        model_name=MODEL,
        model_kwargs={'device':'cpu'} # CPU 사용해서 임베딩
    )
    vector = embedding.embed_query(query)

    return embedding, vector

# 3. 질문 '야외 음악 공연'으로 상위 2개 검색하고 축제명을 출력합니다.
def search_k2(store,query=QUERY):
    ranked = store.similarity_search(
        query,
        k=2
    )

    return ranked

# 4. 크로마 저장
def get_store(embedding,docs): # 모델과 문서를 넣으면 -> store 반환
    store = Chroma.from_documents(
        documents=docs, # 저장할 Document 객체 리스트
        embedding=embedding, # 문서를 백터로 변환할 임베딩 객체
        ids=[d.metadata['doc_id'] for d in docs], # 문서별 ID
        collection_name=COLLECTION # 벡터를 관리할 컬렉션명
    )

    pp('새 인덱스를 구성:', len(docs), '개')

    return store

# 5. 필터 region='서울' 필터로 상위 2개를 따로 출력합니다.
def search_filter(store,query=QUERY):
    filtered = store.similarity_search(
        query,
        k=2,
        filter={'region':'서울'}
    )

    return filtered


def main():
    indexes = index_records(records) # 레코드 인덱싱
    chunks = build_chunks(indexes) # 청크 빌드
    embedding, vector = h_f_embeddings(MODEL,QUERY) # 임베딩
    pp('임베딩 차원:', len(vector))
    store = get_store(embedding,chunks) # 저장

    ranked = search_k2(store) # 탑2 출력
    pp('\n[일반 검색 결과]')
    for doc in ranked:
        pp(doc.metadata['doc_id'])

    filtered = search_filter(store) # 필터링
    pp('\n[서울 필터 검색 결과]')
    for doc in filtered:
        pp(doc.metadata['doc_id'])


if __name__=='__main__':
    main()