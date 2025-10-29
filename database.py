import json
import os
from typing import List, Tuple, Dict, Any

DB_FILE = "data.json"


def init_db() -> None:
    """Ensure DB file exists and has required keys."""
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump({"drivers": [], "orders": [], "admins": []}, f, ensure_ascii=False, indent=2)


def _load_data() -> Dict[str, Any]:
    init_db()
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def _save_data(data: Dict[str, Any]) -> None:
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _next_driver_id(data: Dict[str, Any]) -> int:
    drivers = data.get("drivers", [])
    if not drivers:
        return 1
    return max(d.get("id", 0) for d in drivers) + 1


def add_driver(name: str, car: str, phone: str, status: str = "bo‘sh") -> None:
    """Add a driver; main.py expects signature add_driver(name, car, phone, status=...)

    Drivers are stored as dicts with keys: id, name, car, phone, status
    get_all_drivers() will return a list of tuples (id, name, car, phone, status) for compatibility.
    """
    data = _load_data()
    d_id = _next_driver_id(data)
    driver = {"id": d_id, "name": name, "car": car, "phone": phone, "status": status}
    data.setdefault("drivers", []).append(driver)
    _save_data(data)


def get_all_drivers() -> List[Tuple[int, str, str, str, str]]:
    """Return drivers as list of tuples: (id, name, car, phone, status) to match main.py usage."""
    data = _load_data()
    out = []
    for d in data.get("drivers", []):
        out.append((d.get("id"), d.get("name"), d.get("car"), d.get("phone"), d.get("status")))
    return out


def delete_driver(driver_id) -> None:
    """Delete driver by id (int or str)."""
    data = _load_data()
    try:
        did = int(driver_id)
    except Exception:
        did = driver_id
    data["drivers"] = [d for d in data.get("drivers", []) if d.get("id") != did]
    _save_data(data)


def update_driver_status(driver_id, status: str) -> None:
    data = _load_data()
    try:
        did = int(driver_id)
    except Exception:
        did = driver_id
    for d in data.get("drivers", []):
        if d.get("id") == did:
            d["status"] = status
    _save_data(data)


def add_admin(admin_id: int, role: str = 'admin', added_by=None) -> None:
    data = _load_data()
    # store admins as dicts with id and role
    admins = data.setdefault("admins", [])
    for a in admins:
        if a.get("id") == admin_id:
            return
    admins.append({"id": admin_id, "role": role, "added_by": added_by})
    _save_data(data)


def remove_admin(admin_id: int) -> None:
    data = _load_data()
    data["admins"] = [a for a in data.get("admins", []) if a.get("id") != admin_id]
    _save_data(data)


def get_admins() -> List[Tuple[int, str]]:
    """Return admins as list of tuples (id, role) for compatibility with main.py usage like [a[0] for a in get_admins()]"""
    data = _load_data()
    out = []
    for a in data.get("admins", []):
        out.append((a.get("id"), a.get("role", "admin")))
    return out

