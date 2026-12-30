# Lecture 11 – RESTful Order Management & OpenAPI Simulator

## Thông tin chung

| Mục | Thông tin |
| :--- | :--- |
| **Trường / Khoa** | Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông – Phân viện Thành phố Hồ Chí Minh (PTITHCM) |
| **Môn học phần** | `INT1405` – Hệ thống Phân tán (Distributed Systems) |
| **Sinh viên thực hiện** | Võ Nguyễn Bảo Hưng |
| **Mã sinh viên (MSSV)** | `N23DCCN092` |
| **Email sinh viên** | `n23dccn092@student.ptithcm.edu.vn` |

---

## Mô tả bài tập

- **Chương / Bài giảng:** Chương 11 (Lecture 11 – Distributed Web Services & SOA Architecture)
- **Nhóm bài tập:** Group 2 – Midterm Exam Labs
- **Tên bài tập:** RESTful Order Management & OpenAPI Simulator
- **Ngôn ngữ / Stack:** Python 3 (`Flask`, `PyJWT`, `PyYAML`)
- **Yêu cầu kỹ thuật cốt lõi:** Richardson Level 2+ REST service (`/api/v1/orders`) with HTTP status codes, HATEOAS `_links`, JWT auth, and OpenAPI 3.0 YAML.
- **Sản phẩm bàn giao (Deliverables):** REST service code, OpenAPI 3.0 YAML spec, HTTP execution trace log.
- **Tiêu chí đánh giá (Rubric – 10 điểm):**
  - **RESTful Resource Design & HTTP Verb Semantics (35%):** Maps `GET`, `POST`, `PUT`, `DELETE` on `/api/v1/orders` with proper 2xx/4xx status codes.
  - **HATEOAS Hypermedia Links & State Transitions (25%):** Embeds `_links` in responses for valid order transitions (`Pay`, `Cancel`, `Ship`).
  - **JWT Authentication Filter & Error Handling (25%):** Validates Bearer JWT tokens and enforces `401`/`409` conflict handling.
  - **OpenAPI 3.0 Contract Specification & Documentation (15%):** Exports valid OpenAPI 3.0 YAML contract and clear API documentation.

---

## Hướng dẫn cài đặt và thực thi

1. **Cài đặt thư viện:**
   ```bash
   pip install flask pyjwt pyyaml
   ```
2. **Chạy RESTful Order Service:**
   ```bash
   python lect11/order_service.py
   ```
   - OpenAPI 3.0 YAML spec: `http://127.0.0.1:5000/openapi.yaml` (hoặc tệp [openapi.yaml](openapi.yaml)).
   - Gửi request kiểm thử bằng `curl`, Postman hoặc Thunder Client tới `http://127.0.0.1:5000/api/v1/auth/token` và `/api/v1/orders`.

---

## Ảnh chụp màn hình kết quả chạy chương trình

1. **Cấp JWT Bearer Token (`POST /api/v1/auth/token` – `200 OK`):**
![Auth Token Lecture 11](screenshots/01_auth_token.png)

2. **Tạo đơn hàng (`POST /api/v1/orders` – `201 Created` + HATEOAS `_links`):**
![Create Order Lecture 11](screenshots/02_create_order.png)

3. **Cập nhật đơn hàng (`PUT /api/v1/orders/101` – `200 OK`):**
![Update Order Lecture 11](screenshots/03_update_order.png)

4. **Thanh toán (`POST /api/v1/orders/101/pay` – `200 OK`, chuyển sang `PAID`):**
![Pay Order Lecture 11](screenshots/04_pay_order.png)

5. **Chặn xóa đơn đã thanh toán (`DELETE /api/v1/orders/101` – `409 Conflict`):**
![Delete Conflict Lecture 11](screenshots/05_delete_conflict.png)

6. **Giao hàng (`POST /api/v1/orders/101/ship` – `200 OK`, chuyển sang `SHIPPED`):**
![Ship Order Lecture 11](screenshots/06_ship_order.png)

7. **Chặn request thiếu JWT (`GET /api/v1/orders` – `401 Unauthorized`):**
![Unauthorized Lecture 11](screenshots/07_unauthorized.png)

---

## Báo cáo kỹ thuật & Kết quả thực nghiệm chi tiết

