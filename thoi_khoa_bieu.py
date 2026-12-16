"""Chương trình THỜI KHÓA BIỂU (subscriber): thêm môn, in danh sách môn của SV.

  python thoi_khoa_bieu.py                # queue riêng 'thoi-khoa-bieu' (durable)
"""

from common import load_state, mo_ta, reset_state, run_subscriber, save_state, subscriber_args

NAME = "TKB"
STATE_FILE = "thoi_khoa_bieu.json"


def main():
    args = subscriber_args("Chương trình Thời khóa biểu (subscriber)", default_queue="thoi-khoa-bieu").parse_args()
    if args.reset:
        reset_state(STATE_FILE)

    state = load_state(STATE_FILE, {"mon_hoc": {}, "da_xu_ly": []})
    mon_hoc = state["mon_hoc"]  # ma_sv -> danh sách {ma_mon, so_tin_chi}
    da_xu_ly = set(state["da_xu_ly"])

    def handle(msg):
        if not args.no_dedup and msg["id"] in da_xu_ly:
            print(f"[{NAME}] BỎ QUA thông báo trùng: {mo_ta(msg)}")
            return

        ds = mon_hoc.setdefault(msg["ma_sv"], [])
        ds.append({"ma_mon": msg["ma_mon"], "so_tin_chi": msg["so_tin_chi"]})
        da_xu_ly.add(msg["id"])
        save_state(STATE_FILE, {"mon_hoc": mon_hoc, "da_xu_ly": sorted(da_xu_ly)})

        print(f"[{NAME}] Thêm môn {msg['ma_mon']} cho SV {msg['ma_sv']}  [mã TB {msg['id'][:8]}]")
        print(f"[{NAME}]   Thời khóa biểu SV {msg['ma_sv']} ({len(ds)} môn):")
        for i, m in enumerate(ds, 1):
            print(f"[{NAME}]     {i}. {m['ma_mon']} ({m['so_tin_chi']} TC)")

    run_subscriber(NAME, args, handle)


if __name__ == "__main__":
    main()
