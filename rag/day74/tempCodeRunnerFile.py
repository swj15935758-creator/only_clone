# day74_cosine_similary.py
# 코사인 유사도(Cosine Similarity)

import numpy as np

from util.print_util import pp

# 비교할 두개 벡터 정의
a = np.array([1, 2])
b = np.array([2, 3])

# 각 벡터의 내적 계산
dot_product = np.dot(a, b) # 1*2 + 2*3 = 2 + 6 = 8

# 각 벡터의 크기 계산
norm_a = np.linalg.norm(a) # sqrt(1^2 + 2^2) = sqrt(5) = 2.23606797749979
norm_b = np.linalg.norm(b) # sqrt(2^2 + 3^2) = sqrt(13) = 3.605551275463989

# 코사인 유사도 계산
similarity = dot_product / (norm_a * norm_b) # 8 / (2.23606797749979 * 3.605551275463989) = 0.9925833339709303




