# day82_ex.py
# 주제: Chroma 벡터 저장 / 검색, MMR(Maximal Marginal Relevance), 필터링, 평가

# 설치: python -m pip install langchain-chroma langchain-huggingface

import csv
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DB_DIR = BASE / 'db' / 'edu_search' # 저장위치
OUT_DIR = BASE /'output' # 결과저장위치

# 임베딩 모델명
MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

COLLECTION = 'edu_search' # 크로마 컬렉션명

# 청크 구성 함수
def build_chunks():
    rows = [ # {'id', 'category', 'source', 'content'} * 9
        ("d01", "admission", "notice.txt", "원서 접수는 6월 1일부터 6월 10일까지다."),
        ("d02", "admission", "notice.txt", "지원 서류는 자기소개서와 성적증명서다."),
        ("d03", "admission", "notice.txt", "면접 대상자 발표는 6월 18일이다."),
        ("d04", "scholarship", "aid.txt", "장학금 신청은 등록 후 포털에서 진행한다."),
        ("d05", "scholarship", "aid.txt", "성적 장학금은 직전 학기 평점 3.5 이상이 기준이다."),
        ("d06", "scholarship", "aid.txt", "생활비 지원은 소득 심사 결과에 따라 결정된다."),
        ("d07", "facility", "library.txt", "도서관 열람실은 평일 오전 9시부터 오후 9시까지 운영한다."),
        ("d08", "facility", "library.txt", "스터디룸 예약은 홈페이지에서 가능하다."),
        ("d09", "facility", "library.txt", "주말 도서관 운영시간은 오전 10시부터 오후 5시까지다."),
    ]
    return [
        Document(
            page_content=content, # 임베딩할 문서의 텍스트
            metadata={
                'doc_id': ident, # 문서 식별자
                'category': category, # 무서 분류
                'source': source # 출처(원본 파일명)
            }
        )
        for ident, category, source, content in rows
    ]

# 최초 실행 시 적재 하고 이후에는 디스크의 컬랙션을 재사용 하는 함수
def get_store(embedding,docs): # 모델과 문서를 넣으면 -> store 반환
    DB_DIR.mkdir(parents=True,exist_ok=True)
    marker = DB_DIR/'.indexed' # 인덱스 생성 여부를 확인할 파커 파일

    if not marker.exists(): # 마커 파일 없다면 최초 실행, 즉 컬랙션 구성을 해야함
        store = Chroma.from_documents( # 스토어 생성
            documents=docs, # 저장할 Document 객체 리스트
            embedding=embedding, # 문서를 백터로 변환할 임베딩 객체
            ids = [d.metadata['doc_id'] for d in docs], # 문서별 ID
            collection_name=COLLECTION, # 벡터를 관리할 컬렉션명
            persist_directory=str(DB_DIR) # 벡터 DB를 저장할 디스크 경로
        )

        marker.write_text(MODEL,encoding='utf-8') # 마커 파일에 모델명을 기록
        pp('새 인덱스를 구성했음:', len(docs), '개') # 문서수

    else: # 마커 파일이 있다면
        if marker.read_text(encoding='utf-8') != MODEL:
            raise RuntimeError('임베딩 모델이 달라 새 컬랙션 구성이 필요함')

        # 만들어진 컬랙션 획득
        store = Chroma(
            collection_name=COLLECTION, # 기존 컬랙션명
            persist_directory=str(DB_DIR), # 벡터 DB 저장 경로
            embedding_function=embedding # 검색 질문을 벡터화할 임베딩 모델
        )
        pp('저장된 인덱스에 재연결')

    return store

# 검색 결과를 문서 ID와 출처 중심으로 요약하는 함수
def show_docs(title, docs):
    pp(f'\n[{title}]')
    for order,doc in enumerate(docs,start=1):
        pp(
            order, # 검색결과 순위
            doc.metadata['doc_id'], # 문서 ID
            doc.metadata['category'], # 문서 분류
            doc.page_content # 검색된 문서 내용
        )

