"""Dọn dẹp để làm lại thí nghiệm từ đầu: xóa các queue của bài và thư mục data/.

  python don_dep.py            # xóa queue + dữ liệu đã lưu
  python don_dep.py --giu-data # chỉ xóa queue
"""

import argparse
import shutil

from common import DATA_DIR, EXCHANGE, connect

QUEUES = ["email", "hoc-phi", "thoi-khoa-bieu", "thong-ke", "chung"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--giu-data", action="store_true", help="không xóa thư mục data/")
    args = p.parse_args()

    connection, channel = connect()
    for q in QUEUES:
        channel.queue_delete(queue=q)
        print(f"Đã xóa queue '{q}' (nếu có)")
    channel.exchange_delete(exchange=EXCHANGE)
    print(f"Đã xóa exchange '{EXCHANGE}'")
    connection.close()

    if not args.giu_data:
        shutil.rmtree(DATA_DIR, ignore_errors=True)
        print("Đã xóa thư mục data/ (lịch sử gửi, tổng học phí, TKB, sĩ số)")


if __name__ == "__main__":
    main()
