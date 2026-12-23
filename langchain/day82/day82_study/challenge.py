# day82_challenge.py
# IT 채용공고 벡터 검색과 MMR 결과 비교

import json
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DB = BASE / 'db' / 'jobs'

MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

items = [
    ("a", "넥스트데이터", "데이터 분석", "yes", "Python SQL 통계 대시보드"),
    ("b", "바이트랩", "데이터 엔지니어", "no", "Python ETL 데이터 파이프라인"),
    ("c", "클라우드팜", "백엔드", "yes", "FastAPI Python PostgreSQL"),
    ("d", "리서치웍스", "데이터 과학", "yes", "Python 머신러닝 모델 평가"),
    ("e", "비전AI", "컴퓨터비전", "no", "PyTorch 영상 분류"),
    ("f", "모델로직", "ML 엔지니어", "yes", "Python MLOps 모델 서빙"),
    ("g", "코드메이트", "프론트엔드", "no", "JavaScript React UI"),
    ("h", "인사이트닷", "BI 분석", "no", "SQL 지표 설계 시각화"),
]

docs = [
    Document(
        page_content = text,
        metadata = {'job_id': ident, 'company': company, 'role': role, 'remote': remote}
    ) for ident, company, role, remote, text in items
]

emb = HuggingFaceEmbeddings(
    model_name = MODEL,
    model_kwargs = {'device': 'cpu'}
)

DB.mkdir(parents=True, exist_ok=True)

marker = DB / '.ready' # 중복 체크를 위한 marker

if marker.exists():
    if marker.read_text(encoding='utf-8') != MODEL:
        raise RuntimeError('임베딩 모델이 바뀌었음. 별도 DB를 사용해야함')
    store = Chroma( # 스토어 사용
        collection_name = 'jobs_index',
        embedding_function = emb,
        persist_directory = str(DB)
    )
else:
    store = Chroma.from_documents( # 스토어 생성
        documents = docs,
        embedding = emb,
        collection_name = 'jobs_index',
        persist_directory = str(DB),
        ids = [d.metadata['job_id'] for d in docs]
    )
    marker.write_text(MODEL, encoding='utf-8') # 마커파일에 모델명 쓰기

query = 'Python 데이터 분석'

# k가 3인 Retriever 생성 후 쿼리로 스토어에서 조회
sim = store.as_retriever(search_kwargs={'k': 3}).invoke(query)

mmr = store.as_retriever(
    search_type = 'mmr',
    search_kwargs = {
        'k': 3,
        'fetch_k': 6,
        'lambda_mult': 0.4
    }
).invoke(query)

remote = store.similarity_search(query, k=3, filter={'remote': 'yes'})

def simplify(found):
    return [{'company': d.metadata['company'], 'role': d.metadata['role']} \
            for d in found]

report = {
    'query': query,
    'similarity': simplify(sim),
    'mmr': simplify(mmr),
    'remote': simplify(remote)
}

output = BASE / 'jobs_compare.json'
output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

pp('결과 파일: ', output.name)
pp('유사도 검색: ', report['similarity'])
pp('MMR 검색: ', report['mmr'])
