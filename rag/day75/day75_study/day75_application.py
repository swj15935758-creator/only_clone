# day75_application.py
# 주제: 여행지 안전 안내 / 문서 임베딩 및 영속 벡터 검색

import hashlib
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from util.print_util import pp

ROOT = Path(__file__).resolve().parent
MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

# 청크 분할 함수
def split_text(text, size=100, overlap=20):
    if size<=0 or not 0<=overlap<size:
        raise ValueError('청크 사이즈와 오버램 크기를 확인')
    text = ' '.join(text.split()) # 중복 공백 제거
    if not text:
        return []
    step = size - overlap
    return [text[i:i+size]for i in range(0,len(text), step)]



TRAVEL = {
    'transport': ('지역 대중교통은 교통카드를 사용합니다. '
                  '막차 시각은 교통기관의 공식 공지를 확인해야 합니다. '
                  '늦은 밤에는 등록된 교통수단을 이용합니다. ') * 3,
    'emergency': ('해외에서 긴급 상황이 발생하면 현지 긴급번호를 확인하고 '
                  '가까운 공공기관에 연락합니다. 여권을 분실한 경우에는 '
                  '현지 재외공관의 안내에 따라 재발급 절차를 확인합니다. ') * 3,
    'etiquette': ('종교시설 방문 시 안내된 복장 기준을 지킵니다. '
                 '촬영 전에는 허용 여부를 확인합니다. '
                 '현지 주민의 사생활을 존중합니다. ') * 3,
}

QUESTIONS = ['막차를 어떻게 확인하나요?',
             '여권을 잃어버리면 어디에 연락하나요?',
             '종교시설 촬영할 때 무엇을 확인하나요?']

def main():
    model = SentenceTransformer(MODEL)
    client = chromadb.PersistentClient(path=str(ROOT/'chroma_travel'))
    name = 'travel_knowledge'

    try:
        client.delete_collection(name)

    except Exception as e:
        if 'does not exist' not in str(e).lower() \
            and 'not found' not in str(e).lower():
            raise ValueError

    collection = client.create_collection(
        name=name,
        configuration={
            'hnsw':{
                'space':'cosine'
            }
        }
    )
    items = [] # (청크ID, 출처, 청크번호, 청크본문) 튜플 리스트

    for source, body in TRAVEL.items():
        for no, chunk in enumerate(split_text(body),1):
            chunk_id = hashlib.sha256(f'{source}-{no}'.encode()).hexdigest()[:16]
            items.append((chunk_id,source,no,chunk))

    texts = [item[3] for item in items] # 임베딩할 청크 본문만 추출
    vectors = model.encode(texts, normalize_embeddings=True)
    collection.upsert(
        ids = [item[0] for item in items],
        documents=texts,
        metadatas=[{'source': x[1], 'chunk_no': x[2]} for x in items],
        embeddings=vectors.astype('float32').tolist()
    )
    pp('저장된 청크 수:', collection.count())

    for question in QUESTIONS:
        q_vec = model.encode([question],normalize_embeddings=True)[0]
        result = collection.query(
            query_embeddings=[q_vec.astype('float32').tolist()],
            n_results=3,
            include=['documents','metadatas','distances']
        )
        pp('질문:',question)

        for content, meta, dist in zip(
            result['documents'][0], result['metadatas'][0], result['distances'][0]
        ):
            pp(f"{meta['source']} #{meta['chunk_no']} / 거리 {dist:.4f} / {content}")
if __name__ == '__main__':
    main()