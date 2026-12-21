
# day81_application.py
# 주제:[Application 과제 — 미술관 관람 PDF 비교]

# 목적: 협업 지침과 다른 전시 관람 PDF의 페이지별 메타데이터를 검증합니다.

# 입력: data/전시안내.pdf

# 요구사항:
# PyPDFLoader로 PDF를 읽고 각 페이지의 페이지 인덱스와 본문 길이를 출력합니다.
# chunk_size를 90, 180 두 가지로 설정하고 overlap=15로 분할합니다.
# 설정별 청크 개수·평균 길이·페이지별 청크 수를 비교합니다.
# 원문 source와 page가 모든 청크에 남아 있는지 검사합니다.
# 요약 결과를 output/museum_comparison.csv(UTF-8-SIG)로 저장합니다.

import csv
from collections import Counter
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
OUT = BASE / 'output' / 'museum_comparison.csv'

# 1. pdf 로드
def load_pdf():
    pdf_loader = PyPDFLoader(str(DATA/'전시안내.pdf'))
    pdf_docs = pdf_loader.load()
    return pdf_docs

# 2. pdf raw data 출력
def show_museum_data(documents):
    pp('[미술관 전시 안내]')
    pp('Document 개수:', len(documents))
    for idx, doc in enumerate(documents, start=1):
        pp(f'[{idx}] page={doc.metadata.get("page")}, chars={len(doc.page_content)}')
        pp('metadata:', doc.metadata) # metadata > dict
        pp('preview:', repr(doc.page_content))

# 3. chunk split 90, 180 두 가지로 설정하고 overlap=15
def split_docs(documents, size, overlap=15):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size = size, # 청크 사이즈
        chunk_overlap = overlap, # 청크 오버랩
        add_start_index = True, # metadata에 청크 시작 인덱스 포함시킬지 여부
        separators=['\n\n','\n',' ',''] # 구분자 목록
    )
    return splitter.split_documents(documents)

# 청크 분할후 반환
def run_experiment(docs):
    chunks_90 = split_docs(docs,90)
    chunks_180 = split_docs(docs,180)
    return chunks_90, chunks_180

# 4. summarry 청크 개수·평균 길이·페이지별 청크 수를 비교합니다.
def summary(chunks, title):
    pp(f'[{title}]')
    # 청크별 문자열 길이
    chunks_lengths = [len(item.page_content) for item in chunks]

    assert len(chunks) > 0, '청크가 존재하지 않습니다.'

    avg_length = round(sum(chunks_lengths)/len(chunks_lengths),1)
    page_counts = Counter(
        chunk.metadata.get('page') for chunk in chunks
    )

    pp('청크 개수:', len(chunks))
    # 청크 문자열 길이의 최솟값, 최댓값, 평균
    pp('length(min/max/avg):', min(chunks_lengths), max(chunks_lengths), avg_length)
    pp('페이지별 청크 수:', dict(page_counts))

    return {
        'setting': title,
        'chunk_count': len(chunks),
        'avg_length': avg_length,
        'page_counts': dict(page_counts)
    }

# 5. 청크 검사
def check_chunks(chunks, documents):
    original_metadata = {
        (doc.metadata['source'], doc.metadata['page'])
        for doc in documents
    }

    for chunk in chunks:
        assert 'source' in chunk.metadata, 'source 누락'
        assert 'page' in chunk.metadata, 'page 누락'
        assert (
            chunk.metadata['source'],
            chunk.metadata['page']
        ) in original_metadata, '원본 메타데이터 불일치'

    pp('메타데이터 검사 완료:', len(chunks))

# 6. summarry 저장
def save_csv(results):
    OUT.parent.mkdir(parents=True, exist_ok=True)

    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(
            f,
            fieldnames=['setting', 'chunk_count', 'avg_length', 'page_counts']
        )
        writer.writeheader()
        writer.writerows(results)

    pp('저장 경로:', str(OUT))

def main():
    # pdf 로드
    pdf_docs = load_pdf()
    # raw데이터 보여주기
    show_museum_data(pdf_docs)

    # 각각의 요약문 출력
    chunks_90, chunks_180 = run_experiment(pdf_docs)
    result_90 = summary(chunks_90,'chunks_90')
    result_180 = summary(chunks_180,'chunks_180')

    # 청크 확인
    check_chunks(chunks_90, pdf_docs)
    check_chunks(chunks_180, pdf_docs)

    # csv로 저장
    save_csv([result_90, result_180])

if __name__==('__main__'):
    main()
