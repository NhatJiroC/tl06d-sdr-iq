"""Thiết kế và áp dụng bộ lọc FIR thông thấp theo phương pháp cửa sổ."""
import numpy as np

CUA_SO = {
    "chu_nhat": lambda n, M: np.ones(M),
    "hann": lambda n, M: 0.5 - 0.5 * np.cos(2 * np.pi * n / (M - 1)),
    "hamming": lambda n, M: 0.54 - 0.46 * np.cos(2 * np.pi * n / (M - 1)),
    "blackman": lambda n, M: (0.42 - 0.5 * np.cos(2 * np.pi * n / (M - 1))
                              + 0.08 * np.cos(4 * np.pi * n / (M - 1))),
}


def thiet_ke_thong_thap(fc, fs, so_he_so=65, cua_so="hamming"):
    """Trả về hệ số h[n] của bộ lọc thông thấp có tần số cắt fc (Hz, mức -6 dB)."""
    if not 0 < fc < fs / 2:
        raise ValueError("Tần số cắt phải nằm giữa 0 và fs/2")
    if so_he_so < 3 or so_he_so % 2 == 0:
        raise ValueError("Số hệ số phải lẻ và không nhỏ hơn 3 để trễ là số nguyên mẫu")
    if cua_so not in CUA_SO:
        raise ValueError(f"Cửa sổ '{cua_so}' không có trong {list(CUA_SO)}")
    n = np.arange(so_he_so)
    m = n - (so_he_so - 1) / 2
    h = 2 * fc / fs * np.sinc(2 * fc / fs * m)      # đáp ứng xung lý tưởng bị cắt ngắn
    h = h * CUA_SO[cua_so](n, so_he_so)             # nhân cửa sổ để giảm búp phụ
    return h / h.sum()                              # độ lợi tại 0 Hz bằng đúng 1


def loc(x, h):
    """Lọc FIR và bù trễ (M-1)/2 mẫu, đầu ra dài bằng đầu vào."""
    if len(x) < len(h):
        raise ValueError("Tín hiệu ngắn hơn bộ lọc")
    return np.convolve(x, h, mode="same")


def dap_ung(h, tan_so, fs):
    """Đáp ứng tần số H(f) tính trực tiếp từ định nghĩa, trả về số phức."""
    n = np.arange(len(h)) - (len(h) - 1) / 2
    f = np.atleast_1d(np.asarray(tan_so, float))
    return np.exp(-2j * np.pi * np.outer(f, n) / fs) @ h


def giam_mau(x, he_so):
    """Giữ lại 1 mẫu trong mỗi he_so mẫu. Phải lọc trước khi gọi hàm này."""
    if he_so < 1:
        raise ValueError("Hệ số giảm mẫu phải từ 1 trở lên")
    return x[::he_so]
