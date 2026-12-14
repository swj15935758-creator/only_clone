# day75_basic.py
# 주제: 도서관 규정: 청크 분할과 출처 메타 데이터 점검

import hashlib

from util.print_util import pp

LIBRARY_DOCS = {
    '회원가입': ('도서관 회원가입에는 본인 확인이 필요합니다. '
             '가입 후 모바일 회원증을 발급받을 수 있습니다. '
             '주소와 연락처가 변경되면 내 정보에서 수정합니다. ') * 3,
    '도서대출': ('일반 도서는 한 사람당 5권까지 14일간 빌릴 수 있습니다. '
             '예약자가 없는 도서는 1회에 한해 연장할 수 있습니다. ') * 3,
    '연체규정': ('반납 기한을 넘긴 경우 연체 일수만큼 대출이 제한됩니다. '
             '분실 도서는 동종 도서로 변상하거나 지정 절차를 따릅니다. ') * 3,
}

# 청크 분할 함수
def split_chunks(text, size, overlap):
    if size<=0 or not 0<=overlap<size:
        raise ValueError('청크 사이즈와 오버램 크기를 확인')
    text = ' '.join(text.split()) # 중복 공백 제거
    if not text:
        return []
    step = size - overlap
    return [text[i:i+size]for i in range(0,len(text), step)]

def main():
    for size, overlap in [(80,10), (120,20)]:
        pp(f'조건 size={size}, overlap={overlap}')
        total = 0 # 청크 수

        for source, content in LIBRARY_DOCS.items():
            parts = split_chunks(content, size, overlap)
            total += len(parts)

            for index, part in enumerate(parts, 1):
                key = f'{source}|{size}|{overlap}|{index}'
                chunk_id = hashlib.sha1(key.encode()).hexdigest()[:12] # 64 자리 16진수 만들어 12개만 가져옴
                pp(f'{chunk_id}|{source}|{index}|{len(part)}자')

            pp('전체 청크:',total)

        pp('짧은 청크는 조건을 찾기 쉽지만 문맥이 끊길 수 있습니다.')

if __name__ == '__main__':
    main()