**Môn học:** INT1405 – Distributed Systems (Lecture 11: Distributed Web Services & SOA Architecture)  
**Mã nguồn:** [order_service.py](order_service.py)  
**Đặc tả hợp đồng API:** [openapi.yaml](openapi.yaml)  
**Môi trường:** Python 3, **Flask**, **PyJWT** (HS256), **PyYAML**, kiểm thử thủ công qua **Thunder Client** và kiểm thử tự động bằng `urllib.request` trên `http://127.0.0.1:5000`.

---

## 1. Mục tiêu

Xây dựng dịch vụ quản lý đơn hàng theo kiến trúc **RESTful Richardson Level 3** kèm hợp đồng **OpenAPI 3.0.3**, đáp ứng đầy đủ năm yêu cầu kỹ thuật của bài lab Lecture 11:

- **Thiết kế tài nguyên RESTful & HTTP Verbs:** Định danh tài nguyên theo danh từ (`/api/v1/orders`, `/api/v1/orders/{order_id}`) ánh xạ chuẩn với `GET`, `POST`, `PUT`, `DELETE`, tôn trọng tính chất *Safe* và *Idempotent*.
- **Chuẩn hóa HTTP Status Codes:** Thực thi đầy đủ `200 OK`, `201 Created` (kèm header `Location`), `400 Bad Request`, `401 Unauthorized`, `404 Not Found` và `409 Conflict`.
- **Stateless JWT Bearer Filter:** Xác thực phi trạng thái bằng JSON Web Token ký **HS256** qua header `Authorization: Bearer <token>` trước khi xử lý mọi endpoint đơn hàng.
- **HATEOAS (`_links`):** Nhúng động các liên kết chuyển trạng thái hợp lệ (`pay`, `cancel`, `ship`, `update`, `delete`) trong phản hồi JSON tùy theo trạng thái hiện tại của đơn hàng.
- **Hợp đồng OpenAPI 3.0.3:** Xuất tệp đặc tả [openapi.yaml](openapi.yaml) hợp lệ mô tả toàn bộ endpoints, schema dữ liệu và cơ chế bảo mật `bearerAuth`, đồng thời phục vụ trực tiếp tại `GET /openapi.yaml`.

---

## 2. Kiến trúc hệ thống

### 2.1. Luồng xử lý yêu cầu HTTP

```text
  Client (Thunder Client / Demo)
        |
        |  HTTP/1.1 + JSON + Authorization: Bearer <JWT>
        v
  +-------------------------------------------------------------------+
  |               Flask Order Service (127.0.0.1:5000)                |
  |                                                                   |
  |  [1] Public Endpoints:                                            |
  |      - POST /api/v1/auth/token  ---> Issue HS256 JWT (PyJWT)      |
  |      - GET  /openapi.yaml       ---> Serve OpenAPI 3.0.3 YAML     |
  |                                                                   |
  |  [2] JWT Auth Filter (@app.before_request on /api/v1/orders*):    |
  |      - Verify Bearer prefix, HS256 signature & exp claim          |
  |      - Fail -> 401 Unauthorized | Pass -> attach g.claims         |
  |                                                                   |
  |  [3] Order Resource Handlers + State Machine + HATEOAS Builder:   |
  |      - CRUD (/api/v1/orders, /api/v1/orders/<id>)                 |
  |      - Transitions (/pay, /cancel, /ship)                         |
  |      - In-memory orders dict protected by threading.Lock          |
  +-------------------------------------------------------------------+
```

Dịch vụ chạy ở chế độ đa luồng (`threaded=True`). Kho lưu trữ đơn hàng `orders` và bộ đếm `next_id` (khởi đầu từ `101`) được bảo vệ bằng `threading.Lock` (`store_lock`) để bảo đảm an toàn khi nhiều request đồng thời cập nhật trạng thái đơn hàng.

### 2.2. Các thành phần chính