# 검색 K와 메타데이터 필터의 효과를 비교하는 함수
def run_experiments(store):
    OUT_DIR.mkdir(parents=True,exist_ok=True)
    questions = [ # 정답문서 질문들 (질문,  id, 카테고리)
        ('원서 접수 기간은 언제인가?','d01','admission'),
        ('성적 장학금 기준을 알려줘', 'd05','scholarship'),
        ('주말 도서관은 몇 시까지?', 'd09', 'facility')
    ]
    output_rows, eval_rows = [], [] # 검색결과, 평가결과 할당 리스트
    for query, target_id, category in questions:
        for k in (1,2,4):
            hits = store.similarity_search(
                query,
                k=k
            )

            # 검샏된 문서들에서 문서 id 추출
            identifiers = [d.metadata['doc_id'] for d in hits]

            # Hit@k: 상위 k개 검색 결과에 정답 문서가 포함되면 1
            hit = int(target_id in identifiers)

            eval_rows.append({
                'query': query, # 검색질문
                'k': k, # 검색결과 최대 개수
                'target_id':target_id, # 정답 문서ID
                'hit_at_k': hit # 검색 성공 여부
            })

            for rank, doc in enumerate(hits, start=1):
                output_rows.append({
                    'query': query,
                    'k':k,
                    'rank':rank,
                    'doc_id': doc.metadata['doc_id'],
                    'category': doc.metadata['category'],
                    'source': doc.metadata['source']
                })
            pp(f'질문 = {query} | k={k} | 결과={identifiers} | Hit@k={hit}')

        filtered = store.similarity_search(
            query,
            k = 2,
            filter={'category': category} # 카테고리 필터링
        )
        show_docs(f'필터검색{category}',filtered)

    write_csv(OUT_DIR / 'search_result.csv', output_rows) # 검색 결과저장
    write_csv(OUT_DIR / 'evaluation.csv', eval_rows) # 평가 결과 저장

    return questions

# 검색 결과를 CSV 파일로 저장하는 함수
def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.DictWriter(
            f,
            fieldnames=list(rows[0])
        )
        writer.writeheader()
        writer.writerows(rows)
    pp('CSV 저장', path.name)

def main():
    docs = build_chunks()
    pp('문서 수',len(docs))

    embedding = HuggingFaceEmbeddings(
        model_name=MODEL, # 임베딩 모델명
        model_kwargs={'device':'cpu'} # CPU 사용해서 임베딩
    )
    vector = embedding.embed_query('지원서 접수 안내') # 질문 문자열 > 숫자 벡터
    pp('임베딩 차원', len(vector))
    store = get_store(embedding,docs)
    questions = run_experiments(store)
    # similarity_search_with_score 는 문서와 거리 점수를 함께 반환
    ranked = store.similarity_search_with_score(
        '지원 서류는?',
        k=3
    )

    pp('\n[거리 점수 결과]')
    for doc,distance in ranked:
        pp(doc.metadata['doc_id'], round(distance,4))

    # """
    # MMR (Maximal Marginal Relevance: 최대 한계 관련성)
    #     : 벡터 검색에서 질문과 관련성이 높은 문서를 찾으면서,
    #     검색 결과가 서로 중복되지 않도록 다양성까지 고려하는 검색 알고리즘
    # """
#===================================교체가능======================================
#    # 백터 스토어에서 검색 문서를 검색하는 검색기 생성
#     retriever = store.as_retriever(
#         search_type = 'similarity', # 코사인 유사도 순으로 검색
#         search_kwargs = { # 검색시 인자들
#             'k':3 # 최종 반환할 문서의 최대 개수
#         }
#     )
#=================================(코사인ormmr)===================================

    # 백터 스토어에서 검색 문서를 검색하는 검색기 생성
    retriever = store.as_retriever(
        search_type = 'mmr', # 관련성과 다양성을 함께 고려해 검색
        search_kwargs = { # 검색시 인자들
            'k':3, # 최종 반환할 문서의 최대 개수
            'fetch_k':6, # MMR 후보로 먼저 검색할 문서의 최대 개수
            'lambda_mult':0.5 # 1이면 관련성만, 0 이면 다양성만, 0.5는 둘의 균형
        }
    )
#=================================================================================
    # invoke(): Retriever에 질문을 전달하고 Document 리스트 반환
    retrieved = retriever.invoke(questions[0][0])
    show_docs('MMR Retriever', retrieved)

    # LLM에 전달할 컨텍스트 문자열 생성 / 아직 사용 안함
    context = '\n\n'.join(
        f"[문서:{d.metadata['doc_id']} 출처 : {d.metadata['source']}]"
        f"{d.page_content}"
        for d in retrieved
    ) # 문서 아이디, 출처, 페이지 내용 

    # 컨텍스트 문자열을 텍스트 파일로 저장
    (OUT_DIR / 'context.txt').write_text(context,encoding='utf-8')
    pp('\n[검색 컨텍스트]\n', context)


if __name__=='__main__':
    main()