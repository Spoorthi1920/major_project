"""SQLite contacts store: region-scoped authorities, NGOs, HR, fax numbers."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from app.config import Config

# SMS destinations for illegal-change alerts (E.164) — one number per role; authority has no SMS (email/fax only).
_PHONE_BY_ROLE: dict[str, str] = {
    "forest_department": "+917396872019",
    "ngo": "+919390847753",
    "human_resources": "+919966456311",
    "authority": "",
}


def _conn() -> sqlite3.Connection:
    path = Path(Config.DATABASE_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and seed demo contacts if empty."""
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                region_slug TEXT NOT NULL,
                role TEXT NOT NULL,
                name TEXT NOT NULL,
                organization TEXT,
                phone TEXT,
                email TEXT,
                fax TEXT
            )
            """
        )
        cur = c.execute("SELECT COUNT(*) AS n FROM contacts")
        n = int(cur.fetchone()["n"])
        if n == 0:
            _seed(c)
        _sync_alert_phone_numbers(c)
        c.commit()


def _seed(c: sqlite3.Connection) -> None:
    """Demo contacts per Telangana region (fictional placeholders)."""
    rows: list[tuple[Any, ...]] = []
    for slug in ("hyderabad", "warangal", "khammam", "nizamabad", "karimnagar", "mahbubnagar"):
        rows.extend(
            [
                (
                    slug,
                    "forest_department",
                    "Divisional Forest Officer",
                    f"{slug.title()} Forest Division",
                    _PHONE_BY_ROLE["forest_department"],
                    f"dfo.{slug}@forest.telangana.gov.in",
                    "+9140XXXX9101",
                ),
                (
                    slug,
                    "ngo",
                    "Green Watch NGO",
                    "Telangana Conservation Network",
                    _PHONE_BY_ROLE["ngo"],
                    f"alerts.{slug}@greenwatch.example.org",
                    "",
                ),
                (
                    slug,
                    "human_resources",
                    "HR Liaison",
                    "State Monitoring Cell",
                    _PHONE_BY_ROLE["human_resources"],
                    f"hr.{slug}@monitoring.example.gov.in",
                    "",
                ),
                (
                    slug,
                    "authority",
                    "District Collector Office",
                    f"{slug.title()} District",
                    "",
                    f"collector.{slug}@telangana.gov.in",
                    "+9140XXXX9900",
                ),
            ]
        )
    c.executemany(
        """
        INSERT INTO contacts (region_slug, role, name, organization, phone, email, fax)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )


def _sync_alert_phone_numbers(c: sqlite3.Connection) -> None:
    """Keep SMS numbers aligned with _PHONE_BY_ROLE (new installs and existing DBs)."""
    for role, phone in _PHONE_BY_ROLE.items():
        c.execute(
            "UPDATE contacts SET phone = ? WHERE role = ?",
            (phone, role),
        )


def list_contacts_for_region(region_slug: str) -> list[dict[str, Any]]:
    region_slug = region_slug.strip().lower()
    with _conn() as c:
        cur = c.execute(
            """
            SELECT id, region_slug, role, name, organization, phone, email, fax
            FROM contacts WHERE region_slug = ?
            ORDER BY role, id
            """,
            (region_slug,),
        )
        return [dict(row) for row in cur.fetchall()]
