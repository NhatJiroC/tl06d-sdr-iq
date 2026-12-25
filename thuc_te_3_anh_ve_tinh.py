"""Thực tế 3: dựng ảnh mây từ tín hiệu APT của vệ tinh thời tiết NOAA.

Vệ tinh gửi độ sáng từng điểm ảnh bằng biên độ của sóng mang phụ 2400 Hz.
Bản thu là tín hiệu thực nên phổ có hai nửa đối xứng, ở +2400 và −2400 Hz:
    +2400 Hz -> 0 Hz       (tín hiệu muốn giữ)
    −2400 Hz -> −4800 Hz   (thành phần còn lại, phải lọc bỏ)

    python thuc_te_3_anh_ve_tinh.py
"""
import csv
import json
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image

from sdriq import do_luong, loc, tin_hieu
from sdriq.ve import CAM, XANH, luu, plt

GOC = Path(__file__).parent
TEP = GOC / "du_lieu/thuc_te/noaa_apt_argentina_11025hz.wav"
F_PHU = 2400            # sóng mang phụ của APT (Hz)
DIEM_MOI_DONG = 2080    # mỗi dòng 2080 điểm, 2 dòng mỗi giây -> 4160 điểm/s
HE_SO_LOC = 65


def doc_wav(tep):
    with wave.open(str(tep)) as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise ValueError("Cần tệp WAV một kênh, 16 bit")
        fs = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    return x.astype(float) / 32767, fs


def do_sang(x, fs, fc):
    """Dịch 2400 Hz về 0, lọc thông thấp (fc=None là không lọc) rồi lấy độ lớn."""
    y = tin_hieu.dich_tan(x, -F_PHU, fs)
    if fc:
        y = loc.loc(y, loc.thiet_ke_thong_thap(fc, fs, HE_SO_LOC))
    return 2 * np.abs(y)


def mau_dong_bo():
    """Vạch đồng bộ A: 7 chu kỳ 1040 Hz, tính theo điểm ảnh ở nhịp 4160 điểm/s."""
    return np.array([-1] * 4 + [1, 1, -1, -1] * 7 + [-1] * 7, float)


def tim_dau_dong(d):
    """Vị trí đầu từng dòng (điểm ảnh, số thực).

    Vạch đồng bộ được tìm trong từng dòng, sau đó khớp một đường cong trơn qua các dòng
    đủ rõ. Cách này bỏ qua đoạn nhiễu và bù được sai lệch đồng hồ lấy mẫu.
    """
    mau = mau_dong_bo()
    khop = np.correlate(d - np.mean(d), mau, mode="valid")
    so_dong = len(khop) // DIEM_MOI_DONG
    bang = khop[:so_dong * DIEM_MOI_DONG].reshape(so_dong, DIEM_MOI_DONG)
    # cộng 40 dòng quanh giữa bản thu để có điểm xuất phát chắc chắn
    giua = so_dong // 2
    cot = int(np.argmax(bang[max(0, giua - 20):giua + 20].sum(axis=0)))
    vi_tri, ro = np.zeros(so_dong), np.zeros(so_dong)
    for chieu in (range(giua, so_dong), range(giua - 1, -1, -1)):
        c = float(cot)
        for k in chieu:
            i = k * DIEM_MOI_DONG + int(round(c)) + np.arange(-6, 7)
            i = i[(i >= 0) & (i < len(khop))]
            if len(i) == 0:
                continue
            j = i[np.argmax(khop[i])]
            vi_tri[k], ro[k] = j - k * DIEM_MOI_DONG, khop[j]
            if khop[j] > 0.5 * np.median(ro[ro > 0]):
                c += 0.1 * (vi_tri[k] - c)
    k = np.arange(so_dong)
    tot = ro > 0.6 * np.median(ro)
    bac = 3 if so_dong > 300 else 1
    for _ in range(4):                                  # khớp lặp, loại dần điểm lệch xa
        he_so = np.polyfit(k[tot] / so_dong, vi_tri[tot], bac)
        du = np.abs(vi_tri - np.polyval(he_so, k / so_dong))
        tot = (ro > 0.6 * np.median(ro)) & (du < max(1.5, 3 * np.median(du[tot])))
    return k * DIEM_MOI_DONG + np.polyval(he_so, k / so_dong)


def dung_anh(sang, fs, dau=None):
    """Lấy lại mẫu về 4160 điểm/s rồi xếp thành ảnh. Trả về (ảnh, vị trí đầu dòng).

    Truyền dau có sẵn để các ảnh dùng chung một vị trí đầu dòng khi so sánh.
    """
    t = np.arange(len(sang)) / fs
    if dau is None:
        d = np.interp(np.arange(int(t[-1] * 4160)) / 4160, t, sang)
        dau = tim_dau_dong(d)
        dau = dau[(dau >= 0) & (dau + DIEM_MOI_DONG < len(d))]
    diem = dau[:, None] + np.arange(DIEM_MOI_DONG)
    return np.interp(diem / 4160, t, sang), dau


def ve_xam(anh):
    thap, cao = np.percentile(anh, [2, 98])
    return np.clip((anh - thap) / (cao - thap), 0, 1)


