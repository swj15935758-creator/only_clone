# day82_basic.py
# 축제 안내 전용 벡터 검색기

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from util.print_util import pp

MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'

records = [
    ("서울재즈", "서울", "음악", "야외 재즈 공연과 밴드 무대"),
    ("한강페스타", "서울", "체험", "한강에서 즐기는 야외 체험과 전시"),
    ("부산록", "부산", "음악", "해변에서 열리는 록 음악 공연"),
    ("제주푸드", "제주", "음식", "제주 향토 음식 시식 행사"),
    ("대전영화", "대전", "영화", "독립영화 상영과 감독 대화"),
]

docs = [
    Document(
        page_content = desc,
        metadata = {'festival': name, 'region': region, 'genre': genre}
    ) for name, region, genre, desc in records
]

emb = HuggingFaceEmbeddings(
    model_name = MODEL,
    model_kwargs = {'device': 'cpu'}
)

store = Chroma.from_documents(
    documents = docs,
    embedding = emb,
    collection_name = 'festival_example'
)

hits = store.similarity_search('야외 음악 공연', k = 2)

pp('전체 검색: ', [d.metadata['festival'] for d in hits])

seoul = store.similarity_search('야외 공연', k=2, filter={'region': '서울'})

pp('서울 검색: ', [d.metadata['festival'] for d in seoul])
