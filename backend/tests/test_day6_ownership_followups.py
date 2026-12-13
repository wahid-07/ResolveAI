from datetime import datetime, timedelta, timezone
from tests.conftest import make_user


def test_scenario_5_and_6_blockers_followups_verification_and_reopen(client, db_session):
    reporter, rep_token = make_user(
        db_session, name="Reporter", email="rep_d6@example.com", role="user"
    )
    dev, dev_token = make_user(
        db_session, name="Developer", email="dev_d6@example.com", role="developer"
    )
    _, admin_token = make_user(
        db_session, name="Admin", email="adm_d6@example.com", role="admin"
    )

    issue_id = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {rep_token}"},
        json={
            "title": "Collection dashboard wrong numbers",
            "description": "Still showing wrong total.",
            "issue_type": "bug",
        },
    ).json()["id"]

    # Assign developer via Admin
    assert (
        client.patch(
            f"/api/v1/issues/{issue_id}/ownership",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"assigned_to": str(dev.id), "status": "in_progress"},
        ).status_code
        == 200
    )

    # Scenario 5: Blocker & persistent follow-up
    blocker = client.post(
        f"/api/v1/issues/{issue_id}/blockers",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "blocker_type": "pending_approval",
            "description": "Waiting for compliance sign-off",
            "owner_id": str(dev.id),
        },
    )
    assert blocker.status_code == 201
    blocker_id = blocker.json()["id"]

    # Ownership summary reflects blocker
    own = client.get(
        f"/api/v1/issues/{issue_id}/ownership",
        headers={"Authorization": f"Bearer {rep_token}"},
    ).json()
    assert own["open_blockers_count"] == 1

    # Schedule follow-up (due now) & verify duplicate prevention
    due_now = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    fu1 = client.post(
        "/api/v1/follow-ups",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "issue_id": issue_id,
            "recipient_id": str(dev.id),
            "follow_up_type": "blocker_reminder",
            "reason": "Compliance sign-off pending",
            "due_at": due_now,
        },
    )
    assert fu1.status_code == 201
    fu_id = fu1.json()["id"]

    # Duplicate returns existing follow-up
    fu_dup = client.post(
        "/api/v1/follow-ups",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "issue_id": issue_id,
            "recipient_id": str(dev.id),
            "follow_up_type": "blocker_reminder",
            "reason": "Compliance sign-off pending",
            "due_at": due_now,
        },
    )
    assert fu_dup.json()["id"] == fu_id

    # Execute due follow-ups -> creates notification & increments attempt_count
    executed = client.post(
        "/api/v1/follow-ups/run-due",
        headers={"Authorization": f"Bearer {dev_token}"},
    ).json()
    assert len(executed) == 1
    assert executed[0]["attempt_count"] == 1
    assert executed[0]["status"] == "sent"

    notifs = client.get(
        "/api/v1/notifications",
        headers={"Authorization": f"Bearer {dev_token}"},
    ).json()
    assert len(notifs) >= 1

    # Complete follow-up & resolve blocker
    assert (
        client.post(
            f"/api/v1/follow-ups/{fu_id}/complete",
            headers={"Authorization": f"Bearer {dev_token}"},
        ).json()["status"]
        == "completed"
    )
    assert (
        client.post(
            f"/api/v1/blockers/{blocker_id}/resolve",
            headers={"Authorization": f"Bearer {dev_token}"},
        ).json()["status"]
        == "resolved"
    )

    # Scenario 6: Resolution verification & Reopening
    req_ver = client.post(
        f"/api/v1/issues/{issue_id}/verification",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "action": "request",
            "resolution_summary": "Updated filter to collected only.",
            "validation_evidence": "Sandbox pytest passed",
        },
    )
    assert req_ver.status_code == 200
    assert req_ver.json()["outcome"] == "awaiting_requester"

    # Developer cannot reopen on behalf of requester
    assert (
        client.post(
            f"/api/v1/issues/{issue_id}/reopen",
            headers={"Authorization": f"Bearer {dev_token}"},
            json={"feedback": "Unauthorized reopen"},
        ).status_code
        == 403
    )

    # Original requester reports problem still exists -> Issue REOPENED
    reopen = client.post(
        f"/api/v1/issues/{issue_id}/reopen",
        headers={"Authorization": f"Bearer {rep_token}"},
        json={"feedback": "The dashboard is still showing incorrect numbers."},
    )
    assert reopen.status_code == 200
    assert reopen.json()["outcome"] == "not_resolved"

    issue_after = client.get(
        f"/api/v1/issues/{issue_id}",
        headers={"Authorization": f"Bearer {rep_token}"},
    ).json()
    assert issue_after["status"] == "reopened"


def test_followup_creation_blocks_unauthorized_cross_user_access(client, db_session):
    owner, owner_token = make_user(
        db_session, name="FU Owner", email="fu_owner@example.com", role="user"
    )
    other, other_token = make_user(
        db_session, name="FU Other", email="fu_other@example.com", role="user"
    )
    dev, dev_token = make_user(
        db_session, name="FU Dev", email="fu_dev@example.com", role="developer"
    )

    issue = client.post(
        "/api/v1/issues",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "title": "Owner private issue",
            "description": "Testing follow-up authorization boundaries.",
            "issue_type": "bug",
            "priority": "medium",
        },
    ).json()

    # Normal user cannot schedule follow-up on another user's issue
    res_other_issue = client.post(
        "/api/v1/follow-ups",
        headers={"Authorization": f"Bearer {other_token}"},
        json={
            "issue_id": issue["id"],
            "recipient_id": str(other.id),
            "follow_up_type": "status_check",
            "reason": "Cross-user follow-up probe",
        },
    )
    assert res_other_issue.status_code == 403

    # Normal user cannot schedule follow-up targeting another recipient
    res_other_recipient = client.post(
        "/api/v1/follow-ups",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "issue_id": issue["id"],
            "recipient_id": str(other.id),
            "follow_up_type": "status_check",
            "reason": "Target other user",
        },
    )
    assert res_other_recipient.status_code == 403

    # Owner CAN schedule follow-up for themselves on their own issue
    res_self = client.post(
        "/api/v1/follow-ups",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "issue_id": issue["id"],
            "recipient_id": str(owner.id),
            "follow_up_type": "status_check",
            "reason": "Self reminder",
        },
    )
    assert res_self.status_code == 201

    # Unassigned developer cannot schedule follow-up on owner's issue
    res_unassigned_dev = client.post(
        "/api/v1/follow-ups",
        headers={"Authorization": f"Bearer {dev_token}"},
        json={
            "issue_id": issue["id"],
            "recipient_id": str(owner.id),
            "follow_up_type": "status_check",
            "reason": "Unassigned dev probe",
        },
    )
    assert res_unassigned_dev.status_code == 403
