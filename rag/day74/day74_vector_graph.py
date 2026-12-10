# day74_vector_graph.py
# 벡터 그래프 시각화

import numpy as np

import matplotlib.pyplot as plt

from util.print_util import pp

# 비교할 벡터 생성
a = np.array([1, 2])
b = np.array([2, 3])
c = np.array([3, 0])

plt.figure(figsize=(7, 7))

plt.quiver(
    0,  # 시작 X 좌표
    0,  # 시작 Y 좌표
    a[0],  # u (벡터의 X 성분 이동량)
    a[1],  # v (벡터의 Y 성분 이동량)
    angles="xy",  # 벡터의 각도를 XY 평면 기준으로 설정
    scale_units="xy",  # 벡터의 길이를 XY 평면 단위로 설정
    scale=1,  # 벡터의 길이 비율을 1로 설정
    color="blue",  # 벡터 색상 설정
    label="Vector A"  # 벡터 A에 대한 레이블 설정(범례)
)

plt.quiver(
    0,  # 시작 X 좌표
    0,  # 시작 Y 좌표
    b[0],  # u (벡터의 X 성분 이동량)
    b[1],  # v (벡터의 Y 성분 이동량)
    angles="xy",  # 벡터의 각도를 XY 평면 기준으로 설정
    scale_units="xy",  # 벡터의 길이를 XY 평면 단위로 설정
    scale=1,  # 벡터의 길이 비율을 1로 설정
    color="green",  # 벡터 색상 설정
    label="Vector B"  # 벡터 B에 대한 레이블 설정(범례)
)

plt.quiver(
    0,  # 시작 X 좌표
    0,  # 시작 Y 좌표
    c[0],  # u (벡터의 X 성분 이동량)
    c[1],  # v (벡터의 Y 성분 이동량)
    angles="xy",  # 벡터의 각도를 XY 평면 기준으로 설정
    scale_units="xy",  # 벡터의 길이를 XY 평면 단위로 설정
    scale=1,  # 벡터의 길이 비율을 1로 설정
    color="red",  # 벡터 색상 설정
    label="Vector C"  # 벡터 C에 대한 레이블 설정(범례)
)

plt.xlim(-1, 4)
plt.ylim(-1, 4)

plt.axis("equal")  # X축과 Y축의 비율을 동일하게 설정

plt.title("Vector Similarity Graph")  # 그래프 제목 설정
plt.xlabel("Dimension 1")
plt.ylabel("Dimension 2")
plt.grid(True)
plt.legend()
plt.show()

# 벡터 간의 코사인 유사도 계산
def cosine_similarity(vec1, vec2):
    dot_product = np.dot(vec1, vec2) # 내적 계산
    norm_vec1 = np.linalg.norm(vec1) # 벡터 1의 크기 계산
    norm_vec2 = np.linalg.norm(vec2) # 벡터 2의 크기 계산
    similarity = dot_product / (norm_vec1 * norm_vec2) # 코사인 유사도 계산
    return similarity

# 벡터 A와 B의 코사인 유사도 계산
similarity_ab = cosine_similarity(a, b)
pp(f"코사인유사도(A,B): {similarity_ab:.4f}")

# 벡터 A와 C의 코사인 유사도 계산
similarity_ac = cosine_similarity(a, c)
pp(f"코사인유사도(A,C): {similarity_ac:.4f}")

# 벡터 B와 C의 코사인 유사도 계산
similarity_bc = cosine_similarity(b, c)
pp(f"코사인유사도(B,C): {similarity_bc:.4f}")
