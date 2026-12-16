"""Chương trình HỌC PHÍ (subscriber): cộng số tín chỉ × đơn giá, in tổng tiền.

  python hoc_phi.py                       # queue riêng 'hoc-phi' (durable), có chống trùng
  python hoc_phi.py --don-gia 600000      # đổi đơn giá mỗi tín chỉ
  python hoc_phi.py --temp                # câu 3, cách SAI: queue tạm => tắt là mất thông báo
  python hoc_phi.py --no-dedup            # câu 5, cách SAI: nhận trùng là cộng 2 lần
  python hoc_phi.py --reset               # xóa tổng tiền đã lưu
"""

from common import load_state, mo_ta, reset_state, run_subscriber, save_state, subscriber_args

NAME = "Học phí"
STATE_FILE = "hoc_phi.json"


def vnd(x):
    return f"{x:,.0f}".replace(",", ".") + " đ"


def main():
    p = subscriber_args("Chương trình Học phí (subscriber)", default_queue="hoc-phi")
    p.add_argument("--don-gia", type=int, default=500_000, help="đơn giá 1 tín chỉ (mặc định 500.000 đ)")
    args = p.parse_args()
    if args.reset:
        reset_state(STATE_FILE)

    # Trạng thái lưu ra file: tổng tiền từng SV + các mã thông báo đã xử lý
    state = load_state(STATE_FILE, {"tong_tien": {}, "da_xu_ly": []})
    tong_tien = state["tong_tien"]
    da_xu_ly = set(state["da_xu_ly"])

    print(f"[{NAME}] Đơn giá: {vnd(args.don_gia)} / tín chỉ")

    def handle(msg):
        # Idempotent: thông báo nào đã cộng rồi thì không cộng nữa
        if not args.no_dedup and msg["id"] in da_xu_ly:
            print(f"[{NAME}] BỎ QUA thông báo trùng: {mo_ta(msg)} – đã cộng trước đó, "
                  f"tổng SV {msg['ma_sv']} vẫn là {vnd(tong_tien.get(msg['ma_sv'], 0))}")
            return

        tien = msg["so_tin_chi"] * args.don_gia
        tong_tien[msg["ma_sv"]] = tong_tien.get(msg["ma_sv"], 0) + tien
        da_xu_ly.add(msg["id"])
        # Lưu xong mới return => common.py mới ack
        save_state(STATE_FILE, {"tong_tien": tong_tien, "da_xu_ly": sorted(da_xu_ly)})

        print(f"[{NAME}] +{msg['so_tin_chi']} TC × {vnd(args.don_gia)} = {vnd(tien)}  ({mo_ta(msg)})")
        print(f"[{NAME}]   => Tổng học phí SV {msg['ma_sv']}: {vnd(tong_tien[msg['ma_sv']])}")

    run_subscriber(NAME, args, handle)


if __name__ == "__main__":
    main()
