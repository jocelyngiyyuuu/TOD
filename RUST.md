# TOD · Tệp gần đây

TOD tự chọn Python cho một thư mục phẳng dưới 512 mục và Rust cho cây thư mục lớn hoặc nhiều thư mục gốc. Nếu chưa biên dịch Rust hoặc tiến trình gặp lỗi, TOD dùng lại Python. Đặt `TOD_RUST_RECENT=0` trước khi chạy để chỉ dùng Python.

Trong thư mục gốc dự án trên Ubuntu, với Rust 1.93.1 và môi trường Python của TOD, chạy các lệnh sau để biên dịch và kiểm tra kết quả với Python.

```sh
cargo build --manifest-path rust/Cargo.toml --locked --release --offline
python3 -m unittest discover -s tests -p test_recent_rust.py
```

Chỉ `SmartFileManager.recent` sử dụng tiến trình Rust. Danh sách đường dẫn được truyền qua stdin. Tiến trình chỉ đọc thông tin tệp. Các bài kiểm tra ép chạy Rust cần tệp thực thi được tạo ở bước build.
