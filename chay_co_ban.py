"""TL06-D: dịch tín hiệu +4 kHz về 0 Hz, lọc thông thấp, đo mức suy giảm của phần còn lại.

Chạy với tham số của đề:      python chay_co_ban.py
Đổi một tham số để so sánh:   python chay_co_ban.py --fc 6000
                              python chay_co_ban.py --so-he-so 33 --cua-so hann
Dùng tệp I/Q có sẵn:          python chay_co_ban.py --tep du_lieu/mau/tl06d_4k_12k.cs16
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

from sdriq import do_luong, doc_ghi, loc, tin_hieu
from sdriq.ve import CAM, XANH, luu, plt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
GOC = Path(__file__).parent


def xu_ly(x, fs, f_chon, f_con_lai, fc, so_he_so, cua_so):
    """Chuỗi xử lý chính của đề: dịch tần -> lọc -> đo."""
    y = tin_hieu.dich_tan(x, -f_chon, fs)
    h = loc.thiet_ke_thong_thap(fc, fs, so_he_so, cua_so)
    z = loc.loc(y, h)
    f_moi = f_con_lai - f_chon
    kq = {
        "bien_do_chon_truoc": do_luong.bien_do_tai(y, 0, fs, so_he_so),
        "bien_do_chon_sau": do_luong.bien_do_tai(z, 0, fs, so_he_so),
        "bien_do_con_lai_truoc": do_luong.bien_do_tai(y, f_moi, fs, so_he_so),
        "bien_do_con_lai_sau": do_luong.bien_do_tai(z, f_moi, fs, so_he_so),
        "suy_giam_chon_db": do_luong.suy_giam(y, z, 0, fs, so_he_so),
        "suy_giam_con_lai_db": do_luong.suy_giam(y, z, f_moi, fs, so_he_so),
        "suy_giam_ly_thuyet_db": float(-do_luong.db(loc.dap_ung(h, f_moi, fs))[0]),
        "tan_so_con_lai_sau_dich": f_moi,
    }
    return y, h, z, kq


def ve_ba_pho(x, y, z, h, fs, tep):
    hinh, truc = plt.subplots(3, 1, figsize=(7.2, 7.4), sharex=True, layout="constrained")
    for t, s, ten in zip(truc, (x, y, z), ("a) Tín hiệu đọc từ tệp I/Q",
                                          "b) Sau khi dịch tần −4 kHz",
                                          "c) Sau khi lọc thông thấp")):
        f, P = do_luong.pho(s, fs)
        t.plot(f / 1e3, P, color=XANH, lw=0.8)
        t.set(title=ten, ylabel="Biên độ (dB)", ylim=(-130, 12), xlim=(-fs / 2e3, fs / 2e3))
    ff = np.linspace(-fs / 2, fs / 2, 2001)
    truc[1].plot(ff / 1e3, do_luong.db(loc.dap_ung(h, ff, fs)), color=CAM, lw=1.4,
                 label="Đáp ứng bộ lọc sẽ dùng")
    truc[1].legend(loc="upper left", fontsize=9)
    for t, s, cac_f in ((truc[0], x, (4000, 12000)), (truc[1], y, (0, 8000)), (truc[2], z, (0, 8000))):
        for f0 in cac_f:
            a = do_luong.db(do_luong.bien_do_tai(s, f0, fs, len(h)))
            nhan = f"{f0/1e3:+.0f} kHz: {a:.1f} dB".replace("+0 ", "0 ").replace(".", ",").replace("-", "−")
            trai = f0 == 0
            t.annotate(nhan, (f0 / 1e3, a), xytext=(-6 if trai else 6, 0), textcoords="offset points",
                       fontsize=9, va="center", ha="right" if trai else "left",
                       bbox={"fc": "white", "ec": "none", "pad": 1.2, "alpha": 0.9})
    truc[2].set_xlabel("Tần số (kHz)")
    luu(hinh, tep)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tep", help="tệp I/Q đầu vào; bỏ trống thì chương trình tự sinh")
    p.add_argument("--fs", type=float, default=48000, help="tần số lấy mẫu (Hz)")
    p.add_argument("--f-chon", type=float, default=4000, help="tần số tín hiệu muốn giữ (Hz)")
    p.add_argument("--f-con-lai", type=float, default=12000, help="tần số thành phần còn lại (Hz)")
    p.add_argument("--fc", type=float, default=4000, help="tần số cắt bộ lọc (Hz)")
    p.add_argument("--so-he-so", type=int, default=65, help="số hệ số FIR (số lẻ)")
    p.add_argument("--cua-so", default="hamming", choices=list(loc.CUA_SO))
    a = p.parse_args()

    (GOC / "ket_qua").mkdir(exist_ok=True)
    tep = Path(a.tep) if a.tep else GOC / "du_lieu/mau/tl06d_4k_12k.cs16"
    if not a.tep:
        tep.parent.mkdir(parents=True, exist_ok=True)
        x0 = tin_hieu.tao_tin_hieu_tl06d(a.fs, int(a.fs), a.f_chon, a.f_con_lai)
        doc_ghi.ghi_iq(tep, x0)
        doc_ghi.ghi_iq(tep.with_suffix(".csv"), x0[:2000])
    x = doc_ghi.doc_iq(tep)
    y, h, z, kq = xu_ly(x, a.fs, a.f_chon, a.f_con_lai, a.fc, a.so_he_so, a.cua_so)

    print(f"Tệp: {tep.name}, {len(x)} mẫu, fs = {a.fs:.0f} Hz, dài {len(x)/a.fs:.2f} s")
    print(f"Bộ lọc: fc = {a.fc:.0f} Hz, {a.so_he_so} hệ số, cửa sổ {a.cua_so}, trễ {(a.so_he_so-1)//2} mẫu")
    print(f"Tín hiệu giữ lại  {a.f_chon:+.0f} Hz -> 0 Hz    : {kq['bien_do_chon_truoc']:.4f} -> "
          f"{kq['bien_do_chon_sau']:.4f}  (thay đổi {-kq['suy_giam_chon_db']:+.4f} dB)")
    print(f"Thành phần còn lại {a.f_con_lai:+.0f} Hz -> {kq['tan_so_con_lai_sau_dich']:+.0f} Hz : "
          f"{kq['bien_do_con_lai_truoc']:.4f} -> {kq['bien_do_con_lai_sau']:.6f}")
    print(f"MỨC SUY GIẢM ĐO ĐƯỢC = {kq['suy_giam_con_lai_db']:.2f} dB "
          f"(lý thuyết {kq['suy_giam_ly_thuyet_db']:.2f} dB)")
    if not a.tep and (a.fc, a.so_he_so, a.cua_so) == (4000, 65, "hamming"):
        ve_ba_pho(x, y, z, h, a.fs, GOC / "ket_qua/co_ban_pho.png")
        (GOC / "ket_qua/co_ban.json").write_text(json.dumps(kq, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