def main():
    if not TEP.exists():
        sys.exit("Chưa có dữ liệu. Chạy trước: python tai_du_lieu.py")
    x, fs = doc_wav(TEP)
    print(f"Đọc {len(x)} mẫu, fs = {fs} Hz, dài {len(x)/fs/60:.1f} phút")
    y = tin_hieu.dich_tan(x, -F_PHU, fs)
    h = loc.thiet_ke_thong_thap(2080, fs, HE_SO_LOC)
    z = loc.loc(y, h)

    kq = {}
    # Đo trên 60 s giữa lượt bay, nơi tín hiệu mạnh nhất
    giua = slice(len(x) // 2, len(x) // 2 + 60 * fs)
    for ten, f0 in (("giu_lai_0", 0), ("con_lai_4800", -4800)):
        t, s = (do_luong.cong_suat_bang(v[giua], fs, f0 - 30, f0 + 30, 8192) for v in (y, z))
        kq[ten] = {"truoc_db": t, "sau_db": s, "suy_giam_db": t - s,
                   "ly_thuyet_db": float(-do_luong.db(loc.dap_ung(h, f0, fs))[0])}
        print(f"Thành phần {f0:+5d} Hz: suy giảm {t - s:.2f} dB (lý thuyết {kq[ten]['ly_thuyet_db']:.2f} dB)")

    # So sánh theo tần số cắt: gợn sóng còn lại trên vùng phẳng và độ rõ của vạch đồng bộ
    bang = [["tan_so_cat_hz", "gon_song_phan_tram", "do_tuong_phan_vach_dong_bo_phan_tram"]]
    anh = {}
    _, dau_chung = dung_anh(do_sang(x, fs, 2080)[giua], fs)
    for fc in (None, 4500, 3000, 2080, 1000, 500):
        s = do_sang(x, fs, fc)[giua]
        # biên độ hiệu dụng của gợn quanh 4800 Hz so với độ sáng trung bình
        P = 10 ** (do_luong.cong_suat_bang(s - s.mean(), fs, 4700, 4900, 8192) / 10)
        gon = 100 * np.sqrt(2 * P) / np.mean(s)
        dong, _ = dung_anh(s, fs, dau_chung)
        anh[fc] = dong
        tb = np.median(dong, axis=0)[:len(mau_dong_bo())]
        m = mau_dong_bo()[4:32]
        tuong_phan = 100 * (tb[4:32][m > 0].mean() - tb[4:32][m < 0].mean()) / np.mean(s)
        bang.append([fc or "Không lọc", round(gon, 2), round(tuong_phan, 1)])
    with open(GOC / "ket_qua/tt3_tan_so_cat.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(bang)
    for d in bang:
        print("   ", " | ".join(map(str, d)))

    a, dau = dung_anh(do_sang(x, fs, 2080), fs)
    kq["so_dong"], kq["so_diem"] = a.shape
    kq["lech_dong_ho_ppm"] = float((np.mean(np.diff(dau)) / DIEM_MOI_DONG - 1) * 1e6)
    print(f"Dựng được ảnh {a.shape[0]} dòng × {a.shape[1]} điểm, "
          f"đồng hồ lấy mẫu lệch {kq['lech_dong_ho_ppm']:+.0f} ppm")
    a = a[::-1, ::-1]       # vệ tinh bay từ nam lên bắc nên xoay 180° để hướng bắc ở trên
    (GOC / "ket_qua/tt3.json").write_text(json.dumps(kq, indent=2), encoding="utf-8")
    Image.fromarray(np.uint8(255 * ve_xam(a))).save(GOC / "ket_qua/tt3_anh_day_du.png")

    hinh, truc = plt.subplots(2, 1, figsize=(7.2, 4.9), layout="constrained")
    f, P1 = do_luong.mat_do_pho(y[giua], fs, 4096)
    _, P2 = do_luong.mat_do_pho(z[giua], fs, 4096)
    truc[0].plot(f / 1e3, P1 - P1.max(), color=XANH, lw=0.9, label="Sau khi dịch −2,4 kHz")
    truc[0].plot(f / 1e3, P2 - P1.max(), color=CAM, lw=1.1, label="Sau khi lọc 2,08 kHz")
    truc[0].set(title="a) Phổ trước và sau khi lọc", xlabel="Tần số (kHz)", ylabel="Mật độ phổ (dB)",
                xlim=(-5.5, 5.5), ylim=(-125, 28))
    truc[0].legend(fontsize=8.5, loc="upper right", ncol=2)
    i0 = giua.start + int(0.1 * fs)
    khung = slice(i0, i0 + int(0.02 * fs))
    t = np.arange(khung.stop - khung.start) / fs * 1e3
    truc[1].plot(t, do_sang(x, fs, None)[khung], color=XANH, lw=1, label="Không lọc")
    truc[1].plot(t, do_sang(x, fs, 2080)[khung], color=CAM, lw=1.8, label="Đã lọc")
    truc[1].set(title="b) Độ sáng tính được trong 20 ms", xlabel="Thời gian (ms)", ylabel="Độ sáng", xlim=(0, 20))
    truc[1].set_ylim(-0.02, 0.58)
    truc[1].legend(fontsize=8.5, loc="upper right", ncol=2)
    luu(hinh, GOC / "ket_qua/tt3_pho_do_sang.png")

    hinh, truc = plt.subplots(1, 3, figsize=(7.2, 2.75), layout="constrained")
    for ax, fc, ten in zip(truc, (None, 2080, 500), ("a) Không lọc", "b) Lọc 2080 Hz", "c) Lọc 500 Hz")):
        ax.imshow(ve_xam(anh[fc][-110:, 620:840][::-1, ::-1]), cmap="gray", aspect="equal", interpolation="nearest")
        ax.set_title(ten)
        ax.axis("off")
    luu(hinh, GOC / "ket_qua/tt3_so_sanh.png")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    (GOC / "ket_qua").mkdir(exist_ok=True)
    main()
