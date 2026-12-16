"""Chương trình EMAIL (subscriber): in "Đã gửi email cho SV ...".

  python email_service.py                 # queue riêng 'email' (durable)
  python email_service.py --queue chung   # câu 2: dùng chung queue với chương trình khác
"""

from common import load_state, mo_ta, reset_state, run_subscriber, save_state, subscriber_args

NAME = "Email"
STATE_FILE = "email.json"


def main():
    args = subscriber_args("Chương trình Email (subscriber)", default_queue="email").parse_args()
    if args.reset:
        reset_state(STATE_FILE)
    state = load_state(STATE_FILE, {"da_xu_ly": []})
    da_xu_ly = set(state["da_xu_ly"])

    def handle(msg):
        if not args.no_dedup and msg["id"] in da_xu_ly:
            print(f"[{NAME}] BỎ QUA thông báo trùng: {mo_ta(msg)} – email đã gửi trước đó")
            return
        print(
            f"[{NAME}] Đã gửi email cho SV {msg['ma_sv']}: "
            f"bạn đã đăng ký thành công môn {msg['ma_mon']} ({msg['so_tin_chi']} tín chỉ). "
            f"[mã TB {msg['id'][:8]}]"
        )
        da_xu_ly.add(msg["id"])
        save_state(STATE_FILE, {"da_xu_ly": sorted(da_xu_ly)})

    run_subscriber(NAME, args, handle)


if __name__ == "__main__":
    main()
