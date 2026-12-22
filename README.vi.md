# jupyter-shell

[English](README.md) · Phiên bản 0.2.1 · Python 3.10 trở lên

Chạy lệnh hoặc nối lại terminal của Jupyter từ máy cá nhân qua REST API và WebSocket. Bạn không cần SSH hay cài thêm dịch vụ trên máy chủ.

```sh
jupyter-shell -url https://jupyter.example.com whoami
jupyter-shell -url https://jupyter.example.com -c 'pwd && ls -lah'
jupyter-shell -url https://jupyter.example.com -term 1
```

Thay tên miền ví dụ bằng địa chỉ máy chủ của bạn. Nhập API token khi chương trình hỏi. Ký tự sẽ không hiện trên màn hình. Lệnh cuối chỉ dùng khi terminal tên `1` đã tồn tại.

## Điều kiện sử dụng

- Máy cá nhân có Python 3.10 trở lên và pip. Trình cài đặt sẽ tải `websockets>=16,<17`.
- Jupyter Server cho phép mở terminal và tài khoản có API token đủ quyền. Chế độ chạy lệnh đơn cần shell POSIX có `sh` và `stty`.
- Máy chủ và proxy cho phép REST API và WebSocket. Công cụ chưa hỗ trợ đăng nhập trực tiếp bằng mật khẩu hoặc SSO trên trình duyệt.

Lệnh chạy với quyền của tài khoản terminal Jupyter. Nếu notebook dùng kernel từ xa, môi trường Python và GPU trong terminal có thể khác với notebook.

## Cài đặt từ mã nguồn

Clone kho mã hoặc giải nén ZIP, sau đó mở terminal tại thư mục chứa `pyproject.toml`.

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\jupyter-shell.exe --help
```

Để gọi lệnh ngắn như các ví dụ bên dưới, chạy `.\.venv\Scripts\Activate.ps1`. Nếu PowerShell chặn script kích hoạt, dùng đường dẫn đầy đủ đến file exe như trên.

### Linux và macOS

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/jupyter-shell --help
source .venv/bin/activate
```

Trong môi trường Python vừa kích hoạt, có thể thay `jupyter-shell` bằng `python -m jupyter_shell`. Tên module dùng dấu gạch dưới.

## Xác định URL

| Địa chỉ trên trình duyệt | Giá trị của `-url` |
| --- | --- |
| `https://jupyter.example.com/lab` | `https://jupyter.example.com` |
| `https://hub.example.com/user/alex/lab/tree/demo.ipynb` | `https://hub.example.com/user/alex/` |
| `https://example.com/research/lab` | `https://example.com/research/` |
| `http://localhost:8888/lab` | `http://localhost:8888` |

Giữ nguyên phần đường dẫn đến máy chủ của người dùng trên JupyterHub. Chương trình tự bỏ đuôi `/lab`. Hãy bỏ đường dẫn đến notebook, thông tin đăng nhập và các phần bắt đầu bằng dấu `?` hoặc `#`.

Để dùng chung URL trong phiên hiện tại, chọn lệnh phù hợp với máy cá nhân.

**PowerShell**

```powershell
$env:JUPYTER_URL = "https://jupyter.example.com"
```

**Bash hoặc Zsh**

```sh
export JUPYTER_URL="https://jupyter.example.com"
```

## Chạy một lệnh rồi thoát

```sh
jupyter-shell whoami
jupyter-shell ls -lah
jupyter-shell -c 'cd /tmp && pwd'
jupyter-shell -c 'echo "$HOME"'
```

Đặt tùy chọn kết nối trước lệnh. Dùng `-c` và nháy đơn khi có biến, ký tự đại diện hoặc đường ống để shell trên máy chủ xử lý biểu thức.

Mỗi lần chạy tạo một terminal riêng và dùng `sh -c` với đầu vào chuẩn đã đóng. Sau khi chạy, công cụ yêu cầu máy chủ dọn terminal đó. Kết quả và lỗi của lệnh từ xa xuất hiện chung. Xem mã thoát ngay sau lệnh bằng `$LASTEXITCODE` trong PowerShell hoặc `echo $?` trong Bash.

