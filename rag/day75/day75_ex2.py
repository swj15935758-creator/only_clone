# day75_ex2.py
# 의미 임베딩 코사인 유사도 시각화

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import matplotlib.pyplot as plt
from util.print_util import pp, up

model = SentenceTransformer(
    'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
)

# 검색 대상 문서
documents = [
    "강아지는 사람과 함께 생활하는 반려동물이다.",
    "고양이는 집에서 기르는 동물이다.",
    "자동차는 도로를 이동하는 교통수단이다.",
    "파이썬은 인공지능 개발에 활용된다.",
    "반려견은 사람과 정서적 교감을 나눈다."
]

query = '사람이 집에서 기르는 애완동물'

document_vectors = model.encode(documents)

query_vector = model.encode(query)

pp('문서 벡터 Shape: ', document_vectors.shape)
pp('질문 벡터 Shape: ', query_vector.shape)
pp('문서 벡터 일부: ', document_vectors[0][:10])

scores = cosine_similarity([query_vector], document_vectors)[0]

indices = np.argsort(scores)[::-1]

for index in indices:
    pp(f'{scores[index]:.4f} | {documents[index]}')

labels = [f'document {i+1}' for i in range(len(documents))]

plt.figure(figsize=(9, 5))
plt.barh(labels, scores)
plt.title('Semantic Similarity')
plt.xlabel('Cosine Similarity')
plt.ylabel('documents')
plt.grid(axis='x', alpha=0.3)
plt.savefig('cosine_similarity.png')
plt.tight_layout()
plt.show()

up(5)

