| Thành phần | Chức năng |
| --- | --- |
| `jwt_auth_filter()` | Hook `@app.before_request` chặn mọi request tới `/api/v1/orders*` thiếu hoặc sai chữ ký/hết hạn JWT (`401 Unauthorized`), gán `g.claims` khi hợp lệ. |
| `issue_token()` | Endpoint `POST /api/v1/auth/token` phát hành JWT ký HS256 gồm các claim `sub`, `role`, `iat`, `exp` (`TTL = 3600s`). |
| `validate_order_input(body)` | Kiểm tra biên tin cậy cho payload JSON: `item` chuỗi khác rỗng, `quantity` nguyên $\ge 1$, `total` số $> 0$; sai trả `400 Bad Request`. |
| `build_links(order_id, status)` | Sinh động khối HATEOAS `_links` dựa trên trạng thái hiện tại của đơn hàng. |
| `serialize_order(order)` | Gắn `_links` vào bản ghi đơn hàng trước khi trả JSON cho client. |
| `_transition(order_id, expected, target, action)` | Hàm chuyển trạng thái dùng chung cho `/pay`, `/cancel`, `/ship`, trả `404` nếu không tồn tại và `409 Conflict` nếu sai trạng thái nguồn. |
| `get_openapi_spec()` | Phục vụ nội dung tệp [openapi.yaml](openapi.yaml) với `Content-Type: application/yaml`. |
| `run_demo(port)` | Khởi chạy HTTP server cục bộ (`make_server`), kiểm tra parse `openapi.yaml` bằng `yaml.safe_load` và kiểm chứng toàn bộ luồng REST + JWT + HATEOAS bằng `assert`. |

---

## 3. Thiết kế tài nguyên RESTful, HTTP Verbs & Mã trạng thái

| Endpoint | HTTP Verb | Safe | Idempotent | Chức năng | Mã trạng thái |
| --- | --- | --- | --- | --- | --- |
| `/api/v1/auth/token` | `POST` | Không | Không | Cấp JWT Bearer Token | `200`, `400` |
| `/openapi.yaml` | `GET` | Có | Có | Tải đặc tả OpenAPI 3.0.3 | `200` |
| `/api/v1/orders` | `GET` | Có | Có | Lấy danh sách toàn bộ đơn hàng kèm `_links` | `200`, `401` |
| `/api/v1/orders` | `POST` | Không | Không | Tạo đơn hàng mới ở trạng thái `PENDING`, trả header `Location` | `201`, `400`, `401` |
| `/api/v1/orders/{id}` | `GET` | Có | Có | Xem chi tiết đơn hàng kèm `_links` | `200`, `401`, `404` |
| `/api/v1/orders/{id}` | `PUT` | Không | Có | Thay thế toàn bộ thông tin đơn ở trạng thái `PENDING` | `200`, `400`, `401`, `404`, `409` |
| `/api/v1/orders/{id}` | `DELETE` | Không | Có | Xóa đơn ở trạng thái `PENDING` hoặc `CANCELLED` | `200`, `401`, `404`, `409` |
| `/api/v1/orders/{id}/pay` | `POST` | Không | Không | Chuyển trạng thái `PENDING -> PAID` | `200`, `401`, `404`, `409` |
| `/api/v1/orders/{id}/cancel` | `POST` | Không | Không | Chuyển trạng thái `PENDING -> CANCELLED` | `200`, `401`, `404`, `409` |
| `/api/v1/orders/{id}/ship` | `POST` | Không | Không | Chuyển trạng thái `PAID -> SHIPPED` | `200`, `401`, `404`, `409` |

Các nguyên tắc REST được tuân thủ:
- **Stateless:** Server không lưu session người dùng; mọi request tự mang ngữ cảnh xác thực qua `Authorization: Bearer <JWT>`.
- **Idempotency:** Gọi lặp lại `PUT /api/v1/orders/101` với cùng payload tạo ra cùng một trạng thái tài nguyên trên server, giúp an toàn khi client tự động thử lại (network retry).
- **Bảo vệ toàn vẹn nghiệp vụ (`409 Conflict`):** Không cho phép sửa (`PUT`) đơn đã rời `PENDING` và không cho phép xóa (`DELETE`) đơn ở trạng thái `PAID` hoặc `SHIPPED`.

---

## 4. Mô hình HATEOAS & Máy trạng thái đơn hàng (Richardson Level 3)

### 4.1. Sơ đồ chuyển trạng thái

```text
                POST /pay                 POST /ship
   [ PENDING ] -------------> [ PAID ] --------------> [ SHIPPED ]
        |
        | POST /cancel
        v
  [ CANCELLED ] ---> (DELETE allowed)
```

### 4.2. Liên kết `_links` trả về theo từng trạng thái

