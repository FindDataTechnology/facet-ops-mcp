"""fleet 面接线测试：路径/方法/载荷薄转发 + 缺凭据不触上游。"""

from __future__ import annotations

import pytest
from fastmcp import Client, FastMCP

import facet_ops_mcp.tools_fleet as tf
from facet_ops_mcp.client import RegistryClient, RegistryError


class FakeClient:
    def __init__(self, result=None, error=None):
        self.calls = []
        self.result = result
        self.error = error

    async def request(self, method, path, *, bearer, params=None, json_body=None):
        self.calls.append({"method": method, "path": path, "bearer": bearer, "json_body": json_body})
        if self.error:
            raise self.error
        return self.result


def _server():
    mcp = FastMCP("facet-fleet-mcp")
    client = FakeClient(result={"ok": True})
    tf.register(mcp, client)
    return mcp, client


@pytest.mark.asyncio
async def test_fleet_tools_forward_paths(monkeypatch):
    monkeypatch.setattr(tf, "_current_bearer", lambda: "app-token")
    mcp, client = _server()
    async with Client(mcp) as c:
        await c.call_tool("facet_fleet_list", {})
        await c.call_tool("facet_fleet_read", {"id": "f1"})
        await c.call_tool("facet_fleet_create", {"fleet": {"name": "x"}})
        await c.call_tool("facet_fleet_from_pack", {"packId": "p1"})
        await c.call_tool("facet_fleet_member_add", {"id": "f1", "member": {"role": "editor"}})
        await c.call_tool("facet_fleet_member_update", {"id": "f1", "memberId": "m1", "patch": {"role": "lead"}, "expectUpdatedAt": "t0"})
        await c.call_tool("facet_fleet_member_remove", {"id": "f1", "memberId": "m1"})
        await c.call_tool("facet_fleet_edge_add", {"id": "f1", "edge": {"kind": "handoff"}})
        await c.call_tool("facet_fleet_edge_remove", {"id": "f1", "edgeId": "e1"})
        await c.call_tool("facet_fleet_answer_decision", {"id": "f1", "decisionId": "d1", "answer": {"choice": "a"}})
        await c.call_tool("facet_fleet_delete", {"id": "f1"})
    calls = [(x["method"], x["path"]) for x in client.calls]
    assert calls == [
        ("GET", "/api/fleets"),
        ("GET", "/api/fleets/f1"),
        ("POST", "/api/fleets"),
        ("POST", "/api/fleets/from-pack"),
        ("POST", "/api/fleets/f1/members"),
        ("PATCH", "/api/fleets/f1/members/m1"),
        ("DELETE", "/api/fleets/f1/members/m1"),
        ("POST", "/api/fleets/f1/edges"),
        ("DELETE", "/api/fleets/f1/edges/e1"),
        ("POST", "/api/fleets/f1/decisions/d1/answer"),
        ("DELETE", "/api/fleets/f1"),
    ]
    assert client.calls[5]["json_body"]["expectUpdatedAt"] == "t0"
    assert all(c["bearer"] == "app-token" for c in client.calls)


@pytest.mark.asyncio
async def test_fleet_surface_exposes_no_forbidden_route(monkeypatch):
    """边界自证：不暴露 PATCH state / rebuild / reset / export，也无单工具直调这些路径。"""
    from facet_ops_mcp.config import Settings
    from facet_ops_mcp.server import create_server

    monkeypatch.setattr(tf, "_current_bearer", lambda: "app-token")
    mcp = create_server(Settings(face="fleet"))
    runtime = {t.name for t in await mcp.list_tools()}
    assert runtime == {
        "facet_fleet_list", "facet_fleet_read", "facet_fleet_create", "facet_fleet_from_pack",
        "facet_fleet_member_add", "facet_fleet_member_update", "facet_fleet_member_remove",
        "facet_fleet_edge_add", "facet_fleet_edge_remove", "facet_fleet_answer_decision",
        "facet_fleet_delete",
    }
    tools = {t.name: t for t in await mcp.list_tools()}
    forbidden = ("rebuild", "reset", "export", "state")
    assert sorted(n for n in runtime if any(f in n for f in forbidden)) == []
    # organize-only 纪律逐工具写死在描述里
    assert all("只组织不执行" in tools[n].description for n in runtime)


@pytest.mark.asyncio
async def test_missing_credential_never_touches_upstream(monkeypatch):
    monkeypatch.setattr(tf, "_current_bearer", lambda: None)
    mcp = FastMCP("facet-fleet-mcp")
    client = RegistryClient("http://unused.invalid")
    tf.register(mcp, client)
    async with Client(mcp) as c:
        with pytest.raises(Exception) as exc:
            await c.call_tool("facet_fleet_list", {})
    assert "missing_credential" in str(exc.value)
    await client.aclose()
