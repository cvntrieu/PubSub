# Readme

+ Họ tên: Cao Vũ Nhật Triều 
+ Msv 23021740
+ Lớp: Lớp: 2627I_INT3105_5 (Ca 3)
+ Bài tập Thực hành Tuần 14
<br>

## 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

![alt text](image.png)

-> Cả 3 terminal đều nhận được thông báo. Code đăng ký chỉ gửi 1 lần lên exchange kiểu fanout. Exchange fanout chép message vào mọi queue đang gắn với nó. Mỗi chương trình có 1 queue riêng gắn vào exchange đó (default_queue="email", "hoc-phi", "thoi-khoa-bieu"), nên mỗi bên nhận được 1 bản (code đằng ký không gọi trực tiếp 3 chương trình Email, Học phí hay Thời khoá biểu).

```python
# common.py
    EXCHANGE = "dang-ky"
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="fanout", durable=True)
    # Mỗi queue được gắn vào exchange, broker chép message cho từng chương trình
    channel.queue_declare(queue=queue, durable=True) 
    channel.queue_bind(queue=queue, exchange=EXCHANGE)
    # Mỗi chương trình tự nhận và xử lý bản của mình
    basic_consume(queue=queue, on_message_callback=on_message, auto_ack=False)
```


## 2. Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra?

+ Thực nghiệm: 3 chương trình nhận đều dùng cùng một queue tên 'chung'. Đăng ký 6 môn (trên terminal góc dưới bên phải).

![alt text](image-1.png)

+ Khi cả 3 chương trình cùng đọc queue chung, 6 thông báo đăng ký chia nhau: Email nhận 3, Học phí nhận 2, Thời khóa biểu nhận 1 (INT3306). Không thông báo nào được 2 chương trình cùng nhận. => học phí chỉ tính 2.500.000 đ thay vì 8.500.000 đ, thời khóa biểu thiếu 5 môn, sinh viên thiếu 3 email xác nhận.
+ Giải thích: Ba cửa sổ đều in qua queue 'chung' -> cả ba đọc cùng một queue. Exchange fanout chép message theo số queue đang gắn, không theo số chương trình. Chỉ có 1 queue chung gắn vào exchange dang-ky, nên mỗi thông báo chỉ có 1 bản. Một queue có 3 consumer thì RabbitMQ giao mỗi message cho đúng 1 consumer. Consumer đó ack xong thì message bị xóa khỏi queue, hai consumer còn lại không thấy nó.

```python
# common.py
    channel.queue_bind(queue=queue, exchange=EXCHANGE)   # chung 1 queue, chỉ 1 binding

    # 3 consumer cùng đọc một queue, mỗi lần nhận 1 message, RabbitMQ phát lần lượt cho từng consumer.
    channel.basic_qos(prefetch_count=1)  # prefetch_count=1
    channel.basic_consume(queue=queue, on_message_callback=on_message, auto_ack=False)

    ch.basic_ack(delivery_tag=method.delivery_tag) # ack xong xoá message
```


## 3. Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

![alt text](image-2.png)

+ Tắt học phí, đăng ký 5 môn rồi bật lại (lệnh để dùng code tạm sai python hoc_phi.py --temp), học phí không nhận được thông báo nào trong 5 thông báo. Nguyên nhân là Queue tạm bị xóa ngay khi chương trình tắt. Lúc gửi, exchange không còn queue nào của Học phí để chép vào, Exchange dang-ky là fanout, chỉ chép message vào các queue đang gắn với nó, lúc đó chỉ còn email và thoi-khoa-bieu.

```python
# common.py
if args.temp:
    # Queue tạm (tên ngẫu nhiên), xóa ngay khi mất kết nối.
    result = channel.queue_declare(queue="", exclusive=True, auto_delete=True)
    queue = result.method.queue
```

+ Cách sửa:
Code hiện tại đã chia 2 trường hợp: Code tạm sai (dùng lệnh python hoc_phi.py --temp). Code đúng với lệnh python hoc_phi.py. 
- Queue durable có tên cố định: Queue hoc-phi không bị xóa khi Học phí tắt, và vẫn gắn với exchange. Trong lúc Học phí tắt, exchange vẫn chép thông báo vào đó. Thông báo nằm chờ trong queue. Bật lại thì chương trình mở đúng queue cũ (cùng tên hoc-phi) và nhận hết.

```python
# common.py
    queue = args.queue                                   # luôn là 'hoc-phi'
    channel.queue_declare(queue=queue, durable=True)     # durable, không auto-delete
    channel.queue_bind(queue=queue, exchange=EXCHANGE)
```

