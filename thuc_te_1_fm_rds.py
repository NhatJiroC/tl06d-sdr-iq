"""Thực tế 1: lấy dữ liệu RDS (tên chương trình, dòng chữ) từ bản thu sóng FM thật.

Đài FM gửi kèm dữ liệu chữ trên sóng mang phụ 57 kHz. Ngay cạnh đó, ở 67 kHz,
còn một thành phần dữ liệu khác. Việc cần làm giống hệt đề TL06-D:
    57 kHz -> 0 Hz        (tín hiệu muốn giữ, như +4 kHz trong đề)
    67 kHz -> +10 kHz     (thành phần phải loại, như +12 kHz trong đề)

    python thuc_te_1_fm_rds.py
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from sdriq import do_luong, doc_ghi, loc, tin_hieu
from sdriq.ve import CAM, XANH, luu, plt

GOC = Path(__file__).parent
TEP = GOC / "du_lieu/thuc_te/fm_rds_250k_1Msamples.iq"
FS = 250000

# Mã kiểm tra của RDS: mỗi khối 26 bit gồm 16 bit dữ liệu + 10 bit kiểm tra
DA_THUC = 0x5B9
OFFSET = {"A": 0x0FC, "B": 0x198, "C": 0x168, "C'": 0x350, "D": 0x1B4}


def giai_dieu_che_fm(x, fs):
    """Tần số tức thời (Hz) = độ quay pha giữa hai mẫu liên tiếp."""
    return np.angle(x[1:] * np.conj(x[:-1])) * fs / (2 * np.pi)


def lay_bit_rds(rds, pilot, bam_pha=True):
    """Tách bit RDS. Pilot 19 kHz cho sẵn pha sóng mang gần đúng (×3) và nhịp bit (÷16).

    Trong bản thu này sóng mang RDS lệch chậm so với 3 lần pilot, nên phải bám thêm
    pha còn lại. Bình phương tín hiệu làm mất dấu ±1 của bit, chỉ còn 2 lần góc pha.
    """
    pha = np.unwrap(np.angle(pilot))
    z = rds * np.exp(-3j * pha)                         # bù pha: 57 kHz = 3 × 19 kHz
    if bam_pha:
        cua_so = 2 * (FS // 40) + 1                     # trung bình trượt khoảng 50 ms
        tl = np.cumsum(np.pad(z ** 2, (cua_so // 2 + 1, cua_so // 2)))
        goc = 0.5 * np.unwrap(np.angle(tl[cua_so:] - tl[:-cua_so]))
    else:
        goc = 0.5 * np.angle(np.mean(z ** 2))
    z = z * np.exp(-1j * goc)                           # xoay chòm sao về trục thực
    n = np.arange(len(z))
    nhip = (19000 * n / FS + pha / (2 * np.pi)) / 16    # số bit đã trôi qua, 1187,5 bit/s
    tong = np.concatenate([[0], np.cumsum(z.real)])

    def tich_phan(lech):
        k = np.arange(np.ceil(nhip[0] - lech), np.floor(nhip[-1] - lech) - 1)
        moc = [np.searchsorted(nhip, k + lech + d) for d in (0, 0.5, 1)]
        return (tong[moc[1]] - tong[moc[0]]) - (tong[moc[2]] - tong[moc[1]])

    # Mỗi bit là hai nửa trái dấu (mã biphase): chọn điểm bắt đầu cho năng lượng lớn nhất
    cac_lech = np.arange(0, 1, 1 / 32)
    lech = cac_lech[np.argmax([np.mean(np.abs(tich_phan(l))) for l in cac_lech])]
    muc = tich_phan(lech)
    bit = (muc > 0).astype(int)
    return bit[1:] ^ bit[:-1], muc / np.mean(np.abs(muc)), goc   # XOR là giải mã vi sai


def so_du(khoi):
    r = khoi
    for i in range(25, 9, -1):
        if r >> i & 1:
            r ^= DA_THUC << (i - 10)
    return r


def tach_nhom(bit):
    """Tìm các nhóm A-B-C-D đúng mã kiểm tra. Trả về (danh sách nhóm, số khối đúng)."""
    gia_tri = np.convolve(bit, 2 ** np.arange(26))[25:len(bit)].astype(int) if len(bit) > 26 else []
    loai = [{v: k for k, v in OFFSET.items()}.get(so_du(int(v))) for v in gia_tri]
    dem = np.zeros(104, int)
    thu_tu = ({"A"}, {"B"}, {"C", "C'"}, {"D"})
    for i, l in enumerate(loai):
        for j, hop_le in enumerate(thu_tu):
            if l in hop_le:
                dem[(i - 26 * j) % 104] += 1
    dau = int(np.argmax(dem))
    nhom, khoi_dung, khoi_tong = [], 0, 0
    for i in range(dau, len(loai) - 78, 104):
        dung = [loai[i + 26 * j] in thu_tu[j] for j in range(4)]
        khoi_dung += sum(dung)
        khoi_tong += 4
        nhom.append([int(gia_tri[i + 26 * j]) >> 10 if dung[j] else None for j in range(4)])
    return nhom, khoi_dung, khoi_tong


def doc_nhom(nhom):
    """Đọc mã đài (PI), tên hiển thị (PS) và dòng chữ RadioText (RT)."""
    pi, ps, rt = {}, [" "] * 8, ["_"] * 64
    ky_tu = lambda w: [chr(b) if 32 <= b < 127 else " " for b in (w >> 8, w & 255)]
    for a, b, c, d in nhom:
        if a is not None:
            pi[a] = pi.get(a, 0) + 1
        if b is None:
            continue
        kieu, ban_b = b >> 12, b >> 11 & 1
        if kieu == 0 and d is not None:
            i = (b & 3) * 2
            ps[i:i + 2] = ky_tu(d)
        elif kieu == 2 and not ban_b:
            i = (b & 15) * 4
            if c is not None:
                rt[i:i + 2] = ky_tu(c)
            if d is not None:
                rt[i + 2:i + 4] = ky_tu(d)
    return (f"{max(pi, key=pi.get):04X}" if pi else "?"), "".join(ps), "".join(rt).rstrip("_ ")


def main():
    if not TEP.exists():
        sys.exit("Chưa có dữ liệu. Chạy trước: python tai_du_lieu.py")
    x = doc_ghi.doc_iq(TEP)
    lech = float(np.mean(giai_dieu_che_fm(x, FS)))
    print(f"Đọc {len(x)} mẫu, dài {len(x)/FS:.1f} s. Đài lệch tâm {lech/1e3:+.2f} kHz -> dịch về 0")
    mpx = giai_dieu_che_fm(tin_hieu.dich_tan(x, -lech, FS), FS)
    mpx = mpx - mpx.mean()

    y = tin_hieu.dich_tan(mpx, -57000, FS)
    pilot = loc.loc(tin_hieu.dich_tan(mpx, -19000, FS), loc.thiet_ke_thong_thap(500, FS, 1001))

    # Đo mức suy giảm từng thành phần với bộ lọc đã chọn
    h = loc.thiet_ke_thong_thap(4000, FS, 301)
    z = loc.loc(y, h)
    bang = [["thanh_phan", "tan_so_goc_khz", "sau_dich_khz", "truoc_loc_db", "sau_loc_db", "suy_giam_db"]]
    goc = do_luong.cong_suat_bang(y, FS, -2400, 2400, 8192)
    for ten, f0, rong in (("Dữ liệu RDS (giữ lại)", 57000, 2400), ("Dữ liệu 67 kHz", 67000, 3000),
                          ("Âm thanh stereo 38 kHz", 38000, 14000), ("Pilot 19 kHz", 19000, 200),
                          ("Âm thanh mono", 7500, 7400)):
        t, s = (do_luong.cong_suat_bang(v, FS, f0 - 57000 - rong, f0 - 57000 + rong, 8192) - goc for v in (y, z))
        bang.append([ten, f0 / 1e3, (f0 - 57000) / 1e3, round(t, 1), round(s, 1), round(t - s, 1)])
    with open(GOC / "ket_qua/tt1_suy_giam.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(bang)
    for d in bang:
        print("   ", " | ".join(map(str, d)))

    # Tỷ lệ khối RDS đúng theo tần số cắt
    ty_le = [["bo_loc", "khoi_dung", "khoi_tong", "ty_le_phan_tram"]]
    luu_lai = None
    for ten, fc in (("Không lọc", None), ("30 kHz", 30000), ("15 kHz", 15000), ("8 kHz", 8000),
                    ("4 kHz", 4000), ("2,4 kHz", 2400), ("1 kHz", 1000), ("0,5 kHz", 500)):
        zz = y if fc is None else loc.loc(y, loc.thiet_ke_thong_thap(fc, FS, 301))
        bit, muc, goc = lay_bit_rds(zz, pilot)
        nhom, dung, tong = tach_nhom(bit)
        ty_le.append([ten, dung, tong, round(100 * dung / tong, 1)])
        if fc == 4000:
            z4 = zz
            luu_lai = (bit, muc, nhom, goc)
    with open(GOC / "ket_qua/tt1_ty_le_khoi.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(ty_le)
    for d in ty_le:
        print("   ", " | ".join(map(str, d)))

    bit, muc, nhom, goc = luu_lai
    pi, ps, rt = doc_nhom(nhom)
    troi = float((goc[-1] - goc[0]) / (2 * np.pi) / (len(goc) / FS))
    _, dung0, tong0 = tach_nhom(lay_bit_rds(z4, pilot, bam_pha=False)[0])
    print(f"Pha RDS trôi {troi:+.2f} vòng/s so với 3×pilot. Không bám pha: {dung0}/{tong0} khối đúng")
    print(f"Số bit: {len(bit)}, tốc độ {len(bit)/(len(mpx)/FS):.1f} bit/s")
    print(f"KẾT QUẢ RDS: PI = {pi}, PS = '{ps}', RT = '{rt}'")
    (GOC / "ket_qua/tt1_rds.json").write_text(json.dumps(
        {"lech_tam_hz": lech, "so_bit": len(bit), "pi": pi, "ps": ps, "rt": rt,
         "troi_pha_vong_moi_giay": troi, "khoi_dung_khong_bam_pha": dung0, "khoi_tong": tong0}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    hinh, truc = plt.subplots(3, 1, figsize=(7.2, 7.2), layout="constrained")
    f, P = do_luong.mat_do_pho(mpx, FS, 8192)
    P0 = P.max()
    truc[0].plot(f / 1e3, P - P0, color=XANH, lw=0.9)
    truc[0].set(title="a) Sau giải điều chế FM", xlim=(0, 80), ylim=(-70, 14), ylabel="Mật độ phổ (dB)")
    for f0, ten in ((7.5, "âm thanh\nmono"), (19, "pilot\n19 kHz"), (38, "stereo\n38 kHz"),
                    (57, "RDS\n57 kHz"), (67, "dữ liệu khác\n67 kHz")):
        truc[0].text(f0, 1.5, ten, ha="center", fontsize=8.5)
    f, P1 = do_luong.mat_do_pho(y, FS, 8192)
    _, P2 = do_luong.mat_do_pho(z, FS, 8192)
    truc[1].plot(f / 1e3, P1 - P0, color=XANH, lw=0.9, label="Sau khi dịch −57 kHz")
    truc[1].plot(f / 1e3, P2 - P0, color=CAM, lw=1.2, label="Sau khi lọc 4 kHz")
    truc[1].set(title="b) RDS nằm ở 0 Hz, thành phần 67 kHz nằm ở +10 kHz", xlim=(-23, 23), ylim=(-125, 5),
                ylabel="Mật độ phổ (dB)", xlabel="Tần số (kHz)")
    truc[1].legend(fontsize=8.5, loc="lower left")
    truc[2].plot(muc[:400], ".", color=XANH, ms=5)
    truc[2].axhline(0, color="#666666", lw=0.8)
    truc[2].set(title="c) Mức của 400 bit đầu, hai mức tách rõ hai phía số 0", xlabel="Thứ tự bit",
                ylabel="Mức chuẩn hóa")
    luu(hinh, GOC / "ket_qua/tt1_fm_rds.png")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
