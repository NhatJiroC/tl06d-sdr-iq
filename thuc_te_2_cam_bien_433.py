"""Thực tế 2: đọc cảm biến nhiệt độ không dây 433 MHz từ bản thu bằng RTL-SDR.

Cảm biến phát kiểu bật/tắt sóng mang (OOK). Thạch anh rẻ tiền làm tần số phát lệch
mỗi lần một khác, nên phải tự dò độ lệch rồi mới dịch tần và lọc.

    python thuc_te_2_cam_bien_433.py
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from sdriq import do_luong, doc_ghi, loc, tin_hieu
from sdriq.ve import CAM, XANH, luu, plt

GOC = Path(__file__).parent
TM = GOC / "du_lieu/thuc_te"
FS = 250000
HE_SO_LOC = 129


def do_lech_tan(x, fs):
    """Vị trí đỉnh phổ lớn nhất, sau khi trừ trung bình để bỏ vạch DC của RTL-SDR."""
    f, P = do_luong.mat_do_pho(x - np.mean(x), fs, 4096)
    return float(f[np.argmax(P)])


def duong_bao(x, fs, f0, fc, loc_truoc=True):
    """Dịch f0 về 0, lọc thông thấp, lấy độ lớn. Đây là chuỗi thao tác của đề TL06-D."""
    y = tin_hieu.dich_tan(x, -f0, fs)
    if loc_truoc:
        y = loc.loc(y, loc.thiet_ke_thong_thap(fc, fs, HE_SO_LOC))
    return np.abs(y)


def doc_xung(bao, fs):
    """So đường bao với một nửa đỉnh, trả về danh sách khoảng nghỉ (ms) giữa các xung."""
    muc = np.convolve(bao, np.ones(25) / 25, mode="same")       # làm mượt 0,1 ms
    nguong = (np.percentile(muc, 99.5) + np.median(muc)) / 2
    bat = np.concatenate([[0], (muc > nguong).astype(int), [0]])
    len_, xuong = np.flatnonzero(np.diff(bat) == 1), np.flatnonzero(np.diff(bat) == -1)
    giu = (xuong - len_) > 0.2e-3 * fs                          # bỏ xung ngắn hơn 0,2 ms
    len_, xuong = len_[giu], xuong[giu]
    return (len_[1:] - xuong[:-1]) / fs * 1e3, nguong


def tach_goi(nghi, so_bit):
    """Khoảng nghỉ 2 ms là bit 0, 4 ms là bit 1, dài hơn 6 ms là hết gói."""
    goi, bit = [], []
    for t in list(nghi) + [99]:
        if 1.2 < t < 6:
            bit.append(int(t > 3))
        else:
            if len(bit) == so_bit:
                goi.append(tuple(bit))
            bit = []
    return goi


def _so(bit):
    return int("".join(map(str, bit)), 2)


def _ma_kiem_tra(du_lieu, sinh=0x98, khoa=0xF1):
    """Mã kiểm tra LFSR 8 bit của cảm biến Acurite 606TX."""
    tong = 0
    for byte in du_lieu:
        for i in range(7, -1, -1):
            if byte >> i & 1:
                tong ^= khoa
            khoa = (khoa >> 1) ^ sinh if khoa & 1 else khoa >> 1
    return tong


def giai_ma_acurite(bit):
    b = [_so(bit[i:i + 8]) for i in range(0, 32, 8)]
    if not any(b) or _ma_kiem_tra(b[:3]) != b[3]:
        return None
    t = (b[1] & 0x0F) << 8 | b[2]
    return {"id": b[0], "nhiet_do": (t - 4096 if t > 2047 else t) / 10}


def giai_ma_tfa(bit):
    """36 bit, mỗi trường gửi bit thấp trước (LSB)."""
    r = [_so(bit[i:i + 8][::-1]) for i in range(0, 32, 8)]
    tong = sum((v >> 4) + (v & 15) for v in r) & 15
    if not any(r) or tong != _so(bit[32:36][::-1]):
        return None
    t = (r[2] & 0x1F) << 4 | r[1] >> 4
    am = any(bit[21:24])
    return {"id": (r[0] & 15) | (r[0] & 0xC0) >> 2, "nhiet_do": (t - 512 if am else t) / 10,
            "do_am": (r[3] & 0x7F) - 28}


def doc_cam_bien(x, f0, fc, so_bit, giai_ma, loc_truoc=True):
    """Trả về (kết quả xuất hiện nhiều nhất, số gói đúng mã kiểm tra)."""
    nghi, _ = doc_xung(duong_bao(x, FS, f0, fc, loc_truoc), FS)
    dung = [kq for kq in map(giai_ma, tach_goi(nghi, so_bit)) if kq]
    if not dung:
        return None, 0
    return max(dung, key=dung.count), len(dung)


def main():
    cac_tep = sorted(TM.glob("acurite606_*.cu8"))
    if not cac_tep:
        sys.exit("Chưa có dữ liệu. Chạy trước: python tai_du_lieu.py")

    print("A. Một cảm biến, 10 lần thu ở nhiệt độ khác nhau")
    bang = [["ban_thu", "do_lech_khz", "nhiet_do_doc_duoc", "nhiet_do_doi_chieu", "goi_dung"]]
    for tep in cac_tep:
        x = doc_ghi.doc_iq(tep)
        f0 = do_lech_tan(x, FS)
        kq, so_goi = doc_cam_bien(x, f0, 5000, 32, giai_ma_acurite)
        chuan = json.loads(tep.with_suffix(".json").read_text().splitlines()[0])
        bang.append([tep.stem[-2:], round(f0 / 1e3, 1), kq["nhiet_do"] if kq else "-",
                     chuan["temperature_C"], so_goi])
    with open(GOC / "ket_qua/tt2_nhiet_do.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(bang)
    for d in bang:
        print("   ", " | ".join(map(str, d)))

    print("B. Hai cảm biến phát cùng lúc (cộng hai bản thu thật)")
    xa, xb = doc_ghi.doc_iq(cac_tep[0]), doc_ghi.doc_iq(TM / "tfa_01.cu8")
    n = min(len(xa), len(xb))
    xa, xb = xa[:n] - xa.mean(), xb[:n] - xb.mean()
    xb = xb * np.percentile(np.abs(xa), 99) / np.percentile(np.abs(xb), 99)  # đưa về cùng độ mạnh
    tron = xa + xb
    fa, fb = do_lech_tan(xa, FS), do_lech_tan(xb, FS)
    bang2 = [["cach_xu_ly", "goi_acurite_dung", "nhiet_do_acurite", "goi_tfa_dung", "nhiet_do_tfa", "do_am_tfa"]]
    for ten, fc in (("Không lọc", None), ("fc = 60 kHz", 60000), ("fc = 30 kHz", 30000), ("fc = 20 kHz", 20000),
                    ("fc = 10 kHz", 10000), ("fc = 5 kHz", 5000), ("fc = 2 kHz", 2000)):
        ka, na = doc_cam_bien(tron, fa, fc, 32, giai_ma_acurite, fc is not None)
        kb, nb = doc_cam_bien(tron, fb, fc, 36, giai_ma_tfa, fc is not None)
        bang2.append([ten, na, ka["nhiet_do"] if ka else "-", nb, kb["nhiet_do"] if kb else "-",
                      kb["do_am"] if kb else "-"])
    with open(GOC / "ket_qua/tt2_hai_cam_bien.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(bang2)
    for d in bang2:
        print("   ", " | ".join(map(str, d)))

    h = loc.thiet_ke_thong_thap(5000, FS, HE_SO_LOC)
    y = tin_hieu.dich_tan(tron, -fa, FS)
    z = loc.loc(y, h)
    khoang = fb - fa
    yb = tin_hieu.dich_tan(xb, -fa, FS)
    sg = (do_luong.cong_suat_bang(yb, FS, khoang - 3000, khoang + 3000)
          - do_luong.cong_suat_bang(loc.loc(yb, h), FS, khoang - 3000, khoang + 3000))
    print(f"Acurite ở {fa/1e3:.1f} kHz, TFA ở {fb/1e3:.1f} kHz, cách nhau {khoang/1e3:.1f} kHz")
    print(f"Mức suy giảm tín hiệu TFA khi giữ Acurite: {sg:.1f} dB")
    (GOC / "ket_qua/tt2.json").write_text(json.dumps(
        {"f_acurite": fa, "f_tfa": fb, "khoang_cach": khoang, "suy_giam_db": sg,
         "ly_thuyet_db": float(-do_luong.db(loc.dap_ung(h, khoang, FS))[0])}, indent=2), encoding="utf-8")

    hinh, truc = plt.subplots(3, 1, figsize=(7.2, 6.8), layout="constrained")
    f, P = do_luong.mat_do_pho(tron, FS, 4096)
    truc[0].plot(f / 1e3, P - P.max(), color=XANH, lw=0.9)
    truc[0].set(title="a) Phổ khi hai cảm biến phát cùng lúc", xlim=(-125, 125), ylim=(-60, 12),
                xlabel="Tần số so với tâm thu (kHz)", ylabel="Mật độ phổ (dB)")
    truc[0].annotate("Acurite", (fa / 1e3, 0), xytext=(-6, 2), textcoords="offset points", ha="right", fontsize=9)
    truc[0].annotate("TFA", (fb / 1e3, 0), xytext=(6, 2), textcoords="offset points", fontsize=9)
    t0, t1 = 0.245, 0.345
    t = np.arange(n) / FS
    chon = (t > t0) & (t < t1)
    for ax, s, ten, mau in ((truc[1], np.abs(y), "b) Đường bao khi không lọc: hai tín hiệu chồng lên nhau", XANH),
                            (truc[2], np.abs(z), "c) Đường bao sau khi dịch và lọc 5 kHz: chỉ còn Acurite", CAM)):
        ax.plot(t[chon] * 1e3, s[chon], color=mau, lw=0.7)
        ax.set(title=ten, xlabel="Thời gian (ms)", ylabel="Biên độ", ylim=(0, 2.9), xlim=(t0 * 1e3, t1 * 1e3))
    luu(hinh, GOC / "ket_qua/tt2_hai_cam_bien.png")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