| Trạng thái | Các liên kết trong `_links` | Ý nghĩa điều hướng |
| --- | --- | --- |
| `PENDING` | `self`, `update` (`PUT`), `delete` (`DELETE`), `pay` (`POST`), `cancel` (`POST`) | Đơn chưa thanh toán: cho phép sửa, xóa, thanh toán hoặc hủy. |
| `PAID` | `self`, `ship` (`POST`) | Đã thanh toán: chỉ còn hành động giao hàng; loại bỏ `pay`, `cancel`, `update`, `delete`. |
| `SHIPPED` | `self` | Trạng thái kết thúc: chỉ cho phép đọc. |
| `CANCELLED` | `self`, `delete` (`DELETE`) | Đã hủy: cho phép đọc hoặc xóa hẳn khỏi hệ thống. |

Ví dụ biểu diễn JSON của đơn hàng `101` ngay sau khi tạo (`201 Created`):

```json
{
  "id": 101,
  "item": "Distributed Systems Book",
  "quantity": 2,
  "total": 99.5,
  "status": "PENDING",
  "owner": "alice",
  "_links": {
    "self":   {"href": "/api/v1/orders/101",        "method": "GET"},
    "update": {"href": "/api/v1/orders/101",        "method": "PUT"},
    "delete": {"href": "/api/v1/orders/101",        "method": "DELETE"},
    "pay":    {"href": "/api/v1/orders/101/pay",    "method": "POST"},
    "cancel": {"href": "/api/v1/orders/101/cancel", "method": "POST"}
  }
}
```

Nhờ `_links`, client không cần hardcode luồng nghiệp vụ mà đọc trực tiếp `href` và `method` từ phản hồi (như cách `run_demo()` thực thi `pay_link = upd["_links"]["pay"]` và `ship_link = paid["_links"]["ship"]`).

---

## 5. Xác thực Stateless JWT Bearer & Hợp đồng OpenAPI 3.0.3

- **Cấu trúc JWT:** Token phát hành bởi `POST /api/v1/auth/token` dùng thuật toán **HS256** với payload `{"sub": username, "role": role, "iat": now, "exp": now + 3600}`. Bộ lọc `jwt_auth_filter()` kiểm tra tiền tố `Bearer `, giải mã và xác thực chữ ký + hạn sử dụng (`exp`) hoàn toàn phi trạng thái.
- **Đặc tả OpenAPI 3.0.3 ([openapi.yaml](openapi.yaml)):** Khai báo `openapi: 3.0.3`, `components.securitySchemes.bearerAuth` (`type: http`, `scheme: bearer`, `bearerFormat: JWT`), đầy đủ 6 schema (`TokenRequest`, `TokenResponse`, `OrderInput`, `HateoasLink`, `Order`, `ErrorResponse`) và 6 nhóm path cùng mã phản hồi tương ứng.

---

## 6. Quy trình kiểm thử

### 6.1. Kiểm thử thủ công bằng Thunder Client

1. Khởi chạy server:
   ```powershell
   python lect11/order_service.py server
   ```
2. Gửi lần lượt 8 request từ Thunder Client tới `http://127.0.0.1:5000`:
   - `POST /api/v1/auth/token` với `{"username": "alice", "role": "customer"}` để lấy `access_token`, sau đó gắn vào **Auth → Bearer**.
   - `POST /api/v1/orders` tạo đơn `101` (`201 Created`).
   - `GET /api/v1/orders/101` kiểm tra payload và `_links` (`200 OK`).
   - `PUT /api/v1/orders/101` cập nhật số lượng và tổng tiền (`200 OK`).
   - `POST /api/v1/orders/101/pay` chuyển sang `PAID` (`200 OK`).
   - `DELETE /api/v1/orders/101` thử xóa đơn đã thanh toán (`409 Conflict`).
   - `POST /api/v1/orders/101/ship` chuyển sang `SHIPPED` (`200 OK`).
   - Tắt **Auth → None** và gọi `GET /api/v1/orders` (`401 Unauthorized`).

### 6.2. Kiểm thử tự động (`demo`)

```powershell
python lect11/order_service.py demo
```

