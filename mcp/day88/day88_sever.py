# day88_server.py
# FastMCP를 사용한 MCP 서버: HTTP로 연결

import argparse  # 명령행 인자 처리
import json
from ipaddress import AddressValueError, IPv4Address  # IPv4 주소 검사
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings  # 전송 보안 설정

BASE = Path(__file__).resolve().parent
DATA_PATH = BASE / 'data' / 'policies.json'

mcp = FastMCP('day88-policy-mcp-server')


@mcp.tool()
def add(a: int, b: int) -> int:
    '''두 정수의 합을 반환'''
    return a + b


@mcp.tool()
def search_policy(keyword: str) -> str:
    '''회사 규정에서 제목 또는 본문에 키워드가 있는 항목을 검색'''
    keyword = keyword.strip()
    if not keyword:
        raise ValueError('검색어를 입력하세요.')

    policies = json.loads(DATA_PATH.read_text(encoding='utf-8'))
    matches = [
        policy for policy in policies
        if keyword.lower() in (policy['title'] + ' ' + policy['content']).lower()
    ]

    if not matches:
        return '일치하는 규정이 없습니다.'

    return '\n'.join(
        f"[{policy['id']}] {policy['title']}: {policy['content']}"
        for policy in matches
    )


def main():
    parser = argparse.ArgumentParser(description='day88 MCP 서버 실행')
    parser.add_argument('--host', default='192.168.12.107', help='서버를 실행할 IPv4 주소')
    parser.add_argument('--port', type=int, default=8000, help='MCP 서버 포트 번호')
    args = parser.parse_args()

    try:
        host = IPv4Address(args.host)
    except AddressValueError:
        parser.error('올바른 IPv4 주소를 입력해 주세요.')

    if host.is_unspecified or host.is_multicast:
        parser.error('0.0.0.0이나 멀티캐스트 주소 대신 실제 IPv4 주소를 입력해 주세요.')

    if not 1 <= args.port <= 65535:
        parser.error('포트 번호는 1~65535 이내의 값이어야 합니다.')

    mcp.settings.host = str(host)
    mcp.settings.port = args.port
    mcp.settings.transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[f'{host}:{args.port}'],
        allowed_origins=[f'http://{host}:{args.port}'],
    )

    print(f'서버 주소: http://{host}:{args.port}/mcp')
    mcp.run(transport='streamable-http')


if __name__ == '__main__':
    main()