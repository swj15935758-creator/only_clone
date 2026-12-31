# day87_client.py
# MCP Client: LLM 없이 서버 연결을 확인

import asyncio  # 비동기 실행
import sys
from pathlib import Path

from mcp.client.stdio import stdio_client  # 표준 입출력 통신

from mcp import ClientSession, StdioServerParameters  # MCP 연결

SERVER = Path(__file__).resolve().with_name("day87_server.py")  # 서버 경로


async def main():
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])  # 서버 시작
    async with stdio_client(params) as (read, write):  # 통신 채널
        async with ClientSession(read, write) as session:  # MCP 세션
            await session.initialize()  # 초기 연결
            tools = await session.list_tools()  # 도구 목록 조회
            for tool in tools.tools:
                print(tool.name, tool.inputSchema)  # 이름 및 입력 스키마
            result = await session.call_tool("get_policy", {"topic": "교육비"})  # 직접 호출
            for item in result.content:
                print(getattr(item, "text", str(item)))  # 결과 출력


if __name__ == "__main__":
    asyncio.run(main())  # 비동기 함수 실행
