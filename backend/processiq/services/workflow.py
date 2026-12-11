"""Pure transition policy, reused inside row-locked persistence transactions."""
from processiq.security import Principal, require_role

TEMPLATES = {
    "delay": "Delayed item investigation",
    "rework": "Repeated invoice correction review",
    "approval": "Synthetic approval-policy review",
    "variant": "Unusual process variant review",
    "supplier": "Supplier-related delay analysis",
    "evidence": "Missing transaction evidence review",
}
TRANSITIONS = {
    ("draft", "submit"): "pending_approval",
    ("pending_approval", "approve"): "approved",
    ("pending_approval", "reject"): "rejected",
    ("approved", "simulate"): "simulated",
}


def transition(status: str, action: str, actor: Principal, creator_id: str):
    require_role(actor, {"manager", "admin"} if action in {"approve", "reject", "simulate"} else {"analyst", "manager", "admin"})
    if action in {"approve", "reject"} and actor.user_id == creator_id:
        raise PermissionError("Independent reviewer required")
    if action == "submit" and actor.user_id != creator_id and actor.role != "admin":
        raise PermissionError("Only the draft owner may submit")
    try:
        return TRANSITIONS[(status, action)]
    except KeyError as exc:
        raise ValueError("Invalid workflow transition") from exc
