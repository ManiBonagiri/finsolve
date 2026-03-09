"""
FinSolve Technologies — Role & Permissions Config
==================================================
Defines all user roles, their accessible departments,
and helper functions used by the RAG and RBAC layers.

Roles:
    c_level       → Full access (Peter Pandey persona)
    finance       → Finance + General
    hr            → HR + General
    marketing     → Marketing + General
    engineering   → Engineering + General
    employee      → General only
"""

# ── Role → Department Access Map ──────────────────────────────────────────────

ROLE_PERMISSIONS: dict[str, dict] = {

    "c_level": {
        "label":       "C-Level Executive",
        "depts":       ["finance", "hr", "marketing", "engineering", "general"],
        "description": "Full access to all company data across all departments.",
        "can_query_all": True,
    },

    "finance": {
        "label":       "Finance Team",
        "depts":       ["finance", "general"],
        "description": "Access to financial reports, budgets, expenses, and reimbursements.",
        "can_query_all": False,
    },

    "hr": {
        "label":       "HR Team",
        "depts":       ["hr", "general"],
        "description": "Access to employee records, payroll, attendance, and HR policies.",
        "can_query_all": False,
    },

    "marketing": {
        "label":       "Marketing Team",
        "depts":       ["marketing", "general"],
        "description": "Access to campaign data, leads, performance metrics, and brand assets.",
        "can_query_all": False,
    },

    "engineering": {
        "label":       "Engineering Department",
        "depts":       ["engineering", "general"],
        "description": "Access to technical docs, sprint data, infrastructure, and dev processes.",
        "can_query_all": False,
    },

    "employee": {
        "label":       "Employee",
        "depts":       ["general"],
        "description": "Access to general company information, policies, and FAQs.",
        "can_query_all": False,
    },
}

# ── Demo Users (for auth without a real database) ─────────────────────────────
# Passwords are plain-text here for demo only.
# In production → hash with bcrypt.

DEMO_USERS: list[dict] = [
    {
        "user_id":  "u001",
        "name":     "Peter Pandey",
        "email":    "peter.pandey@finsolve.com",
        "password": "clevel123",
        "role":     "c_level",
    },
    {
        "user_id":  "u002",
        "name":     "Alice Finance",
        "email":    "alice@finsolve.com",
        "password": "finance123",
        "role":     "finance",
    },
    {
        "user_id":  "u003",
        "name":     "Bob HR",
        "email":    "bob@finsolve.com",
        "password": "hr123",
        "role":     "hr",
    },
    {
        "user_id":  "u004",
        "name":     "Carol Marketing",
        "email":    "carol@finsolve.com",
        "password": "marketing123",
        "role":     "marketing",
    },
    {
        "user_id":  "u005",
        "name":     "Dave Engineer",
        "email":    "dave@finsolve.com",
        "password": "eng123",
        "role":     "engineering",
    },
    {
        "user_id":  "u006",
        "name":     "Eve Employee",
        "email":    "eve@finsolve.com",
        "password": "emp123",
        "role":     "employee",
    },
]

# ── Helper Functions ──────────────────────────────────────────────────────────

def get_user_by_email(email: str) -> dict | None:
    """Look up a demo user by email address."""
    email = email.strip().lower()
    for user in DEMO_USERS:
        if user["email"].lower() == email:
            return user
    return None


def get_user_by_id(user_id: str) -> dict | None:
    """Look up a demo user by user_id."""
    for user in DEMO_USERS:
        if user["user_id"] == user_id:
            return user
    return None


def get_allowed_depts(role: str) -> list[str]:
    """Return the list of departments a role can access."""
    perms = ROLE_PERMISSIONS.get(role)
    return perms["depts"] if perms else []


def is_dept_accessible(role: str, dept: str) -> bool:
    """Check if a given role can access a specific department."""
    return dept in get_allowed_depts(role)


def get_role_label(role: str) -> str:
    """Return human-readable label for a role key."""
    perms = ROLE_PERMISSIONS.get(role)
    return perms["label"] if perms else "Unknown Role"


def all_role_keys() -> list[str]:
    """Return all valid role keys."""
    return list(ROLE_PERMISSIONS.keys())