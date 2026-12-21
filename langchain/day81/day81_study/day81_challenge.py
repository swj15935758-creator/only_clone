
# day81_challenge.py
# 주제:[Challenge 과제 — 서비스 장애 보고서 전처리 파이프라인]

# 목적: 강의에서 사용하지 않은 장애 보고서 여러 건을 독립적으로 처리합니다.

# 입력: data/장애보고서_A.txt, _B.txt, _C.txt

# 요구사항:
# 파일명을 오름차순으로 정렬하여 TextLoader로 읽습니다.
# 파일별 metadata에 incident_id, domain='operations'를 추가합니다.
# chunk_size=90, chunk_overlap=15로 분할합니다.
# 청크별 고유 chunk_id와 source, start_index를 유지합니다.
# 비어 있는 청크가 있으면 제외하고, 원본별 청크 개수를 검증합니다.
# 출력: output/incidents_chunks.jsonl 및 output/incidents_report.csv.
# 재실행 시 같은 입력이면 동일한 chunk_id 순서가 유지되도록 구현합니다.

import csv
import json
from collections import Counter
from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from util.print_util import pp

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
OUT = BASE / 'output'

# 1. txt 파일로드
def load_documents():
    files = sorted(DATA.glob('장애보고서_*.txt'))
    documents = []

    assert len(files) > 0, '장애보고서 파일이 없습니다.'

    for file in files:
        loader = TextLoader(str(file), encoding='utf-8')
        docs = loader.load()
        documents.extend(docs)

    return documents

# 2. 컬럼추가
def add_columns(docs):
    for doc in docs:
        doc.metadata['incident_id'] = Path(doc.metadata['source']).stem
        doc.metadata['domain'] = 'operations'

    return docs

# 3. 청크 분할
def split_docs(documents, size=90, overlap=15):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size,
        chunk_overlap=overlap,
        add_start_index=True,
        separators=['\n\n', '\n', ' ', '']
    )
    return splitter.split_documents(documents)

# 4. 청크 필터링 > 공백제거
def filter_chunks(chunks):
    return [
        chunk for chunk in chunks
        if chunk.page_content.strip()
    ]

# 5. 문서별 인덱싱
def add_chunk_id(chunks):
    for idx, chunk in enumerate(chunks, start=1):
        chunk.metadata['chunk_id'] = f'INC-{idx:03d}'

    return chunks

# 6. 요약 집계
def summary(chunks):
    pp('[원본별 청크 집계]')
    pp('전체 청크 개수:', len(chunks))

    counts = Counter(
        chunk.metadata['source'] for chunk in chunks
    )

    results = []

    for source, count in sorted(counts.items()):
        pp(Path(source).name, count)

        results.append({
            'incident_id': Path(source).stem,
            'source': source,
            'chunk_count': count
        })

    return results

# 7. 청크 확인
def check_chunks(chunks, documents):
    assert len(chunks) > 0, '청크가 존재하지 않습니다.'

    original_sources = {
        doc.metadata['source'] for doc in documents
    }

    counts = Counter(
        chunk.metadata['source'] for chunk in chunks
    )

    chunk_ids = []

    for chunk in chunks:
        assert chunk.page_content.strip(), '빈 청크 존재'
        assert 'source' in chunk.metadata, 'source 누락'
        assert 'start_index' in chunk.metadata, 'start_index 누락'
        assert 'incident_id' in chunk.metadata, 'incident_id 누락'
        assert 'chunk_id' in chunk.metadata, 'chunk_id 누락'
        assert chunk.metadata.get('domain') == 'operations', 'domain 오류'
        assert chunk.metadata['source'] in original_sources, '원본 source 불일치'

        chunk_ids.append(chunk.metadata['chunk_id'])

    assert len(chunk_ids) == len(set(chunk_ids)), 'chunk_id 중복'

    for source in original_sources:
        assert counts[source] > 0, f'청크가 없는 원본: {source}'

    assert sum(counts.values()) == len(chunks), '청크 개수 불일치'

    pp('청크 검사 완료')

# 8. 저장
# json 저장
def save_jsonl(chunks):
    OUT.mkdir(parents=True, exist_ok=True)
    file_path = OUT / 'incidents_chunks.jsonl'

    with file_path.open('w', encoding='utf-8') as f:
        for chunk in chunks:
            item = {
                'text': chunk.page_content,
                'metadata': chunk.metadata
            }

            f.write(json.dumps(item, ensure_ascii=False) + '\n')

    pp('JSONL 저장 경로:', str(file_path))

# csv 저장
def save_csv(results):
    OUT.mkdir(parents=True, exist_ok=True)
    file_path = OUT / 'incidents_report.csv'

    with file_path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(
            f,
            fieldnames=['incident_id', 'source', 'chunk_count']
        )
        writer.writeheader()
        writer.writerows(results)

    pp('CSV 저장 경로:', str(file_path))

def main():
    documents = load_documents()# 문서로드
    documents = add_columns(documents)# 컬럼추가
    chunks = split_docs(documents)# 청크 분할
    chunks = filter_chunks(chunks)# 청크 분할
    chunks = add_chunk_id(chunks)# 인덱싱 
    check_chunks(chunks, documents)# 청크 확인
    results = summary(chunks)# summary
    save_jsonl(chunks)# jsonl저장
    save_csv(results)# csv저장

if __name__ == '__main__':
    main()