Ngoài toàn bộ luồng trên, `demo` kiểm chứng bổ sung bằng `assert`:
- Parse tệp [openapi.yaml](openapi.yaml) bằng `yaml.safe_load` xác nhận chuẩn `3.0.x` và sự tồn tại của các path.
- Chặn token giả mạo (`invalid.jwt.token` → `401`).
- Chặn payload sai (`item=""`, `quantity=0`, `total=-5` → `400 Bad Request`).
- Kiểm tra `GET /api/v1/orders/999` → `404 Not Found`.
- Tạo đơn `102`, chuyển trạng thái `cancel` → `CANCELLED`, xóa bằng `DELETE` → `200 OK`, sau đó `GET` lại xác nhận `404 Not Found`.

---

## 7. Kết quả thực nghiệm và phân tích

### 7.1. Kết quả kiểm thử thủ công qua Thunder Client

Trích nguyên văn log server khi thực hiện chuỗi request từ Thunder Client:

```text
$ python lect11/order_service.py server
[ORDER_SERVICE] Listening on http://127.0.0.1:5000 (OpenAPI: /openapi.yaml)
 * Serving Flask app 'order_service'
 * Debug mode: off
[HTTP POST /api/v1/auth/token] -> 200 OK | JWT Issued for 'alice'.
[HTTP POST /api/v1/orders] -> 201 Created | Order 101 created (PENDING).
[HTTP GET /api/v1/orders/101] -> 200 OK | Payload + HATEOAS _links returned.
[HTTP PUT /api/v1/orders/101] -> 200 OK | Order updated.
[HTTP POST /api/v1/orders/101/pay] -> JWT Validated | State Updated to PAID.
[HTTP DELETE /api/v1/orders/101] -> 409 Conflict | Cannot delete paid order.
[HTTP POST /api/v1/orders/101/ship] -> JWT Validated | State Updated to SHIPPED.
[HTTP GET /api/v1/orders] -> 401 Unauthorized | Missing Bearer token.
```

**Phân tích:** Toàn bộ chu trình từ cấp JWT, tạo đơn (`201`), đọc kèm `_links` (`200`), cập nhật idempotent (`200`), thanh toán (`PAID`), chặn xóa đơn đã thanh toán (`409 Conflict`), giao hàng (`SHIPPED`) đến chặn request thiếu Bearer token (`401`) đều hoạt động đúng ngữ nghĩa HTTP và khớp mẫu log ở Slide 39.

### 7.2. Kết quả kiểm thử tự động (`demo`)

```text
[HTTP GET /api/v1/orders] -> 401 Unauthorized | Missing Bearer token.
[HTTP GET /api/v1/orders] -> 401 Unauthorized | Invalid JWT (Invalid header padding).
[HTTP POST /api/v1/auth/token] -> 200 OK | JWT Issued for 'alice'.
[HTTP POST /api/v1/orders] -> 400 Bad Request | 'item' must be a non-empty string.
[HTTP POST /api/v1/orders] -> 201 Created | Order 101 created (PENDING).
[HTTP GET /api/v1/orders/101] -> 200 OK | Payload + HATEOAS _links returned.
[HTTP GET /api/v1/orders/999] -> 404 Not Found.
[HTTP PUT /api/v1/orders/101] -> 200 OK | Order updated.
[HTTP POST /api/v1/orders/101/pay] -> JWT Validated | State Updated to PAID.
[HTTP DELETE /api/v1/orders/101] -> 409 Conflict | Cannot delete paid order.
[HTTP POST /api/v1/orders/101/ship] -> JWT Validated | State Updated to SHIPPED.
[HTTP POST /api/v1/orders] -> 201 Created | Order 102 created (PENDING).
[HTTP POST /api/v1/orders/102/cancel] -> JWT Validated | State Updated to CANCELLED.
[HTTP DELETE /api/v1/orders/102] -> 200 OK | Order deleted.
[HTTP GET /api/v1/orders/102] -> 404 Not Found.
[DEMO] ALL CHECKS PASSED: REST CRUD, Status Codes (200/201/400/401/404/409), JWT Filter, HATEOAS, OpenAPI 3.0.
```

### 7.3. Đối chiếu tiêu chí đánh giá (Grading Rubric – Slide 39)

