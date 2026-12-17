"""Lightweight local credential authentication and user history store."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets

USERS_FILE = Path(__file__).resolve().parent / "users.json"
PBKDF2_ITERATIONS = 120_000


def _hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    """Return (salt, hex_digest) using salted PBKDF2-HMAC-SHA256."""
    actual_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        actual_salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return actual_salt, digest


def _verify_password(password: str, salt: str, expected_digest: str) -> bool:
    _, candidate = _hash_password(password, salt=salt)
    return hmac.compare_digest(candidate, expected_digest)


def _default_users() -> dict[str, dict]:
    """Seed demo accounts for quick evaluation and testing."""
    demo_seeds = [
        {
            "username": "student",
            "email": "student@skillbridge.ai",
            "full_name": "Alex Rivera",
            "track": "B.Tech CSE · Final Year",
            "target_role_code": "15-1252.00",
            "password": "Skill@2026",
        },
        {
            "username": "demo",
            "email": "demo@skillbridge.ai",
            "full_name": "Demo Learner",
            "track": "B.E. AI & Data Science",
            "target_role_code": "15-2051.00",
            "password": "demo123",
        },
    ]
    users: dict[str, dict] = {}
    for seed in demo_seeds:
        salt, pwd_hash = _hash_password(seed["password"])
        users[seed["username"]] = {
            "username": seed["username"],
            "email": seed["email"],
            "full_name": seed["full_name"],
            "track": seed["track"],
            "target_role_code": seed["target_role_code"],
            "salt": salt,
            "password_hash": pwd_hash,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "history": [],
        }
    return users


def load_users() -> dict[str, dict]:
    """Load persisted users from users.json, seeding defaults on first run."""
    if not USERS_FILE.exists():
        users = _default_users()
        save_users(users)
        return users
    try:
        raw = json.loads(USERS_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and raw:
            return raw
    except (json.JSONDecodeError, OSError):
        pass
    users = _default_users()
    save_users(users)
    return users


def save_users(users: dict[str, dict]) -> None:
    """Persist user dictionary to users.json."""
    USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")


def authenticate_user(identifier: str, password: str) -> tuple[bool, dict | str]:
    """Authenticate by username or email. Returns (True, user_dict) or (False, error)."""
    ident = identifier.strip().lower()
    if not ident or not password:
        return False, "Please enter both your username/email and password."

    users = load_users()
    matched_user = None
    for user in users.values():
        if user["username"].lower() == ident or user["email"].lower() == ident:
            matched_user = user
            break

    if not matched_user:
        return False, "No account found matching that username or email."
    if not _verify_password(password, matched_user["salt"], matched_user["password_hash"]):
        return False, "Incorrect password. Please try again."
    return True, matched_user


def register_user(
    full_name: str,
    username: str,
    email: str,
    password: str,
    confirm_password: str,
    track: str,
    target_role_code: str,
) -> tuple[bool, dict | str]:
    """Validate and register a new student account."""
    clean_name = full_name.strip()
    clean_user = username.strip().lower()
    clean_email = email.strip().lower()

    if len(clean_name) < 2:
        return False, "Please enter your full name (at least 2 characters)."
    if not re.fullmatch(r"[a-z0-9_.-]{3,24}", clean_user):
        return False, "Username must be 3–24 characters using letters, numbers, '.', '-', or '_'."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", clean_email):
        return False, "Please enter a valid email address."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if password != confirm_password:
        return False, "Passwords do not match."

    users = load_users()
    if clean_user in users:
        return False, "That username is already taken."
    if any(u["email"].lower() == clean_email for u in users.values()):
        return False, "An account with this email already exists."

    salt, pwd_hash = _hash_password(password)
    new_user = {
        "username": clean_user,
        "email": clean_email,
        "full_name": clean_name,
        "track": track.strip() or "Computer Science Student",
        "target_role_code": target_role_code,
        "salt": salt,
        "password_hash": pwd_hash,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "history": [],
    }
    users[clean_user] = new_user
    save_users(users)
    return True, new_user


def save_user_analysis(username: str, results: dict) -> None:
    """Append a compact summary of the latest skill-gap run to the user's history."""
    users = load_users()
    user = users.get(username)
    if not user:
        return
    entry = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "occupation_code": results["occupation_code"],
        "occupation_title": results["occupation_title"],
        "overall_score": results["overall_skill_match_score"],
        "tech_score": results["technology"]["coverage_score"],
        "skills_count": len(results["student_skills"]),
        "skills": results["student_skills"][:25],
    }
    history = user.get("history", [])
    history.insert(0, entry)
    user["history"] = history[:10]
    user["target_role_code"] = results["occupation_code"]
    save_users(users)


def get_user_record(username: str) -> dict | None:
    """Fetch the latest persisted record for a username."""
    return load_users().get(username)