## Giữ phiên làm việc

1. Chạy `jupyter-shell` và ghi lại tên terminal hiện ra.
2. Chuyển thư mục hoặc kích hoạt môi trường Python trong terminal.
3. Nhấn **Ctrl+]** để tách khỏi phiên.
4. Chạy `jupyter-shell --list` trên máy cá nhân.
5. Chạy `jupyter-shell -term 1`, thay `1` bằng tên phiên cần nối lại.

Gõ `exit` sẽ đóng shell cho mọi cửa sổ đang dùng chung phiên đó. Máy chủ có thể thu hồi phiên khi không hoạt động hoặc khi sandbox khởi động lại. Dùng chế độ tương tác cho lệnh cần nhập dữ liệu. Terminal không dùng chung biến Python với kernel và không ghi cell vào notebook.

## Tùy chọn

| Cú pháp | Chức năng |
| --- | --- |
| `-url`, `--url` | URL máy chủ. Nếu bỏ qua, chương trình dùng `JUPYTER_URL` hoặc hỏi khi chạy. |
| `-token`, `--token` | Truyền token trực tiếp. Nên dùng chế độ nhập ẩn. |
| `--list` | Liệt kê terminal dưới dạng JSON. |
| `-term NAME`, `--term NAME`, `--attach NAME` | Nối lại terminal theo tên. |
| `-c CODE`, `--command CODE` | Chạy một chuỗi lệnh shell rồi thoát. |
| `--allow-http-lan` | Cho phép HTTP với IPv4 riêng hoặc tên máy (ví dụ `master.iec`) có tất cả địa chỉ IPv4 thuộc RFC 1918. |
| `-h`, `--help` | Xem trợ giúp. |

Mỗi lần gọi chỉ chọn một chế độ. Bỏ qua lệnh và tùy chọn chế độ để mở terminal tương tác mới.

## Bảo vệ token

- Dùng HTTPS với chứng chỉ tin cậy để terminal kết nối qua WSS. Theo mặc định, HTTP chỉ được phép trên địa chỉ loopback. Khi bật HTTP trong LAN, token, lệnh và kết quả đều đi qua mạng dưới dạng không mã hóa.
- Công cụ ưu tiên token trên dòng lệnh, sau đó đến biến `JUPYTER_TOKEN`, cuối cùng là nhập ẩn. Khi tự động hóa, hãy cấp biến qua trình quản lý bí mật. Kiểm tra URL đích trước khi dùng token đã đặt sẵn.
- Tránh đưa token vào mã nguồn, lịch sử lệnh, ảnh chụp hoặc báo lỗi. Thu hồi token nếu đã lộ. Công cụ không tự đọc file .env.

## Xử lý lỗi

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| Không tìm thấy lệnh | Dùng đường dẫn đầy đủ trong phần cài đặt hoặc chạy `python -m jupyter_shell` trong môi trường đã kích hoạt. |
| HTTP 302 hoặc trang đăng nhập HTML | Kiểm tra URL của máy chủ người dùng và cấu hình proxy. Công cụ không tự đi theo chuyển hướng đăng nhập. |
| HTTP 401 hoặc 403 | Kiểm tra hiệu lực token và quyền mở terminal. |
| HTTP 404 | Kiểm tra đường dẫn gốc, chức năng terminal và tên phiên. |
| Lỗi chứng chỉ TLS | Kiểm tra tên miền trên chứng chỉ và CA mà máy tin cậy. |
| Đã tạo terminal nhưng không hiện dấu nhắc | Kiểm tra WebSocket ở proxy và dùng `--list` trước khi mở thêm phiên. |

Khi báo lỗi, hãy ghi phiên bản công cụ, hệ điều hành, phiên bản Python và thông báo lỗi đã che địa chỉ nội bộ, cổng, tên người dùng và thông tin đăng nhập.
