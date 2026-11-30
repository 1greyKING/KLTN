# 🚀 Hướng Dẫn Sử Dụng Hệ Thống RAG DSS Điện Máy Xanh

## 1. Cách Khởi Động Web
- **Cách 1**: Nhấp đúp chuột vào file `run.bat` trong thư mục này.
- **Cách 2**: Mở terminal chạy lệnh:
  ```powershell
  python main.py
  ```
- **Địa chỉ truy cập**: Mở trình duyệt vào [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## 2. Các Tính Năng Đột Phá Mới Bổ Sung 🌟

### ⚡ 1. Streaming Phản Hồi Giống ChatGPT:
- **Hiệu ứng gõ chữ thời gian thực**: Từng từ xuất hiện mượt mà kèm con trỏ nhấp nháy (`▊`) y hệt ChatGPT / Claude.
- **Tự động trích dẫn số trang PDF**: Khi AI gõ xong, hộp nguồn kiểm chứng sổ tay kỹ thuật xuất hiện ngay bên dưới.
- Áp dụng trên cả Cổng Khách Hàng và Cổng Kỹ Thuật Viên.

### 📸 2. Gửi Kèm & Xem Trực Tiếp Ảnh Chụp Sự Cố:
- **Khách hàng**: 
  - Chọn ảnh từ máy tính/điện thoại (tem bảo hành, màn hình nứt, linh kiện hỏng, v.v.).
  - Có khung xem trước (Preview Thumbnail) ngay lập tức và nút xóa ảnh nếu muốn chọn lại.
  - Xem lại ảnh trong mục "Hồ sơ của tôi" với cửa sổ phóng to (Lightbox HD).
- **Kỹ thuật viên**:
  - Nhìn thấy nút **"📷 Xem ảnh khách chụp sự cố"** ngay trên danh sách ticket.
  - Ảnh xuất hiện trực tiếp trong cửa sổ Thẩm định & Cập nhật tiến độ giúp KTV chẩn đoán trực quan trước khi xuất phát đến nhà khách hàng.
  - Bấm vào ảnh để phóng to toàn màn hình sắc nét.

---

## 3. Tài Khoản Thử Nghiệm Sẵn Có

| Vai trò | Username | Password | Trang truy cập | Chức năng nổi bật |
|---|---|---|---|---|
| 👑 **Quản Lý (Admin)** | `admin` | `admin123` | `/manager` | Dashboard DSS, Biểu đồ Chart.js, Phân quyền User |
| 🛠️ **Kỹ Thuật Viên** | `staff_minh` | `staff123` | `/staff` | Xem ảnh chụp sự cố của khách, Tra cứu Sổ tay PDF Streaming, Duyệt Ticket |
| 👤 **Khách Hàng** | `khachhang` | `123456` | `/customer` | Chatbot Streaming, Đính kèm ảnh khi báo hỏng, Xem lịch sử ticket |

> *Gợi ý*: Tại trang `/login`, bạn có thể bấm trực tiếp các nút điền nhanh (Quick Fill) để đăng nhập ngay mà không cần gõ phím.
