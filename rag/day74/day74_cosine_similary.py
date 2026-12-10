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

# 부동소수점 계산 오차 방지
similarity = np.clip(similarity, -1.0, 1.0)

# pp(similarity) # 0.9925833339709303

# 두 벡터 사이의 각도 계산
# 라디안 각도 = arccos(코사인유사도)
# np.degrees() 라이안 > 도 변환
angle = np.degrees(np.arccos(similarity)) # arccos(0.9925833339709303) = 7.125016348901798
# pp(angle) # 7.125016348901798
pp(np.arccos(similarity)) # 0.1243781093945462

# 유클리드 거리 계산
distance = np.linalg.norm(a - b) # sqrt((1-2)^2 + (2-3)^2) = sqrt(1 + 1) = sqrt(2) = 1.4142135623730951
# pp(distance) # 1.4142135623730951

# 결과 출력
pp(f"벡터 a: {a}")
pp(f"벡터 b: {b}")
pp(f"내적 b: {dot_product}")
pp(f"벡터 a 크기: {norm_a}")
pp(f"벡터 b 크기: {norm_b}")
pp(f"코사인 유사도: {similarity}")
pp(f"두 벡터 사이의 각도: {angle}도")
pp(f"유클리드 거리: {distance}")