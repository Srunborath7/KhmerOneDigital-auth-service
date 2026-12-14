"""
Permission definitions and default role seeds.
All codenames follow the pattern: <module>.<action> (or <module>.<entity>.<action>).

The catalogue is nested to mirror the portal's sidebar so the role editor can
present it the same way an admin navigates the app:

    Module  ->  Submenu  ->  [(display_name, codename), ...]

- **Module** is a top-level sidebar entry (Dashboard, Employee, Organization…).
- **Submenu** is a child page under that module (Staff, Org Chart, Branch…).
  Leaf modules with no children (Dashboard) use a single submenu of the same
  name.
- Each permission is one grantable action; the codenames are the fixed
  vocabulary enforced across services and mirrored in
  `web_backend_portal/src/lib/permissions.ts`. They are unchanged by this
  grouping — only the presentation is regrouped.
"""

from typing import Dict, Iterator, List, Tuple

# Module -> Submenu -> [(display_name, codename)]
PermGroup = Dict[str, List[Tuple[str, str]]]

PERMISSION_DEFINITIONS: Dict[str, PermGroup] = {
    "Dashboard": {
        "Dashboard": [
            ("View dashboard", "dashboard.view"),
        ],
    },
    "Employee": {
        "Dashboard": [
            ("View dashboard", "employee.dashboard.view"),
        ],
        "Staff": [
            ("View employees", "employee.read"),
            ("Create employee", "employee.create"),
            ("Update employee", "employee.update"),
            ("Delete employee", "employee.delete"),
        ],
        "Department": [
            ("View departments", "department.read"),
            ("Create department", "department.create"),
            ("Update department", "department.update"),
            ("Delete department", "department.delete"),
        ],
    },
    "Organization": {
        "Company": [
            ("View company", "company.read"),
            ("Create company", "company.create"),
            ("Update company", "company.update"),
            ("Delete company", "company.delete"),
        ],
        "Branch": [
            ("View branches", "branch.read"),
            ("Create branch", "branch.create"),
            ("Update branch", "branch.update"),
            ("Delete branch", "branch.delete"),
        ],
        "Warehouse": [
            ("View warehouses", "warehouse.read"),
            ("Create warehouse", "warehouse.create"),
            ("Update warehouse", "warehouse.update"),
            ("Delete warehouse", "warehouse.delete"),
        ],
    },
    "Administration": {
        "Users": [
            ("View users", "auth.account.read"),
            ("Create user", "auth.account.create"),
            ("Update user", "auth.account.update"),
            ("Delete user", "auth.account.delete"),
        ],
        "Roles & Permissions": [
            ("View roles", "auth.role.read"),
            ("Create role", "auth.role.create"),
            ("Update role", "auth.role.update"),
            ("Delete role", "auth.role.delete"),
            ("Assign permissions", "auth.permission.assign"),
        ],
    },
}


def iter_permission_items() -> Iterator[Tuple[str, str, str, str, str, str]]:
    """Yield (module, submenu, display_name, codename, resource, action) for seeding."""
    for module, submenus in PERMISSION_DEFINITIONS.items():
        for submenu, items in submenus.items():
            for display_name, codename in items:
                resource, _, action = codename.rpartition(".")
                yield module, submenu, display_name, codename, resource or module.lower(), action


ALL_PERMISSION_CODES: List[str] = [item[3] for item in iter_permission_items()]


DEFAULT_ROLE_SEEDS: Dict[str, Dict[str, object]] = {
    "super_admin": {
        "description": "Full system access across all modules and organizations.",
        "is_system": True,
        "permissions": ALL_PERMISSION_CODES,
    },
    "admin": {
        "description": "Organization administrator with full operational access.",
        "is_system": True,
        "permissions": [
            code
            for code in ALL_PERMISSION_CODES
            if code not in {"auth.role.delete"}
        ],
    },
    "user": {
        "description": "Standard employee with read-only access.",
        "is_system": True,
        "permissions": [
            "dashboard.view",
            "employee.dashboard.view",
            "employee.read",
            "department.read",
            "company.read",
            "branch.read",
            "warehouse.read",
        ],
    },
}
