"""Phần dùng chung cho cả 4 chương trình: kết nối RabbitMQ, khai báo exchange,
khung chạy một subscriber, và lưu trạng thái ra file JSON."""

import argparse
import json
import os
import sys

import pika

# In được tiếng Việt trên console Windows
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

RABBIT_HOST = os.environ.get("RABBIT_HOST", "localhost")
RABBIT_PORT = int(os.environ.get("RABBIT_PORT", "5672"))
RABBIT_USER = os.environ.get("RABBIT_USER", "guest")
RABBIT_PASS = os.environ.get("RABBIT_PASS", "guest")

# Kênh vào của publisher: exchange kiểu fanout (chép message vào MỌI queue đang gắn)
EXCHANGE = "dang-ky"

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def connect():
    params = pika.ConnectionParameters(
        host=RABBIT_HOST,
        port=RABBIT_PORT,
        credentials=pika.PlainCredentials(RABBIT_USER, RABBIT_PASS),
    )
    try:
        connection = pika.BlockingConnection(params)
    except pika.exceptions.AMQPConnectionError:
        sys.exit(
            f"Không kết nối được RabbitMQ tại {RABBIT_HOST}:{RABBIT_PORT}. "
            "Đã chạy: docker run -d --name rabbit -p 5672:5672 -p 15672:15672 "
            "rabbitmq:4-management chưa?"
        )
    channel = connection.channel()
    # durable=True: exchange vẫn còn sau khi RabbitMQ khởi động lại
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="fanout", durable=True)
    return connection, channel


# ---------- Lưu trạng thái ra file (để tắt/bật chương trình vẫn còn dữ liệu) ----------

def load_state(filename, default):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_state(filename, state):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, filename)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def reset_state(filename):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        os.remove(path)


# ---------- Khung chung cho một subscriber ----------

def subscriber_args(description, default_queue):
    p = argparse.ArgumentParser(description=description)
    p.add_argument(
        "--queue",
        default=default_queue,
        help=f"tên queue riêng của chương trình (mặc định: {default_queue}). "
        "Câu 2: cho cả 3 chương trình cùng một tên, ví dụ --queue chung",
    )
    p.add_argument(
        "--temp",
        action="store_true",
        help="Câu 3 (cách SAI): dùng queue tạm, tự xóa khi chương trình tắt "
        "=> tắt đi thì mất thông báo",
    )
    p.add_argument(
        "--no-dedup",
        action="store_true",
        help="Câu 5 (cách SAI): không kiểm tra mã thông báo đã xử lý chưa",
    )
    p.add_argument("--reset", action="store_true", help="xóa dữ liệu đã lưu rồi chạy lại từ đầu")
    return p


def run_subscriber(name, args, handle):
    """Gắn queue vào exchange rồi nhận message.

    handle(msg: dict) -> None: xử lý một thông báo. Chỉ sau khi handle chạy xong
    (đã lưu kết quả) mới ack. Nếu handle lỗi thì nack, message quay lại queue.
    """
    connection, channel = connect()

    if args.temp:
        # Queue tạm: tên ngẫu nhiên, xóa ngay khi mất kết nối.
        # Lúc chương trình tắt không có queue nào gắn vào exchange => message bị bỏ.
        result = channel.queue_declare(queue="", exclusive=True, auto_delete=True)
        queue = result.method.queue
        kieu = "TẠM (exclusive, auto-delete) – tắt là mất"
    else:
        # Queue durable có tên cố định: vẫn còn và vẫn gom message khi chương trình tắt.
        queue = args.queue
        channel.queue_declare(queue=queue, durable=True)
        kieu = "durable – tắt vẫn giữ message"

    # Binding: từ giờ exchange sẽ chép mỗi message vào queue này
    channel.queue_bind(queue=queue, exchange=EXCHANGE)
    # Mỗi lần chỉ nhận 1 message chưa ack (để thấy rõ chia việc ở câu 2)
    channel.basic_qos(prefetch_count=1)

    def on_message(ch, method, properties, body):
        try:
            msg = json.loads(body)
        except json.JSONDecodeError:
            print(f"[{name}] Message hỏng, bỏ qua: {body!r}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return
        try:
            handle(msg)
        except Exception as e:  # lỗi khi xử lý: trả lại queue để thử lại sau
            print(f"[{name}] Lỗi khi xử lý {msg.get('id')}: {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            return
        # Manual ack: báo RabbitMQ đã xử lý xong, lúc này message mới bị xóa khỏi queue
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue=queue, on_message_callback=on_message, auto_ack=False)

    print(f"[{name}] Đang nghe exchange '{EXCHANGE}' qua queue '{queue}' ({kieu})")
    print(f"[{name}] Chống trùng: {'TẮT' if args.no_dedup else 'BẬT'}. Ctrl+C để thoát.\n")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[{name}] Dừng.")
    finally:
        try:
            connection.close()
        except Exception:
            pass


def mo_ta(msg):
    return (
        f"SV {msg['ma_sv']} – môn {msg['ma_mon']} ({msg['so_tin_chi']} TC) "
        f"[mã TB {msg['id'][:8]}]"
    )