- Message persistent: Message được ghi xuống đĩa. Nếu RabbitMQ bị khởi động lại trong lúc Học phí tắt, 5 message vẫn còn.

```python
# dang_ky.py
channel.basic_publish(
    exchange=EXCHANGE,
    ...
    properties=pika.BasicProperties(
        delivery_mode=pika.DeliveryMode.Persistent,  # message persistent: ghi xuống đĩa
```

- Manual ack: chỉ báo xong sau khi đã xử lý và lưu kết quả.

```python
# common.py
channel.basic_consume(queue=queue, on_message_callback=on_message, auto_ack=False)
... # trong on_message()
    handle(msg)                                      # cộng tiền, lưu file
    ch.basic_ack(delivery_tag=method.delivery_tag)   # xong rồi mới ack
```

+ Kết quả chạy lại với code sửa, lệnh dùng code sửa python hoc_phi.py, học phí đã tính đủ cả 5 môn đăng ký:

![alt text](image-3.png)


## 4. Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

+ Không cần sửa chương trình Đăng ký (thêm subscriber không phải sửa publisher). 
- Đăng ký không biết ai nhận. Nó chỉ gửi vào exchange, trong code (exchange=EXCHANGE, routing_key="") không có tên queue hay chương trình nào. 
- Thống kê (thong_ke.py) chỉ cần tạo queue riêng thong-ke và bind vào exchange dang-ky. Từ đó broker tự chép mỗi thông báo thêm một bản cho Thống kê, Thống kê tự đăng ký nhận bằng queue riêng. Thống kê chỉ dùng các trường có sẵn ma_mon và ma_sv trong thông báo để đếm sĩ số:

```python
# thong_ke.py
args = subscriber_args(..., default_queue="thong-ke").parse_args()
...
run_subscriber(NAME, args, handle)
...
ds = si_so.setdefault(msg["ma_mon"], [])
    if msg["ma_sv"] not in ds:
        ds.append(msg["ma_sv"])

# common.py
channel.queue_declare(queue=queue, durable=True)     # tạo queue "thong-ke"
channel.queue_bind(queue=queue, exchange=EXCHANGE)   # gắn vào "dang-ky"
```

+ Sử dụng file thong_ke.py đang có. Chạy các lệnh như trong ảnh, terminal VSCode chạy thêm python dang_ky.py gui SV007 INT3105 3  và python dang_ky.py gui SV007 INT2208 3 sau khi python thong_ke.py, kết quả xuất ở cửa sổ terminal góc dưới bên phải trong ảnh:

![alt text](image-5.png)
<br> 
![alt text](image-4.png)


## 5. Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

![alt text](image-6.png)

=> Thông báo gửi 2 lần (Thử lệnh python hoc_phi.py --no-dedup) thì học phí bị cộng 2 lần, nếu Học phí không chống trùng. Nguyên nhân do RabbitMQ chỉ đảm bảo giao ít nhất 1 lần (publisher gửi lại, hoặc subscriber chết trước khi ack thì message được giao lại), còn phép + tiền không idempotent (đặc tính yêu cầu thực hiện lặp lại nhiều lần vẫn phải cho ra kết quả giống hệt như lần đầu tiên).

```python
# hoc_phi.py (args trong cmd có --no-dedup)
    tien = msg["so_tin_chi"] * args.don_gia 
    tong_tien[msg["ma_sv"]] = tong_tien.get(msg["ma_sv"], 0) + tien  # ko idempotent
```
<br>

![alt text](image-7.png)

=> Cách sửa: làm subscriber idempotent (test với lệnh python hoc_phi.py), mỗi thông báo có mã riêng, gửi lại vẫn giữ nguyên mã. Học phí lưu tập các mã đã xử lý cùng lúc với tổng tiền kiểm tra mã trước khi cộng; gặp mã đã có trong da_xu_ly thì return luôn, không cộng tiền (nhưng vẫn ack). Ghi nhớ mã cùng lúc với tổng tiền, và lưu ra file (Tổng tiền và danh sách mã được ghi trong cùng một lần ghi file. save_state() ghi ra file tạm rồi thay file cũ bằng os.replace (common.py) -> Ko xảy ra chuyện đã cộng tiền mà chưa nhớ mã hay ngược lại).

```python
# hoc_phi.py
def handle(msg): # Idempotent- thông báo nào đã cộng rồi thì ko cộng nữa
    if not args.no_dedup and msg["id"] in da_xu_ly:
        print(f"[{NAME}] BỎ QUA thông báo trùng: ...")
        return

... 
da_xu_ly.add(msg["id"])
save_state(STATE_FILE, {"tong_tien": tong_tien, "da_xu_ly": sorted(da_xu_ly)})
```