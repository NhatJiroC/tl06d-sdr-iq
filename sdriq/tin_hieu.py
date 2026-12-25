"""Sinh tín hiệu I/Q và dịch tần."""
import numpy as np


def tao_don_tan(tan_so, fs, so_mau, bien_do=1.0, pha=0.0):
    """Tín hiệu đơn tần phức A·exp(j(2πft + φ)). Tần số được phép âm."""
    n = np.arange(so_mau)
    return bien_do * np.exp(1j * (2 * np.pi * tan_so * n / fs + pha))


def them_nhieu(x, snr_db, cong_suat_chuan, seed=0):
    """Cộng nhiễu Gauss phức. SNR tính trên toàn băng fs so với cong_suat_chuan."""
    rng = np.random.default_rng(seed)
    sigma = np.sqrt(cong_suat_chuan / 10 ** (snr_db / 10) / 2)
    return x + sigma * (rng.standard_normal(len(x)) + 1j * rng.standard_normal(len(x)))


def tao_tin_hieu_tl06d(fs=48000, so_mau=48000, f1=4000, f2=12000, a1=0.4, a2=0.4,
                       snr_db=40, seed=2026):
    """Tín hiệu của đề TL06-D: hai đơn tần tại f1, f2 cộng nhiễu nền nhỏ."""
    x = tao_don_tan(f1, fs, so_mau, a1, 0.3) + tao_don_tan(f2, fs, so_mau, a2, 1.1)
    return them_nhieu(x, snr_db, a1 ** 2, seed)


def dich_tan(x, do_dich, fs):
    """Dịch toàn bộ phổ đi do_dich (Hz). do_dich âm là dịch xuống.

    Nhân với exp(j·2π·do_dich·n/fs): thành phần ở f chuyển thành f + do_dich.
    """
    n = np.arange(len(x))
    return x * np.exp(2j * np.pi * do_dich * n / fs)
