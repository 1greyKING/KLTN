import sqlite3
import os
import hashlib
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

DB_PATH = Path(__file__).resolve().parent / "dmx_system.db"


def get_db_connection() -> sqlite3.Connection:
    """Tạo kết nối SQLite với Row factory dạng dict để truy vấn dễ dàng"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    """Băm mật khẩu bằng PBKDF2-HMAC-SHA256 với Salt chuẩn bảo mật"""
    if not salt:
        salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    ).hex()
    return pwd_hash, salt


def verify_password(password: str, pwd_hash: str, salt: str) -> bool:
    """Kiểm tra mật khẩu nhập vào có trùng khớp với hash trong DB hay không"""
    check_hash, _ = hash_password(password, salt)
    return secrets.compare_digest(check_hash, pwd_hash)


def init_db():
    """Khởi tạo cấu trúc các bảng và nạp dữ liệu mẫu ban đầu"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Bảng Users (Người dùng & Phân quyền)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            full_name TEXT NOT NULL,
            phone TEXT,
            role TEXT NOT NULL CHECK(role IN ('customer', 'staff', 'manager')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. Bảng Tickets (Yêu cầu bảo hành)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id TEXT PRIMARY KEY,
            user_id INTEGER,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            device TEXT NOT NULL,
            error_desc TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            staff_notes TEXT DEFAULT '',
            image_url TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
    """)

    # Migration kiểm tra và thêm cột image_url nếu DB đã tồn tại
    try:
        cursor.execute("ALTER TABLE tickets ADD COLUMN image_url TEXT;")
        conn.commit()
    except Exception:
        pass

    # 3. Bảng Sessions (Quản lý phiên đăng nhập an toàn)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
    """)

    # 4. Bảng RAG Logs (Lưu vết câu hỏi phục vụ DSS Dashboard)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rag_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT NOT NULL,
            question TEXT NOT NULL,
            device_category TEXT,
            latency_seconds REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 5. Bảng Chat History (Lưu lịch sử hội thoại hỗ trợ multi-turn)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            session_key TEXT,
            role TEXT NOT NULL DEFAULT 'customer',
            question TEXT NOT NULL,
            answer_summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
    """)

    # 6. Bảng RAG Feedback (Đánh giá hữu ích từ người dùng 👍/👎)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rag_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question TEXT NOT NULL,
            rating TEXT NOT NULL CHECK(rating IN ('up', 'down')),
            comment TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    conn.commit()

    # Seed tài khoản mặc định nếu chưa có
    cursor.execute("SELECT COUNT(*) as count FROM users")
    if cursor.fetchone()["count"] == 0:
        seed_users = [
            ("admin", "admin123", "Nguyễn Văn Quản Lý", "0901888999", "manager"),
            ("staff_minh", "staff123", "Trần Kỹ Thuật Viên", "0902777888", "staff"),
            ("khachhang", "123456", "Lê Khách Hàng", "0903111222", "customer"),
        ]
        for uname, pwd, name, phone, role in seed_users:
            p_hash, salt = hash_password(pwd)
            cursor.execute(
                "INSERT INTO users (username, password_hash, salt, full_name, phone, role) VALUES (?, ?, ?, ?, ?, ?)",
                (uname, p_hash, salt, name, phone, role)
            )

        # Seed các ticket mẫu ban đầu
        sample_tickets = [
            ("TK-1001", 3, "Lê Khách Hàng", "0903111222", "Máy giặt LG Inverter 9kg", "Máy báo lỗi UE khi sắp vắt, kêu rung lắc mạnh", "Pending", "", "2026-11-05"),
            ("TK-1002", 3, "Trần Thị B", "0918234567", "Tivi Sony Bravia 55X80L", "Nháy đèn đỏ 6 lần, màn hình tối đen nhưng còn tiếng", "Approved", "Đã tiếp nhận điều phối kỹ thuật viên kiểm tra bo cao áp tại nhà", "2026-11-07"),
            ("TK-1003", None, "Phạm Hoàng C", "0987654321", "Điều hòa Daikin Inverter 1.5HP", "Báo lỗi U4, cục nóng không quay", "In Progress", "Đang kiểm tra dây tín hiệu kết nối dàn lạnh - dàn nóng", "2026-11-08"),
            ("TK-1004", None, "Võ Đình D", "0933444555", "Tủ lạnh Samsung Inverter 380L", "Ngăn mát không lạnh, dàn đông đóng tuyết dày", "Pending", "", "2026-11-09"),
        ]
        for t_id, u_id, c_name, phone, dev, err, stt, note, dt in sample_tickets:
            cursor.execute(
                "INSERT INTO tickets (id, user_id, customer_name, phone, device, error_desc, status, staff_notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (t_id, u_id, c_name, phone, dev, err, stt, note, dt)
            )

        # Seed dữ liệu thống kê mẫu ban đầu cho logs
        sample_queries = [
            ("máy giặt LG lỗi UE", "Máy giặt", "customer", 0.32),
            ("tivi sony nháy đèn 6 lần", "Tivi", "staff", 0.41),
            ("tủ lạnh không lạnh đóng tuyết", "Tủ lạnh", "customer", 0.28),
            ("điều hòa daikin lỗi U4", "Điều hòa", "staff", 0.35),
            ("chính sách bảo hành 1 đổi 1", "Chính sách", "customer", 0.25),
        ]
        for q, cat, role, lat in sample_queries:
            cursor.execute(
                "INSERT INTO rag_logs (role, question, device_category, latency_seconds) VALUES (?, ?, ?, ?)",
                (role, q, cat, lat)
            )

        conn.commit()

    conn.close()


# Khởi tạo DB ngay khi nạp module
init_db()