| Tiêu chí | Trọng số | Kiểm chứng thực tế | Kết quả |
| --- | --- | --- | --- |
| RESTful Resource Design & HTTP Verb Semantics | 35% | URI `/api/v1/orders` + `GET/POST/PUT/DELETE`, đầy đủ mã `200/201/400/404/409` và header `Location` | Đạt |
| HATEOAS Hypermedia Links & State Transitions | 25% | `_links` tự động thay đổi theo trạng thái `PENDING → PAID → SHIPPED` và `PENDING → CANCELLED`; client điều hướng trực tiếp từ `_links` | Đạt |
| JWT Authentication Filter & Error Handling | 25% | Filter `@app.before_request` xác thực HS256 JWT; chặn thiếu token (`401`), token lỗi (`401`), payload sai (`400`), xung đột trạng thái (`409`) | Đạt |
| OpenAPI 3.0 Contract Specification & Documentation | 15% | Tệp [openapi.yaml](openapi.yaml) chuẩn `3.0.3`, parse hợp lệ qua `PyYAML`, phục vụ tại `GET /openapi.yaml`, kèm báo cáo và log đầy đủ | Đạt |

---

## 8. Phân tích giới hạn và phạm vi kiểm chứng

### 8.1. Giới hạn thiết kế trong phạm vi mô phỏng

- **Lưu trữ dữ liệu trong RAM:** `orders` được giữ trong dictionary bộ nhớ; khởi động lại server sẽ xóa toàn bộ đơn hàng. Môi trường thực tế cần cơ sở dữ liệu bền vững (PostgreSQL/MongoDB).
- **Khóa ký JWT tĩnh và thiếu xác thực mật khẩu:** `JWT_SECRET` đang khai báo trực tiếp trong mã nguồn và `/api/v1/auth/token` chỉ yêu cầu `username` để phục vụ mô phỏng. Hệ thống thực tế cần xác thực người dùng (mật khẩu băm/IdP OAuth2), nạp bí mật từ KMS/biến môi trường và triển khai qua HTTPS/TLS.
- **Chưa phân quyền theo chủ sở hữu (Authorization):** JWT filter mới xác thực danh tính (`401`) chứ chưa kiểm tra `order["owner"] == g.claims["sub"]` hoặc phân biệt vai trò `admin`/`customer` (`403 Forbidden`).
- **Chưa gắn HTTP Caching headers:** Chưa cấu hình `ETag` / `Cache-Control` cho các endpoint `GET` (tính chất Cacheable trong REST).

### 8.2. Phạm vi đã và chưa kiểm chứng

Phiên thực nghiệm đã xác nhận đầy đủ qua cả Thunder Client và `demo`: REST CRUD (`GET/POST/PUT/DELETE`), đủ 6 mã trạng thái (`200`, `201`, `400`, `401`, `404`, `409`), HATEOAS `_links` cho cả 4 trạng thái (`PENDING`, `PAID`, `SHIPPED`, `CANCELLED`), JWT hợp lệ/thiếu/giả mạo và tính hợp lệ cú pháp của [openapi.yaml](openapi.yaml).

Báo cáo **chưa** kiểm chứng thực tế:
- Token hết hạn theo thời gian thực (`exp` sau `3600` giây).
- Gửi `PUT` trên đơn đã ở trạng thái `PAID` hoặc gọi `/ship` trên đơn `PENDING` (cả hai đều đã xử lý trả `409 Conflict` trong mã nguồn nhưng chưa tách thành bước gọi riêng trong `demo`).
- Kiểm tra chéo schema [openapi.yaml](openapi.yaml) bằng trình validator chuyên dụng như `openapi-spec-validator` hoặc Swagger Editor (mới kiểm tra parse YAML và khóa chính qua `PyYAML`).

---

## 9. Kết luận

Hệ thống đã hoàn thành mô phỏng dịch vụ **RESTful Order Management** đạt chuẩn **Richardson Level 3** trên nền Flask và PyJWT, kết hợp xác thực phi trạng thái bằng **JWT Bearer**, điều hướng trạng thái động qua **HATEOAS `_links`** và đặc tả hợp đồng **OpenAPI 3.0.3** ([openapi.yaml](openapi.yaml)). Kết quả kiểm thử thủ công qua Thunder Client cùng chuỗi kiểm thử tự động `demo` xác nhận toàn bộ phương thức HTTP, mã trạng thái và quy tắc chuyển trạng thái nghiệp vụ hoạt động nhất quán theo yêu cầu của Lecture 11.
