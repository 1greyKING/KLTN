import secrets
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from fastapi import Request, HTTPException, status
from fastapi.responses import RedirectResponse

from database import get_db_connection, hash_password, verify_password

SESSION_COOKIE_NAME = "dmx_session"
SESSION_DURATION_DAYS = 7


def create_session(user_id: int) -> str:
    """Tạo session mới cho user và lưu vào database"""
    session_id = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(days=SESSION_DURATION_DAYS)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (session_id, user_id, expires_at) VALUES (?, ?, ?)",
        (session_id, user_id, expires_at.strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()
    return session_id


def delete_session(session_id: str):
    """Xóa session khi người dùng đăng xuất"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()


def get_current_user(request: Request) -> Optional[Dict[str, Any]]:
    """Lấy thông tin người dùng hiện tại từ cookie session"""
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_id:
        return None

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.id, u.username, u.full_name, u.phone, u.role, u.created_at, s.expires_at
        FROM sessions s
        JOIN users u ON s.user_id = u.id
        WHERE s.session_id = ?
    """, (session_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    # Kiểm tra hạn dùng của session
    expires_at = datetime.strptime(row["expires_at"], "%Y-%m-%d %H:%M:%S")
    if datetime.utcnow() > expires_at:
        delete_session(session_id)
        return None

    return {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "phone": row["phone"],
        "role": row["role"],
        "created_at": row["created_at"],
    }


def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """Xác thực tài khoản và mật khẩu"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username.strip(),))
    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

    if verify_password(password, user["password_hash"], user["salt"]):
        return {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "phone": user["phone"],
            "role": user["role"],
        }
    return None


def register_user(username: str, password: str, full_name: str, phone: str = "", role: str = "customer") -> Dict[str, Any]:
    """Đăng ký tài khoản mới"""
    username = username.strip().lower()
    full_name = full_name.strip()
    phone = phone.strip()

    if not username or not password or not full_name:
        raise ValueError("Vui lòng điền đầy đủ tên đăng nhập, mật khẩu và họ tên.")

    if len(username) < 3 or len(username) > 30:
        raise ValueError("Tên đăng nhập phải có từ 3 đến 30 ký tự.")

    if len(password) < 6:
        raise ValueError("Mật khẩu phải có ít nhất 6 ký tự.")

    if role not in ("customer", "staff", "manager"):
        role = "customer"

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Kiểm tra username trùng
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        raise ValueError("Tên đăng nhập này đã tồn tại, vui lòng chọn tên khác.")

    pwd_hash, salt = hash_password(password)
    cursor.execute(
        "INSERT INTO users (username, password_hash, salt, full_name, phone, role) VALUES (?, ?, ?, ?, ?, ?)",
        (username, pwd_hash, salt, full_name, phone, role)
    )
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "id": user_id,
        "username": username,
        "full_name": full_name,
        "phone": phone,
        "role": role,
    }
