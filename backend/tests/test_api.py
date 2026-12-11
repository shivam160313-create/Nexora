"""End-to-end API integration tests for all NEXORA backend modules."""

import json

from fastapi.testclient import TestClient


def test_chat_conversation_persistence_and_sse(test_client: TestClient) -> None:
    """Create conversation, stream message via SSE, verify SQLite persistence across requests."""
    # 1. Create conversation
    create_res = test_client.post(
        "/api/v1/conversations",
        json={"title": "Test EC2 Audit", "language": "en"},
    )
    assert create_res.status_code == 201
    conv = create_res.json()
    cid = conv["id"]
    assert conv["title"] == "Test EC2 Audit"

    # 2. Send message & consume SSE stream
    with test_client.stream(
        "POST",
        f"/api/v1/conversations/{cid}/messages",
        json={"content": "Show me all running EC2 instances", "language": "en"},
    ) as stream_res:
        assert stream_res.status_code == 200
        raw_body = stream_res.read().decode("utf-8")

    assert "data: " in raw_body
    events = [
        json.loads(line[6:])
        for line in raw_body.splitlines()
        if line.startswith("data: ")
    ]
    assert any(e["type"] == "text" for e in events)
    assert any(e["type"] == "done" for e in events)

    # 3. Fetch persisted messages
    msgs_res = test_client.get(f"/api/v1/conversations/{cid}/messages")
    assert msgs_res.status_code == 200
    msgs = msgs_res.json()
    assert len(msgs) == 2
    assert msgs[0]["role"] == "user"
    assert msgs[1]["role"] == "assistant"
    assert msgs[1]["metadata"]["isMock"] is True

    # 4. Update & delete conversation
    patch_res = test_client.patch(f"/api/v1/conversations/{cid}", json={"title": "Renamed Session"})
    assert patch_res.status_code == 200
    assert patch_res.json()["title"] == "Renamed Session"

    del_res = test_client.delete(f"/api/v1/conversations/{cid}")
    assert del_res.status_code == 204


def test_high_risk_approval_flow(test_client: TestClient) -> None:
    """Verify HIGH-risk chat command yields plan + approval token and executes on approval."""
    cid = test_client.post("/api/v1/conversations", json={"language": "en"}).json()["id"]
    with test_client.stream(
        "POST",
        f"/api/v1/conversations/{cid}/messages",
        json={"content": "Create a new EC2 instance", "language": "en"},
    ) as stream_res:
        assert stream_res.status_code == 200
        raw_body = stream_res.read().decode("utf-8")

    plan_events = [
        json.loads(line[6:])
        for line in raw_body.splitlines()
        if line.startswith("data: ") and json.loads(line[6:])["type"] == "plan"
    ]
    assert len(plan_events) == 1
    token = plan_events[0]["metadata"]["approval_token"]
    assert token

    approve_res = test_client.post(
        "/api/v1/tools/approve",
        json={"approval_token": token, "approved": True},
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["success"] is True


def test_resources_crud_and_sync(test_client: TestClient) -> None:
    """Verify cloud resources list, sync, simulated create, update, and delete."""
    # Auto-populates on list
    res_list = test_client.get("/api/v1/resources")
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 5

    # Summary
    summary = test_client.get("/api/v1/resources/summary")
    assert summary.status_code == 200
    assert summary.json()["total_resources"] >= 5

    # Create simulated resource
    created = test_client.post(
        "/api/v1/resources",
        json={"name": "demo-app-node", "resource_type": "ec2", "region": "us-east-1"},
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    # Update status
    updated = test_client.patch(f"/api/v1/resources/{rid}", json={"status": "stopped"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "stopped"

    # Metrics
    metrics = test_client.get(f"/api/v1/resources/{rid}/metrics")
    assert metrics.status_code == 200
    assert len(metrics.json()) > 0

    # Delete
    deleted = test_client.delete(f"/api/v1/resources/{rid}")
    assert deleted.status_code == 200


def test_terraform_workflow_and_deployments(test_client: TestClient) -> None:
    """Verify Terraform generate, validate, plan, simulated apply, deployments, and rollback."""
    gen = test_client.post(
        "/api/v1/terraform/generate",
        json={"description": "Create an EC2 instance with S3 bucket", "region": "us-east-1"},
    )
    assert gen.status_code == 200
    files = gen.json()["files"]
    assert len(files) >= 1

    val = test_client.post("/api/v1/terraform/validate", json={"files": files})
    assert val.status_code == 200
    assert val.json()["valid"] is True

    plan = test_client.post("/api/v1/terraform/plan", json={"files": files})
    assert plan.status_code == 200
    assert "Plan:" in plan.json()["plan_output"]

    scan = test_client.post("/api/v1/terraform/scan", json={"files": files})
    assert scan.status_code == 200
    assert "overall_score" in scan.json()

    applied = test_client.post(
        "/api/v1/terraform/apply",
        json={"files": files, "name": "test-stack", "region": "us-east-1"},
    )
    assert applied.status_code == 201
    dep_id = applied.json()["id"]
    assert applied.json()["status"] == "success"

    deps = test_client.get("/api/v1/terraform/deployments")
    assert deps.status_code == 200
    assert any(d["id"] == dep_id for d in deps.json())

    rb = test_client.post(f"/api/v1/terraform/deployments/{dep_id}/rollback")
    assert rb.status_code == 200
    assert rb.json()["status"] == "rolled_back"


def test_security_costs_audit_settings_voice(test_client: TestClient) -> None:
    """Verify Security, Costs, Audit, Settings, and Voice endpoints."""
    # Security
    assert test_client.get("/api/v1/security/scan").status_code == 200
    assert test_client.get("/api/v1/security/summary").status_code == 200
    assert test_client.get("/api/v1/security/score").status_code == 200
    assert test_client.post("/api/v1/security/findings/SEC-001/remediate").status_code == 200

    # Costs
    assert test_client.get("/api/v1/costs/summary").status_code == 200
    assert test_client.get("/api/v1/costs/breakdown").status_code == 200
    assert test_client.get("/api/v1/costs/trends").status_code == 200
    assert test_client.get("/api/v1/costs/recommendations").status_code == 200
    assert test_client.post("/api/v1/costs/estimate", json={"description": "EC2 and RDS"}).status_code == 200

    # Settings
    cfg = test_client.get("/api/v1/settings/config")
    assert cfg.status_code == 200
    upd = test_client.put("/api/v1/settings/config", json={"language": "hi", "theme": "dark"})
    assert upd.status_code == 200
    assert upd.json()["current_language"] == "hi"

    # Voice
    assert test_client.get("/api/v1/voice/config").status_code == 200
    assert test_client.get("/api/v1/voice/providers").status_code == 200
    assert test_client.post("/api/v1/voice/session", json={"language": "en"}).status_code == 200

    # Audit logs (should contain entries from the operations above)
    audit = test_client.get("/api/v1/audit/logs")
    assert audit.status_code == 200
    assert audit.json()["total"] >= 2
