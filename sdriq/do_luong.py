"""Đo phổ, đo biên độ từng thành phần và tính mức suy giảm."""
import numpy as np

SAN_DB = 1e-15


def db(ty_so_bien_do):
    return 20 * np.log10(np.maximum(np.abs(ty_so_bien_do), SAN_DB))


def pho(x, fs):
    """Phổ biên độ hai phía (dB) với cửa sổ Hann, chuẩn hóa để đơn tần A cho đỉnh A."""
    w = np.hanning(len(x))
    X = np.fft.fftshift(np.fft.fft(x * w)) / w.sum()
    return np.fft.fftshift(np.fft.fftfreq(len(x), 1 / fs)), db(X)


def mat_do_pho(x, fs, nfft=4096):
    """Mật độ phổ công suất trung bình nhiều đoạn (Welch), đơn vị dB/Hz."""
    w = np.hanning(nfft)
    buoc = nfft // 2
    tong, dem = np.zeros(nfft), 0
    for i in range(0, len(x) - nfft + 1, buoc):
        tong += np.abs(np.fft.fft(x[i:i + nfft] * w)) ** 2
        dem += 1
    P = tong / dem / (fs * np.sum(w ** 2))
    return np.fft.fftshift(np.fft.fftfreq(nfft, 1 / fs)), 10 * np.log10(np.fft.fftshift(P) + 1e-30)


def bien_do_tai(x, tan_so, fs, bo_dau=0):
    """Biên độ của thành phần đơn tần tại tan_so.

    Nhân tín hiệu với exp(-j2πft) có cửa sổ Hann rồi lấy trung bình.
    bo_dau: số mẫu bỏ ở mỗi đầu để tránh đoạn quá độ của bộ lọc.
    """
    if bo_dau:
        x = x[bo_dau:-bo_dau]
    n = np.arange(len(x))
    w = np.hanning(len(x))
    tong = np.sum(x * w * np.exp(-2j * np.pi * tan_so * n / fs))
    return np.abs(tong) / w.sum()


def suy_giam(truoc, sau, tan_so, fs, bo_dau=0):
    """Mức suy giảm (dB, số dương là bị giảm) của thành phần tại tan_so."""
    a_truoc = bien_do_tai(truoc, tan_so, fs, bo_dau)
    a_sau = bien_do_tai(sau, tan_so, fs, bo_dau)
    return float(db(a_truoc / a_sau))


def cong_suat_bang(x, fs, f_duoi, f_tren, nfft=4096):
    """Công suất (dB) nằm trong dải [f_duoi, f_tren], dùng cho tín hiệu có băng thông."""
    f, P = mat_do_pho(x, fs, nfft)
    chon = (f >= f_duoi) & (f <= f_tren)
    return 10 * np.log10(np.sum(10 ** (P[chon] / 10)) * fs / nfft + 1e-30)
