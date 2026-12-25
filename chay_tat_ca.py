"""Chạy lần lượt toàn bộ đề tài: phần chính, khảo sát, ba thử nghiệm thực tế, kiểm thử."""
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).parent
CAC_BUOC = [["chay_co_ban.py"], ["khao_sat.py"], ["tai_du_lieu.py"], ["thuc_te_1_fm_rds.py"],
            ["thuc_te_2_cam_bien_433.py"], ["thuc_te_3_anh_ve_tinh.py"],
            ["-m", "unittest", "discover", "-s", "kiem_thu"]]

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    loi = []
    for buoc in CAC_BUOC:
        print(f"\n===== python {' '.join(buoc)} =====", flush=True)
        if subprocess.run([sys.executable, *buoc], cwd=GOC).returncode:
            loi.append(" ".join(buoc))
    print("\nHoàn tất." if not loi else f"\nCác bước bị lỗi: {loi}")
    sys.exit(bool(loi))
