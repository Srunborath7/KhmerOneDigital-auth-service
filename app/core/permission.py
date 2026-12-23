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
        "Position": [
            ("View positions", "position.read"),
            ("Create position", "position.create"),
            ("Update position", "position.update"),
            ("Delete position", "position.delete"),
        ],
        "Resignations": [
            ("View resignations", "resign.read"),
            ("Create resignation", "resign.create"),
            ("Update resignation", "resign.update"),
            ("Delete resignation", "resign.delete"),
        ],
        "Settings": [
            ("View employee & resign settings", "setting.read"),
            ("Create employee & resign setting", "setting.create"),
            ("Update employee & resign setting", "setting.update"),
            ("Delete employee & resign setting", "setting.delete"),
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
    "Attendance": {
        "Attendance Logs": [
            ("View attendance logs", "attendances.read"),
            ("Create attendance log", "attendances.create"),
            ("Update attendance log", "attendances.update"),
            ("Delete attendance log", "attendances.delete"),
        ],
        "Overtime Requests": [
            ("View overtime requests", "overtime_request.read"),
            ("Create overtime request", "overtime_request.create"),
            ("Update overtime request", "overtime_request.update"),
            ("Review overtime request", "overtime_request.review"),
            ("Delete overtime request", "overtime_request.delete"),
        ],
        "Work Schedules": [
            ("View work schedules", "work_schedule.read"),
            ("Create work schedule", "work_schedule.create"),
            ("Update work schedule", "work_schedule.update"),
            ("Delete work schedule", "work_schedule.delete"),
        ],
        "Employee Schedules": [
            ("View employee schedules", "employee_work_schedule.read"),
            ("Assign employee schedule", "employee_work_schedule.create"),
            ("Update employee schedule", "employee_work_schedule.update"),
            ("Delete employee schedule", "employee_work_schedule.delete"),
        ],
        "Check-in Locations": [
            ("View check-in locations", "check_in_location.read"),
            ("Create check-in location", "check_in_location.create"),
            ("Update check-in location", "check_in_location.update"),
            ("Delete check-in location", "check_in_location.delete"),
        ],
        "Attendance Settings": [
            ("View attendance settings", "attendance_setting.read"),
            ("Create attendance setting", "attendance_setting.create"),
            ("Update attendance setting", "attendance_setting.update"),
            ("Delete attendance setting", "attendance_setting.delete"),
        ],
    },
    "Leave": {
        "Leave Requests": [
            ("View leave requests", "leave_request.read"),
            ("Create leave request", "leave_request.create"),
            ("Update leave request", "leave_request.update"),
            ("Review leave request", "leave_request.review"),
            ("Delete leave request", "leave_request.delete"),
        ],
        "Leave Types": [
            ("View leave types", "leave_type.read"),
            ("Create leave type", "leave_type.create"),
            ("Update leave type", "leave_type.update"),
            ("Delete leave type", "leave_type.delete"),
        ],
    },
    "Calendar & Events": {
        "Holiday Calendar": [
            ("View holidays", "holiday_calendar.read"),
            ("Create holiday", "holiday_calendar.create"),
            ("Update holiday", "holiday_calendar.update"),
            ("Delete holiday", "holiday_calendar.delete"),
        ],
        "Company Events": [
            ("View events", "event.read"),
            ("Create event", "event.create"),
            ("Update event", "event.update"),
            ("Delete event", "event.delete"),
        ],
        "Event Types": [
            ("View event types", "event_type.read"),
            ("Create event type", "event_type.create"),
            ("Update event type", "event_type.update"),
            ("Delete event type", "event_type.delete"),
        ],
    },
    "Inventory": {
        "Products": [
            ("View products", "product.read"),
            ("Create product", "product.create"),
            ("Update product", "product.update"),
            ("Delete product", "product.delete"),
        ],
        "Stocks": [
            ("View stocks", "stock.read"),
            ("Create stock", "stock.create"),
            ("Update stock", "stock.update"),
            ("Delete stock", "stock.delete"),
        ],
        "Categories": [
            ("View categories", "categories.read"),
            ("Create category", "categories.create"),
            ("Update category", "categories.update"),
            ("Delete category", "categories.delete"),
        ],
        "Brands": [
            ("View brands", "brands.read"),
            ("Create brand", "brands.create"),
            ("Update brand", "brands.update"),
            ("Delete brand", "brands.delete"),
        ],
        "Units": [
            ("View units", "unit.read"),
            ("Create unit", "unit.create"),
            ("Update unit", "unit.update"),
            ("Delete unit", "unit.delete"),
        ],
        "Inventory Settings": [
            ("View inventory settings", "inventory_setting.read"),
            ("Create inventory setting", "inventory_setting.create"),
            ("Update inventory setting", "inventory_setting.update"),
            ("Delete inventory setting", "inventory_setting.delete"),
        ],
    },
    "Suppliers": {
        "Suppliers": [
            ("View suppliers", "supplier.read"),
            ("Create supplier", "supplier.create"),
            ("Update supplier", "supplier.update"),
            ("Delete supplier", "supplier.delete"),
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
