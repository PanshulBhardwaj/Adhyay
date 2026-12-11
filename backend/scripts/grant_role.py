"""Grant a role from the server shell (the only way roles are ever assigned).
Usage: python -m scripts.grant_role <user-uuid> admin"""
import sys
import uuid

from app.core.audit import audit
from app.core.db import session_factory
from app.models import User, UserRole

if __name__ == "__main__":
    uid, role = uuid.UUID(sys.argv[1]), sys.argv[2]
    with session_factory()() as db:
        if db.get(User, uid) is None:
            sys.exit("No such user (they must sign in once first).")
        db.add(UserRole(user_id=uid, role=role))
        audit(db, None, "role.granted", "user", uid, role=role, via="cli")
        db.commit()
        print(f"Granted {role} to {uid}")
