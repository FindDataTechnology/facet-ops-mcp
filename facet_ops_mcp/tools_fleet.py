"""fleet 面十一工具（facet_fleet_*）：薄包谦面团队组织路由 /api/fleets*。

organize-only 纪律（openspec: expose-facet-fleet-ops-tools / facet-fleet-plane）：
只组织，不执行——不派发回合、不启停执行进程、不读跨域运行事实的写口。
写操作与 UI 同一服务端实现；工具只薄转发，另写一套组织逻辑是不允许的。

Bearer 从进站 MCP 请求取（get_http_request 原始头，同 tools_market 的坑）。
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from .client import RegistryClient, RegistryError

_DISCIPLINE = "只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"


def _current_bearer() -> str | None:
    try:
        from fastmcp.server.dependencies import get_http_request
    except ImportError:
        return None
    req = get_http_request()
    if req is None:
        return None
    auth = (req.headers.get("Authorization") or req.headers.get("authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    return None


def register(mcp: FastMCP, client: RegistryClient) -> None:
    async def _call(method: str, path: str, body: Any | None = None) -> Any:
        return await client.request(method, path, bearer=_current_bearer(), json_body=body)

    @mcp.tool
    async def facet_fleet_list() -> Any:
        """列出我可见的团队（GET /api/fleets）。空结果如实为空。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("GET", "/api/fleets")

    @mcp.tool
    async def facet_fleet_read(id: str) -> Any:
        """读团队详情（GET /api/fleets/{id}）——含岗位树与编排边。越权应答 404，不泄露存在。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("GET", f"/api/fleets/{id}")

    @mcp.tool
    async def facet_fleet_create(fleet: dict[str, Any]) -> Any:
        """创建团队草稿（POST /api/fleets）。fleet 为服务端组织契约的薄转发载荷（name 等），
        校验失败 422 如实透传。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("POST", "/api/fleets", fleet)

    @mcp.tool
    async def facet_fleet_from_pack(packId: str, options: dict[str, Any] | None = None) -> Any:
        """从已发布 pack 铸队（POST /api/fleets/from-pack）——幂等，与 UI「部署团队」同一实现。
        不做 rebuild/reset（破坏性重建不给 agent）。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        body: dict[str, Any] = {"packId": packId, **(options or {})}
        return await _call("POST", "/api/fleets/from-pack", body)

    @mcp.tool
    async def facet_fleet_member_add(id: str, member: dict[str, Any]) -> Any:
        """新增岗位（POST /api/fleets/{id}/members）；member 含父岗等字段，薄转发。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("POST", f"/api/fleets/{id}/members", member)

    @mcp.tool
    async def facet_fleet_member_update(
        id: str, memberId: str, patch: dict[str, Any], expectUpdatedAt: str | None = None
    ) -> Any:
        """更新岗位（PATCH /api/fleets/{id}/members/{memberId}）。传 expectUpdatedAt 走乐观锁，
        冲突 409 如实透传——先读团队再写。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        body = dict(patch)
        if expectUpdatedAt:
            body["expectUpdatedAt"] = expectUpdatedAt
        return await _call("PATCH", f"/api/fleets/{id}/members/{memberId}", body)

    @mcp.tool
    async def facet_fleet_member_remove(id: str, memberId: str) -> Any:
        """移除岗位（DELETE /api/fleets/{id}/members/{memberId}）——破坏性，先确认。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("DELETE", f"/api/fleets/{id}/members/{memberId}")

    @mcp.tool
    async def facet_fleet_edge_add(id: str, edge: dict[str, Any]) -> Any:
        """新增编排边（POST /api/fleets/{id}/edges）——kind 仅 handoff/dispatch，服务端校验。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("POST", f"/api/fleets/{id}/edges", edge)

    @mcp.tool
    async def facet_fleet_edge_remove(id: str, edgeId: str) -> Any:
        """删除编排边（DELETE /api/fleets/{id}/edges/{edgeId}）——破坏性，先确认。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("DELETE", f"/api/fleets/{id}/edges/{edgeId}")

    @mcp.tool
    async def facet_fleet_answer_decision(id: str, decisionId: str, answer: dict[str, Any]) -> Any:
        """答复决策项（POST /api/fleets/{id}/decisions/{decisionId}/answer）——转达语义：
        效果经既有决策车道发生，本工具不执行任何本地动作。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("POST", f"/api/fleets/{id}/decisions/{decisionId}/answer", answer)

    @mcp.tool
    async def facet_fleet_delete(id: str) -> Any:
        """删除团队（DELETE /api/fleets/{id}）——**破坏性，不可撤销**；调用前必须先读并确认。

只组织不执行：本工具只改团队结构，不派发回合、不启停执行进程。"""
        return await _call("DELETE", f"/api/fleets/{id}")
