"""PR Excel export (owner, 2026-12-01): one bold row per requisition with its approvers and their comments, then its
lines grouped under it (outline level 1), each carrying the PR number."""
from datetime import date, datetime, timezone
from io import BytesIO

from openpyxl import load_workbook

from app.auth.jwt_handler import create_access_token
from app.modules.main.models.user import User
from app.modules.p2p.models.p2p_request import P2PRequest
from app.modules.p2p.models.p2p_request_approval import P2PRequestApproval
from app.modules.p2p.models.p2p_request_attachment import P2PRequestAttachment
from app.modules.p2p.models.p2p_request_item import P2PRequestItem

API = "/api/v1/p2p/requests/export"
GRANTS = ["p2p:purchase_requisitions:view", "p2p:purchase_requisitions:export", "p2p:purchase_requisitions.all_requisitions:view"]


def test_export_has_pr_row_then_its_lines(client, db):
    u = User(email="exp.detail@premnathrail.com", name="Ravi", role="user", is_active=True, granular_permissions=GRANTS)
    db.add(u)
    db.commit()
    pr = P2PRequest(p2p_number="P2P-EXP-0001", category_code="RAW", request_date=date.today(), status="approved",
                    requested_by_id=u.id, project_label="PEW-84", remarks="urgent job")
    db.add(pr)
    db.flush()
    a = P2PRequestItem(p2p_request_id=pr.id, item_name="Copper cable", quantity=2, unit="MTR")
    b = P2PRequestItem(p2p_request_id=pr.id, item_name="Bolt M12", quantity=50, unit="NOS")
    db.add_all([a, b])
    db.flush()
    db.add(P2PRequestApproval(p2p_request_id=pr.id, role="department_head", approver_id=u.id, approver_name="Samiran",
                              approved_at=datetime.now(timezone.utc), comment="ok go ahead"))
    db.add(P2PRequestAttachment(p2p_request_id=pr.id, item_id=a.id, filename="cable-spec.pdf"))
    db.commit()

    tok = create_access_token({"sub": str(u.id), "email": u.email, "role": u.role})
    r = client.get(API, headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200, r.text
    ws = load_workbook(BytesIO(r.content)).active
    head = [c.value for c in ws[1]]
    col = {h: i for i, h in enumerate(head)}
    rows = [[c.value for c in row] for row in ws.iter_rows(min_row=2)]
    assert len(rows) == 3  # the requisition, then its 2 lines
    pr_row, l1, l2 = rows
    assert pr_row[col["PR No."]] == "P2P-EXP-0001" and pr_row[col["Line"]] == "2 line(s)"
    assert "Samiran" in pr_row[col["Approvers"]] and "Approved" in pr_row[col["Approvers"]]
    assert "ok go ahead" in pr_row[col["Approval Comments"]] and pr_row[col["Remarks"]] == "urgent job"
    assert pr_row[col["Item"]] in (None, "")
    assert [l1[col["Item"]], l2[col["Item"]]] == ["Copper cable", "Bolt M12"]
    assert l1[col["PR No."]] == "P2P-EXP-0001" and l1[col["Line Attachments"]] == "cable-spec.pdf"
    assert ws.row_dimensions[3].outline_level == 1 and ws.row_dimensions[2].outline_level == 0
