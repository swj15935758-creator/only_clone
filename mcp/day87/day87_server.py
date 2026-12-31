# day87_server.py
# MCP 서버: 조회만 허용하는 교육용 도구 2개
# 설치: python -m pip install mcp==1.29.0~~~

from mcp.server.fastmcp import FastMCP  # MCP Python SDK v1

mcp = FastMCP("aihuman-policy")  # 서버 인스턴스

POLICIES = {  # 교육용 가상 사내 규정
    "재택근무": "재택근무는 근무일 기준 2일 전에 신청합니다.",
    "교육비": "교육비는 연간 최대 30만원까지 지원합니다.",
    "출장": "출장 전 부서장의 승인을 받아야 합니다.",
}


@mcp.tool()
def get_policy(topic: str) -> str:
    """재택근무, 교육비, 출장 중 지정한 주제의 사내 규정을 조회합니다."""
    return POLICIES.get(topic.strip(), "해당 규정이 없습니다.")  # 허용된 항목만 조회


@mcp.tool()
def add(a: int, b: int) -> int:
    """두 정수를 더합니다."""
    return a + b  # 안전한 계산만 수행


if __name__ == "__main__":
    # stdout은 MCP 프로토콜 통신 전용 (일반 print 로그 금지)
    mcp.run(transport="stdio")
