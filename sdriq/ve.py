"""Kiểu đồ thị dùng chung cho cả nhóm."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

XANH, CAM, NGOC = "#257de0", "#f47230", "#00b894"
CHU, CHU_PHU, LUOI = "#191919", "#666666", "#e4e4e4"

_co_san = {f.name for f in font_manager.fontManager.ttflist}
_phong_chu = [f for f in ("Arial", "Liberation Sans", "DejaVu Sans") if f in _co_san]

plt.rcParams.update({
    "font.family": _phong_chu, "font.size": 10,
    "axes.edgecolor": "#b0b0b0", "axes.labelcolor": CHU, "text.color": CHU,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": LUOI, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "xtick.color": CHU_PHU, "ytick.color": CHU_PHU, "lines.linewidth": 1.6,
    "legend.frameon": False, "axes.titlesize": 10.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "figure.dpi": 100, "savefig.dpi": 200,
    "savefig.bbox": "tight", "axes.unicode_minus": True,
})


def luu(hinh, duong_dan):
    hinh.savefig(duong_dan, facecolor="white")
    plt.close(hinh)
    print("  đã lưu", duong_dan)
