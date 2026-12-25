"""Đọc và ghi tệp mẫu I/Q.

Mọi hàm đọc đều trả về mảng số phức x = I + jQ (complex128) để các bước sau
không cần biết dữ liệu gốc được lưu theo định dạng nào.

Định dạng hỗ trợ:
    cs16  int16 xen kẽ I, Q, I, Q...   (tệp do chương trình của nhóm sinh ra)
    cf32  float32 xen kẽ I, Q          (GNU Radio, PySDR)
    cu8   uint8 xen kẽ I, Q, tâm 127,5 (bộ thu RTL-SDR)
    csv   hai cột I,Q có dòng tiêu đề
"""
from pathlib import Path

import numpy as np

DINH_DANG = {".cs16": "cs16", ".cf32": "cf32", ".iq": "cf32", ".cu8": "cu8", ".csv": "csv"}


def doan_dinh_dang(duong_dan):
    duoi = Path(duong_dan).suffix.lower()
    if duoi not in DINH_DANG:
        raise ValueError(f"Không nhận ra định dạng I/Q từ đuôi tệp '{duoi}'")
    return DINH_DANG[duoi]


def _ghep_iq(day):
    if len(day) == 0:
        raise ValueError("Tệp I/Q rỗng")
    if len(day) % 2:
        raise ValueError("Số giá trị trong tệp là số lẻ, không ghép đủ cặp I/Q")
    return day[0::2] + 1j * day[1::2]


def doc_iq(duong_dan, dinh_dang=None):
    """Đọc tệp I/Q, trả về mảng số phức đã chuẩn hóa về khoảng [-1, 1]."""
    dinh_dang = dinh_dang or doan_dinh_dang(duong_dan)
    if dinh_dang == "cs16":
        return _ghep_iq(np.fromfile(duong_dan, dtype="<i2").astype(float) / 32767.0)
    if dinh_dang == "cf32":
        return _ghep_iq(np.fromfile(duong_dan, dtype="<f4").astype(float))
    if dinh_dang == "cu8":
        return _ghep_iq((np.fromfile(duong_dan, dtype=np.uint8).astype(float) - 127.5) / 127.5)
    if dinh_dang == "csv":
        bang = np.loadtxt(duong_dan, delimiter=",", skiprows=1, ndmin=2)
        if bang.shape[1] != 2:
            raise ValueError("Tệp CSV phải có đúng hai cột I,Q")
        return bang[:, 0] + 1j * bang[:, 1]
    raise ValueError(f"Định dạng '{dinh_dang}' chưa được hỗ trợ")


def ghi_iq(duong_dan, x, dinh_dang=None):
    """Ghi mảng số phức ra tệp I/Q. Báo lỗi nếu biên độ làm tràn số nguyên."""
    dinh_dang = dinh_dang or doan_dinh_dang(duong_dan)
    x = np.asarray(x)
    if dinh_dang == "csv":
        np.savetxt(duong_dan, np.column_stack([x.real, x.imag]), delimiter=",",
                   header="I,Q", comments="", fmt="%.6f")
        return
    day = np.empty(2 * len(x))
    day[0::2], day[1::2] = x.real, x.imag
    if dinh_dang == "cf32":
        day.astype("<f4").tofile(duong_dan)
        return
    if np.max(np.abs(day)) > 1.0:
        raise ValueError("Biên độ vượt 1,0 nên sẽ bị cắt khi đổi sang số nguyên")
    if dinh_dang == "cs16":
        np.round(day * 32767).astype("<i2").tofile(duong_dan)
    elif dinh_dang == "cu8":
        np.round(day * 127.5 + 127.5).astype(np.uint8).tofile(duong_dan)
    else:
        raise ValueError(f"Định dạng '{dinh_dang}' chưa được hỗ trợ")
