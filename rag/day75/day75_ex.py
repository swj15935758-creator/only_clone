# day75_ex.py
# 청크(Chunk), 임베딩(Embedding), ChromaDB 활용 지식베이스 구축
# 라이브러리 설치 : python -m pip install chromadb, sentence_transformers

import csv
import hashlib
import json
import re
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from util.print_util import pp, up

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data' / 'policies'
REPORT_DIR = ROOT / 'reports'
DB_DIR = ROOT / 'chroma_store'

MODEL_NAME = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

QUESTIONS = [
    '재택근무 신청은 며칠 전에 해야 하나요?',
    '교육비 지원 한도는 얼마인가요?',
    '업무용 기기를 분실하면 어디에 신고하나요?'
]

# 문서 목록을 메타데이터와 함께 읽는 함수
def load_documents():
    documents = []
    for path in sorted(DATA_DIR.glob('*.txt')):
        text = path.read_text(encoding='utf-8').strip()
        if text:
            documents.append({'source': path.name, 'text': text})
    if not documents:
        raise FileNotFoundError(f'문서가 없습니다: {DATA_DIR}')
    return documents

# 여러 공백을 하나로 줄여 비교 가능한 입력을 만드는 함수
def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip()

# 문자 수 기반 청크
def split_text(text, chunk_size=160, overlap=30):
    if chunk_size<=0 or not 0<=overlap<chunk_size:
        raise ValueError('청크사이즈와 오버랩크기를 확인하세요.')
    text = clean_text(text)
    step = chunk_size - overlap
    return [
        text[i:i+chunk_size]
        for i in range(0, len(text), step)
        if text[i:i+chunk_size]
    ]

# 문서별 청크와 메타데이터를 생성하는 함수
def build_chunks(documents, chunk_size, overlap):
    chunks = []
    for doc in documents:
        parts = split_text(doc['text'], chunk_size, overlap)
        for no, content in enumerate(parts, start=1):
            key = f"{doc['source']}|{chunk_size}|{overlap}|{no}"
            chunk_id = hashlib.sha256(key.encode()).hexdigest()[:20]
            chunks.append({
                'id': chunk_id,
                'content': content,
                'source': doc['source'],
                'chunk_no': no,
                'chunk_size': chunk_size,
                'overlap': overlap
            })
    return chunks

# SentenceTransformer를 이용한 의미 기반 임베딩 클래스
class TextEmbedder:
    def __init__(self):
        self.model = SentenceTransformer(MODEL_NAME)
    def encode(self, texts):
        vectors = self.model.encode(
            texts,
            normalize_embeddings = True
        )
        return vectors.astype('float32').tolist()

# ChromaDB 컬렉션 생성 함수
def make_collection(client, name):
    try:
        client.delete_collection(name=name)
    except Exception as exc:
        if 'does not exist' not in str(exc).lower() \
                and 'not found' not in str(exc).lower():
            raise
    return client.create_collection(
        name = name,
        configuration = {
            'hnsw': {
                'space': 'cosine'
            }
        }
    )

# 청크의 텍스트, 메타데이터, 임베딩벡터 저장하는 함수
def index_chunks(collection, embedder, chunks):
    if not chunks:
        raise ValueError('저장할 청크가 없음')
    texts = [x['content'] for x in chunks]
    vectors = embedder.encode(texts)
    metadata = [{
        'source': x['source'],
        'chunk_no': x['chunk_no'],
        'chunk_size': x['chunk_size'],
        'overlap': x['overlap']
    } for x in chunks]
    collection.upsert(
        ids = [x['id'] for x in chunks],
        documents = texts,
        metadatas = metadata,
        embeddings = vectors
    )

# 질문과 의미적으로 유사한 청크를 검색하는 함수
def search(collection, embedder, question, k=3):
    query_vector = embedder.encode([question])[0]
    result = collection.query(
        query_embeddings = [query_vector],
        n_results = k,
        include = ['documents', 'metadatas', 'distances']
    )
    rows = []
    for doc, meta, distance in zip(
        result['documents'][0],
        result['metadatas'][0],
        result['distances'][0]
    ):
        rows.append({
            'source': meta['source'],
            'chunk_no': meta['chunk_no'],
            'distance': round(float(distance), 4),
            'text': doc
        })
    return rows

def main():

    REPORT_DIR.mkdir(exist_ok=True)
    DB_DIR.mkdir(exist_ok=True)

    # 1. 문서 로드
    docs = load_documents()
    pp(f'문서 {len(docs)}건 로드 완료')

    # 2. 의미 기반 임베딩 모델 로드
    embedder = TextEmbedder()
    pp(f'임베딩 모델: {MODEL_NAME}')

    # 3. 영속 저장 방식의 ChromaDB 클라이언트 생성
    client = chromadb.PersistentClient(path=str(DB_DIR))

    # 4. 세가지 청크 분할 전략 비교
    summary = []

    for size, overlap in [(100, 20), (160, 30), (240, 40)]:

        chunks = build_chunks(docs, size, overlap)
        name = f'policies_{size}'
        collection = make_collection(client, name)
        index_chunks(collection, embedder, chunks)

        pp(f'청크 크기 {size}, 오버랩 {overlap}')
        pp(f'저장된 청크 수: {collection.count()}')

        for question in QUESTIONS:
            results = search(collection, embedder, question, k=3)
            top = results[0]
            pp(f'질문: {question}')
            pp(f"1위: {top['source']} / 거리: {top['distance']}")
            summary.append({
                'size': size,
                'overlap': overlap,
                'question': question,
                'top_source': top['source'],
                'distance': top['distance'],
                'chunk_count': len(chunks)
            })

    # 5. 청크 전략 비교 결과를 CSV로 저장
    report_path = REPORT_DIR / 'chunk_comparison.csv'
    with report_path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    # 6. 새로운 정책 문서 추가
    new_doc = {
        'source': 'remote_work_update.txt',
        'text': (
            '2026년 정책 보완: 재택근무 신청은 근무 시작'
            '2영업일 전까지 인사 포털에서 제출합니다.'
            '긴급 상황은 관리자에게 별도 연락합니다.'
        )
    }

    collection = client.get_collection(name='policies_160')

    before = search(collection, embedder, QUESTIONS[0], k=3)

    new_chunks = build_chunks([new_doc], 160, 30)
    index_chunks(collection, embedder, new_chunks)

    after = search(collection, embedder, QUESTIONS[0], k=3)

    # 7. 문서 추가 전후의 검색 결과를 JSON 저장
    change = {
        'before': before,
        'after': after,
        'new_document': new_doc['source']
    }
    change_path = REPORT_DIR / 'update_comparison.json'
    change_path.write_text(
        json.dumps(change, ensure_ascii=False, indent=2),
        encoding='utf-8'
    )

    pp('문서 추가 전 1위: ', before[0]['source'])
    pp('문서 추가 후 1위: ', after[0]['source'])

if __name__ == '__main__':
    main()

up(5)

