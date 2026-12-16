"""Chương trình ĐĂNG KÝ (publisher).

Gửi thông báo "SV đã đăng ký môn" lên exchange fanout 'dang-ky'.
Không biết và không gọi trực tiếp Email / Học phí / Thời khóa biểu.
Mỗi thông báo đã gửi được lưu lại (data/dang_ky_lich_su.json) để có thể gửi lại.

Cách dùng:
  python dang_ky.py gui SV001 INT3105 3        # đăng ký 1 môn
  python dang_ky.py gui-mau SV001 --so-mon 5   # đăng ký nhanh 5 môn mẫu
  python dang_ky.py ds                         # xem các thông báo đã gửi
  python dang_ky.py gui-lai 1a2b3c4d           # gửi lại thông báo cũ (cùng mã)
  python dang_ky.py                            # chế độ menu tương tác
"""

import argparse
import json
import sys
import uuid
from datetime import datetime

import pika

from common import EXCHANGE, connect, load_state, mo_ta, save_state

HISTORY_FILE = "dang_ky_lich_su.json"

MON_MAU = [
    ("INT3105", 3),  # Kiến trúc phần mềm
    ("INT2208", 3),
    ("INT3306", 3),
    ("INT2211", 4),
    ("MAT1093", 2),
    ("PHI1006", 2),
    ("INT3401", 3),
    ("INT3507", 3),
]


def publish(channel, msg):
    channel.basic_publish(
        exchange=EXCHANGE,
        routing_key="",  # fanout bỏ qua routing key
        body=json.dumps(msg, ensure_ascii=False).encode("utf-8"),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=pika.DeliveryMode.Persistent,  # message persistent: ghi xuống đĩa
            message_id=msg["id"],
        ),
    )


def gui_moi(channel, ma_sv, ma_mon, so_tin_chi):
    msg = {
        "id": str(uuid.uuid4()),  # mã riêng của thông báo
        "ma_sv": ma_sv,
        "ma_mon": ma_mon,
        "so_tin_chi": int(so_tin_chi),
        "thoi_gian": datetime.now().isoformat(timespec="seconds"),
    }
    publish(channel, msg)
    lich_su = load_state(HISTORY_FILE, [])
    lich_su.append(msg)
    save_state(HISTORY_FILE, lich_su)
    print(f"[Đăng ký] Đã gửi: {mo_ta(msg)}  id={msg['id']}")
    return msg


def tim(ma):
    lich_su = load_state(HISTORY_FILE, [])
    khop = [m for m in lich_su if m["id"].startswith(ma)]
    if not khop:
        sys.exit(f"Không tìm thấy thông báo có mã bắt đầu bằng '{ma}'. Xem: python dang_ky.py ds")
    if len(khop) > 1:
        sys.exit(f"Có {len(khop)} thông báo khớp '{ma}', hãy gõ mã dài hơn.")
    return khop[0]


def gui_lai(channel, ma, so_lan=1):
    msg = tim(ma)
    for _ in range(so_lan):
        publish(channel, msg)  # gửi lại NGUYÊN message cũ, cùng id
        print(f"[Đăng ký] Gửi LẠI: {mo_ta(msg)}  id={msg['id']}")


def in_ds():
    lich_su = load_state(HISTORY_FILE, [])
    if not lich_su:
        print("(chưa gửi thông báo nào)")
        return
    print(f"{'#':>3}  {'Mã TB':8}  {'SV':8}  {'Môn':8}  TC  Thời gian")
    for i, m in enumerate(lich_su, 1):
        print(f"{i:>3}  {m['id'][:8]}  {m['ma_sv']:8}  {m['ma_mon']:8}  {m['so_tin_chi']:>2}  {m['thoi_gian']}")


def menu(channel):
    print("=== ĐĂNG KÝ MÔN (publisher) ===")
    while True:
        print("\n1) Đăng ký 1 môn   2) Đăng ký nhanh N môn mẫu   3) Xem đã gửi   4) Gửi lại   0) Thoát")
        chon = input("Chọn: ").strip()
        try:
            if chon == "1":
                ma_sv = input("  Mã SV: ").strip()
                ma_mon = input("  Mã môn: ").strip()
                tc = int(input("  Số tín chỉ: ").strip())
                gui_moi(channel, ma_sv, ma_mon, tc)
            elif chon == "2":
                ma_sv = input("  Mã SV: ").strip()
                n = int(input("  Số môn: ").strip() or "5")
                for ma_mon, tc in MON_MAU[:n]:
                    gui_moi(channel, ma_sv, ma_mon, tc)
            elif chon == "3":
                in_ds()
            elif chon == "4":
                in_ds()
                ma = input("  Mã TB cần gửi lại (vài ký tự đầu): ").strip()
                gui_lai(channel, ma)
            elif chon == "0":
                return
        except (ValueError, SystemExit) as e:
            print(f"  Lỗi: {e}")


def main():
    p = argparse.ArgumentParser(description="Chương trình Đăng ký (publisher)")
    sub = p.add_subparsers(dest="lenh")

    g = sub.add_parser("gui", help="gửi thông báo đăng ký 1 môn")
    g.add_argument("ma_sv")
    g.add_argument("ma_mon")
    g.add_argument("so_tin_chi", type=int)

    gm = sub.add_parser("gui-mau", help="đăng ký nhanh nhiều môn mẫu cho 1 SV")
    gm.add_argument("ma_sv")
    gm.add_argument("--so-mon", type=int, default=5)

    sub.add_parser("ds", help="xem các thông báo đã gửi")

    gl = sub.add_parser("gui-lai", help="gửi lại một thông báo cũ (giữ nguyên mã)")
    gl.add_argument("ma", help="mã thông báo (chỉ cần vài ký tự đầu)")
    gl.add_argument("--so-lan", type=int, default=1)

    args = p.parse_args()

    if args.lenh == "ds":
        in_ds()
        return

    connection, channel = connect()
    try:
        if args.lenh == "gui":
            gui_moi(channel, args.ma_sv, args.ma_mon, args.so_tin_chi)
        elif args.lenh == "gui-mau":
            for ma_mon, tc in MON_MAU[: args.so_mon]:
                gui_moi(channel, args.ma_sv, ma_mon, tc)
        elif args.lenh == "gui-lai":
            gui_lai(channel, args.ma, args.so_lan)
        else:
            menu(channel)
    finally:
        connection.close()


if __name__ == "__main__":
    main()
