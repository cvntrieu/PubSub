# Readme

## 1. Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

![alt text](image.png)

-> Cả 3 terminal đều nhận được thông báo. Code đăng ký chỉ gửi 1 lần lên exchange kiểu fanout. Exchange fanout chép message vào mọi queue đang gắn với nó. Mỗi chương trình có 1 queue riêng gắn vào exchange đó, nên mỗi bên nhận được 1 bản. Code đằng ký không gọi trực tiếp 3 chương trình Email, Học phí hay Thời khoá biểu.

// common.py
channel.queue_declare(queue=queue, durable=True)
channel.queue_bind(queue=queue, exchange=EXCHANGE)

