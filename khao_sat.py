"""Khảo sát mở rộng trên tín hiệu của đề TL06-D, mỗi thành viên phụ trách một phần.

    python khao_sat.py dich     sai số dịch tần và thứ tự thao tác   (phần 1)
    python khao_sat.py loc      tần số cắt, số hệ số, loại cửa sổ     (phần 2)
    python khao_sat.py giam     giảm mẫu, gập phổ và nhiễu            (phần 3)
    python khao_sat.py          chạy cả ba
"""
import csv
import sys
from pathlib import Path

import numpy as np

from chay_co_ban import xu_ly
from sdriq import do_luong, loc, tin_hieu
from sdriq.ve import CAM, CHU_PHU, NGOC, XANH, luu, plt

KQ = Path(__file__).parent / "ket_qua"
FS = 48000


def ghi_bang(ten, tieu_de, dong):
    with open(KQ / ten, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(tieu_de)
        w.writerows(dong)
    print(f"  đã lưu {KQ / ten}")
    for d in [tieu_de] + dong:
        print("   ", " | ".join(str(v) for v in d))


def phan_dich(x):
    print("PHẦN 1. Dịch tần")
    h = loc.thiet_ke_thong_thap(4000, FS, 65)
    dong = []
    for lech in (0, 100, 500, 1000, 2000, 3000, 4000):
        y = tin_hieu.dich_tan(x, -4000 + lech, FS)
        z = loc.loc(y, h)
        dong.append([lech, round(do_luong.suy_giam(y, z, lech, FS, 65), 2),
                     8000 + lech, round(do_luong.suy_giam(y, z, 8000 + lech, FS, 65), 2)])
    ghi_bang("ks1_sai_so_dich.csv", ["sai_so_dich_hz", "ton_hao_tin_hieu_giu_db",
                                     "vi_tri_con_lai_hz", "suy_giam_con_lai_db"], dong)

    # Thứ tự thao tác và dấu của độ dịch
    a4, a12 = (do_luong.bien_do_tai(x, f, FS) for f in (4000, 12000))
    cach = {}
    cach["Dịch −4 kHz rồi lọc (đúng)"] = (loc.loc(tin_hieu.dich_tan(x, -4000, FS), h), 0, 8000)
    cach["Lọc trước rồi mới dịch"] = (tin_hieu.dich_tan(loc.loc(x, h), -4000, FS), 0, 8000)
    cach["Dịch nhầm dấu (+4 kHz) rồi lọc"] = (loc.loc(tin_hieu.dich_tan(x, 4000, FS), h), 8000, 16000)
    dong = [[ten, f1, round(-do_luong.db(do_luong.bien_do_tai(s, f1, FS, 65) / a4), 2),
             f2, round(-do_luong.db(do_luong.bien_do_tai(s, f2, FS, 65) / a12), 2)]
            for ten, (s, f1, f2) in cach.items()]
    dong = [[d[0], d[1], float(d[2]), d[3], float(d[4])] for d in dong]
    ghi_bang("ks1_thu_tu.csv", ["cach_lam", "vi_tri_tin_hieu_4k_hz", "ton_hao_4k_db",
                                "vi_tri_tin_hieu_12k_hz", "suy_giam_12k_db"], dong)


def phan_loc(x):
    print("PHẦN 2. Bộ lọc")
    dong = []
    for fc in (1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000):
        kq = xu_ly(x, FS, 4000, 12000, fc, 65, "hamming")[3]
        dong.append([fc, round(kq["suy_giam_con_lai_db"], 2), round(kq["suy_giam_ly_thuyet_db"], 2)])
    ghi_bang("ks2_tan_so_cat.csv", ["fc_hz", "suy_giam_do_db", "suy_giam_ly_thuyet_db"], dong)

    cua_so, so_he_so = ("chu_nhat", "hamming", "blackman"), (9, 17, 33, 65, 97, 129)
    ff = np.linspace(8000, FS / 2, 4001)
    dong, do, xau = [], {}, {}
    for M in so_he_so:
        for w in cua_so:
            _, h, _, kq = xu_ly(x, FS, 4000, 12000, 4000, M, w)
            do[w, M] = kq["suy_giam_con_lai_db"]
            xau[w, M] = float(-do_luong.db(loc.dap_ung(h, ff, FS)).max())
            dong.append([M, w, round(do[w, M], 2), round(xau[w, M], 2), (M - 1) // 2,
                         round((M - 1) / 2 / FS * 1e3, 3)])
    ghi_bang("ks2_so_he_so_cua_so.csv", ["so_he_so", "cua_so", "suy_giam_tai_8k_db",
                                         "suy_giam_kem_nhat_tu_8k_db", "tre_mau", "tre_ms"], dong)

    ten = {"chu_nhat": "Chữ nhật", "hamming": "Hamming", "blackman": "Blackman"}
    hinh, (t1, t2) = plt.subplots(1, 2, figsize=(7.4, 3.5), layout="constrained")
    ff = np.linspace(0, 16000, 3001)
    for w, mau in zip(cua_so, (XANH, CAM, NGOC)):
        t1.plot(ff / 1e3, do_luong.db(loc.dap_ung(loc.thiet_ke_thong_thap(4000, FS, 65, w), ff, FS)),
                color=mau, lw=1.2, label=ten[w])
        t2.plot(so_he_so, [xau[w, M] for M in so_he_so], "o-", color=mau, ms=5, label=ten[w])
    t1.axvline(8, color=CHU_PHU, lw=1, ls="--")
    t1.text(8.2, -12, "8 kHz", fontsize=9, color=CHU_PHU)
    t1.set(title="a) Đáp ứng tần số, 65 hệ số", xlabel="Tần số (kHz)", ylabel="Độ lợi (dB)", ylim=(-125, 5))
    t2.set(title="b) Suy giảm kém nhất từ 8 kHz trở lên", xlabel="Số hệ số bộ lọc",
           ylabel="Suy giảm (dB)", xticks=so_he_so, ylim=(0, 110))
    t1.legend(fontsize=8.5, loc="upper right")
    t2.legend(fontsize=8.5, loc="upper left")
    luu(hinh, KQ / "ks2_bo_loc.png")


def phan_giam(x):
    print("PHẦN 3. Giảm mẫu và nhiễu")
    y = tin_hieu.dich_tan(x, -4000, FS)
    h = loc.thiet_ke_thong_thap(4000, FS, 65)
    z = loc.loc(y, h)
    chuan = do_luong.bien_do_tai(y, 0, FS, 65)
    dong = []
    for D in (2, 3, 4, 5, 6, 8):
        fs2 = FS / D
        gap = (8000 + fs2 / 2) % fs2 - fs2 / 2
        sai = []
        for s in (y, z):
            g = loc.giam_mau(s[65:-65], D)
            sai.append(100 * abs(do_luong.bien_do_tai(g, 0, fs2) - chuan) / chuan)
        dong.append([D, round(fs2), round(gap), round(sai[0], 3), round(sai[1], 3)])
    ghi_bang("ks3_giam_mau.csv", ["he_so_giam_mau", "fs_moi_hz", "8k_gap_ve_hz",
                                  "sai_so_khong_loc_phan_tram", "sai_so_co_loc_phan_tram"], dong)

    hinh, truc = plt.subplots(1, 2, figsize=(7.4, 3.1), sharey=True, layout="constrained")
    for t, s, ten in zip(truc, (y, z), ("a) Giảm mẫu 5 lần, không lọc", "b) Lọc rồi giảm mẫu 5 lần")):
        f, P = do_luong.pho(loc.giam_mau(s[65:-65], 5), FS / 5)
        t.plot(f / 1e3, P, color=XANH, lw=0.9)
        t.set(title=ten, xlabel="Tần số (kHz)", xlim=(-4.8, 4.8), ylim=(-125, 12))
    truc[0].set_ylabel("Biên độ (dB)")
    truc[0].annotate("8 kHz bị gập\nvề −1,6 kHz", (-1.6, -8), xytext=(-4.5, -28), fontsize=9)
    truc[1].annotate("còn −71,6 dB", (-1.6, -71.6), xytext=(-4.5, -62), fontsize=9)
    luu(hinh, KQ / "ks3_gap_pho.png")

    # Lọc cũng giảm nhiễu: SNR trước/sau với nhiễu mạnh
    dong = []
    s0 = tin_hieu.tao_don_tan(0, FS, len(x), 0.4)
    for snr in (0, 10, 20):
        r = tin_hieu.them_nhieu(s0, snr, 0.16, seed=7)
        for fc in (1000, 2000, 4000):
            h = loc.thiet_ke_thong_thap(fc, FS, 65)
            n = (loc.loc(r, h) - loc.loc(s0, h))[65:-65]
            ra = 10 * np.log10(0.16 / np.mean(np.abs(n) ** 2))
            dong.append([snr, fc, round(ra, 2), round(ra - snr, 2), round(-10 * np.log10(np.sum(h ** 2)), 2)])
    ghi_bang("ks3_nhieu.csv", ["snr_vao_db", "fc_hz", "snr_ra_db", "cai_thien_do_db",
                               "cai_thien_ly_thuyet_db"], dong)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    KQ.mkdir(exist_ok=True)
    x = tin_hieu.tao_tin_hieu_tl06d()
    chon = sys.argv[1] if len(sys.argv) > 1 else "tat_ca"
    phan = {"dich": phan_dich, "loc": phan_loc, "giam": phan_giam}
    if chon != "tat_ca" and chon not in phan:
        sys.exit(__doc__)
    for ten, ham in phan.items():
        if chon in (ten, "tat_ca"):
            ham(x)
