"""(Câu 4) Chương trình THỐNG KÊ SĨ SỐ từng môn – subscriber thêm vào SAU.

Chỉ cần tạo queue riêng 'thong-ke' và bind vào exchange 'dang-ky'.
Không sửa một dòng nào trong dang_ky.py.

  python thong_ke.py
"""

from common import load_state, mo_ta, reset_state, run_subscriber, save_state, subscriber_args

NAME = "Thống kê"
STATE_FILE = "thong_ke.json"


def main():
    args = subscriber_args("Chương trình Thống kê sĩ số (subscriber)", default_queue="thong-ke").parse_args()
    if args.reset:
        reset_state(STATE_FILE)

    state = load_state(STATE_FILE, {"si_so": {}, "da_xu_ly": []})
    si_so = state["si_so"]  # ma_mon -> danh sách mã SV
    da_xu_ly = set(state["da_xu_ly"])

    def handle(msg):
        if not args.no_dedup and msg["id"] in da_xu_ly:
            print(f"[{NAME}] BỎ QUA thông báo trùng: {mo_ta(msg)}")
            return
        ds = si_so.setdefault(msg["ma_mon"], [])
        if msg["ma_sv"] not in ds:
            ds.append(msg["ma_sv"])
        da_xu_ly.add(msg["id"])
        save_state(STATE_FILE, {"si_so": si_so, "da_xu_ly": sorted(da_xu_ly)})

        print(f"[{NAME}] Nhận: {mo_ta(msg)}")
        print(f"[{NAME}]   Sĩ số hiện tại:")
        for ma_mon in sorted(si_so):
            print(f"[{NAME}]     {ma_mon}: {len(si_so[ma_mon])} SV")

    run_subscriber(NAME, args, handle)


if __name__ == "__main__":
    main()
