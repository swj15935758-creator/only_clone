
# day81_basic.py
# 주제:[Basic 과제 — 카페 메뉴 TXT 문서 분석]

# 목적: 강의의 협업 지침과 다른 식음료 문서로 Document/Chunk 구조를 익힙니다.

# 입력: data/카페메뉴.txt

# 요구사항:
# TextLoader를 사용해 문서를 읽고 Document 개수와 본문 길이를 출력합니다.
# metadata에 category='menu'와 store='푸른잔'을 저장합니다.
# chunk_size=100, chunk_overlap=20으로 분할합니다.
# 모든 청크의 번호·길이·첫 70자·metadata를 출력합니다.
# 청크가 1개 이상인지 assert로 검증합니다.

from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'

# 1. 문서로드
def load_document():
    cafe_loader = TextLoader(str(DATA/'카페메뉴.txt'), encoding='utf-8')
    cafe_docs = cafe_loader.load()
    return cafe_docs

# 2. 문서 수 및 길이 출력
def show_cafe_data(documents):
    pp('[카페 메뉴]')
    pp('Document 개수:', len(documents))
    for idx, doc in enumerate(documents, start=1):
        pp(f'[{idx}] 문자수 chars={len(doc.page_content)}')
        pp('metadata:', doc.metadata) # metadata > dict
        pp('preview:', repr(doc.page_content))

# 3. metadata에 category='menu'와 store='푸른잔' 추가
def add_columns(docs):
    for doc in docs:
        doc.metadata['category']='menu'
        doc.metadata['store']='푸른잔'
    return docs

# 4. 청크 사이즈 100 오버랩 20
# 텍스트 분할
def split_docs(documents,size=100,overlap=20):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size = size, # 청크 사이즈
        chunk_overlap = overlap, # 청크 오버랩
        add_start_index = True, # metadata에 청크 시작 인덱스 포함시킬지 여부
        separators=['\n\n','\n',' ',''] # 구분자 목록
    )
    return splitter.split_documents(documents)

# 5. 청크 번호 및 길이 첫 70자 slice :70
def show_chunks(chunks):
    for idx, chunk in enumerate(chunks, start=1):
        pp(f'[{idx}] chars={len(chunk.page_content)}')
        pp('preview:', repr(chunk.page_content[:70]))
        pp('metadata:', chunk.metadata)

# 6. 0 < 청크
def main():
    txt = load_document() # txt 로드
    # pp(txt) # 확인용 함수
    show_cafe_data(txt) # data출력
    txt = add_columns(txt) # 컬럼 추가
    chunks = split_docs(txt) # 청크 분할
    show_chunks(chunks) # 분할 상태 출력
    assert len(chunks) > 0, '청크가 존재하지 않습니다.' # 청크가 < 0일때 assert 발생

if __name__==('__main__'):
    main()
