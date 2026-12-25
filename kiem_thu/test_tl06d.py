"""Kiểm thử TL06-D. Chạy: python -m unittest discover -s kiem_thu -v

CT1–CT3: đọc ghi tệp và dịch tần; CT4–CT6: bộ lọc; CT7–CT9: đo lường và giảm mẫu.
CT10–CT12: ba thử nghiệm với sóng thật (tự bỏ qua nếu chưa tải dữ liệu).
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))
from chay_co_ban import xu_ly                                   # noqa: E402
from sdriq import do_luong, doc_ghi, loc, tin_hieu               # noqa: E402

FS = 48000


class Phan1DocGhiDichTan(unittest.TestCase):
    def test_ct1_ghi_roi_doc_lai(self):
        """Ghi rồi đọc lại bốn định dạng, sai số không quá một bước lượng tử."""
        x = tin_hieu.tao_tin_hieu_tl06d(so_mau=4800)
        with tempfile.TemporaryDirectory() as d:
            for duoi, sai_so in ((".cs16", 1 / 32767), (".cf32", 1e-6), (".cu8", 1 / 127.5), (".csv", 1e-6)):
                tep = Path(d) / ("thu" + duoi)
                doc_ghi.ghi_iq(tep, x)
                y = doc_ghi.doc_iq(tep)
                self.assertEqual(len(y), len(x))
                self.assertLessEqual(np.max(np.abs((y - x).real)), sai_so)
                self.assertLessEqual(np.max(np.abs((y - x).imag)), sai_so)

    def test_ct2_dich_dung_tan_so(self):
        """+4 kHz về đúng 0 Hz và +12 kHz về đúng +8 kHz, biên độ giữ nguyên."""
        y = tin_hieu.dich_tan(tin_hieu.tao_tin_hieu_tl06d(), -4000, FS)
        f, P = do_luong.pho(y, FS)
        hai_dinh = sorted(f[np.argsort(P)[-6:]].round(-2))
        self.assertEqual({abs(v) for v in hai_dinh}, {0.0, 8000.0})
        self.assertAlmostEqual(do_luong.bien_do_tai(y, 0, FS), 0.4, places=3)
        self.assertAlmostEqual(do_luong.bien_do_tai(y, 8000, FS), 0.4, places=3)

    def test_ct3_tep_loi(self):
        """Tệp rỗng, thiếu một giá trị Q hoặc biên độ quá lớn phải bị báo lỗi."""
        with tempfile.TemporaryDirectory() as d:
            rong, le = Path(d) / "rong.cs16", Path(d) / "le.cs16"
            rong.write_bytes(b"")
            np.array([1, 2, 3], "<i2").tofile(le)
            for tep in (rong, le):
                with self.assertRaises(ValueError):
                    doc_ghi.doc_iq(tep)
            with self.assertRaises(ValueError):
                doc_ghi.ghi_iq(Path(d) / "tran.cs16", np.array([1.5 + 0j]))


class Phan2BoLoc(unittest.TestCase):
    def test_ct4_khop_scipy(self):
        """Hệ số tự thiết kế trùng với scipy.signal.firwin."""
        from scipy.signal import firwin
        for M in (33, 65, 129):
            for w, ten in (("hamming", "hamming"), ("hann", "hann"), ("blackman", "blackman"), ("chu_nhat", "boxcar")):
                # firwin dùng cửa sổ đối xứng giống công thức của nhóm
                np.testing.assert_allclose(loc.thiet_ke_thong_thap(4000, FS, M, w),
                                           firwin(M, 4000, fs=FS, window=ten), atol=1e-12)

    def test_ct5_tinh_chat_bo_loc(self):
        """Độ lợi 1 tại 0 Hz, hệ số đối xứng, mức −6 dB tại tần số cắt."""
        h = loc.thiet_ke_thong_thap(4000, FS, 65)
        self.assertAlmostEqual(h.sum(), 1, places=12)
        np.testing.assert_allclose(h, h[::-1], atol=1e-15)
        self.assertAlmostEqual(do_luong.db(loc.dap_ung(h, 4000, FS))[0], -6.02, delta=0.1)

    def test_ct6_dieu_kien_de_tl06d(self):
        """Ca chính của đề: giữ +4 kHz, đo suy giảm của +12 kHz, đối chiếu lý thuyết."""
        kq = xu_ly(tin_hieu.tao_tin_hieu_tl06d(), FS, 4000, 12000, 4000, 65, "hamming")[3]
        self.assertLess(abs(kq["suy_giam_chon_db"]), 0.01)
        self.assertGreater(kq["suy_giam_con_lai_db"], 60)
        self.assertAlmostEqual(kq["suy_giam_con_lai_db"], kq["suy_giam_ly_thuyet_db"], delta=0.05)


class Phan3DoLuong(unittest.TestCase):
    def test_ct7_do_bien_do(self):
        """Đo đúng biên độ khi có thành phần mạnh hơn 1000 lần ở gần đó."""
        x = tin_hieu.tao_don_tan(0, FS, FS, 1.0) + tin_hieu.tao_don_tan(8000, FS, FS, 0.001)
        self.assertAlmostEqual(do_luong.bien_do_tai(x, 8000, FS), 0.001, delta=1e-6)

    def test_ct8_gap_pho(self):
        """Giảm mẫu 6 lần: không lọc thì 8 kHz gập trùng 0 Hz, có lọc thì sai số dưới 0,1%."""
        y = tin_hieu.dich_tan(tin_hieu.tao_tin_hieu_tl06d(snr_db=80), -4000, FS)
        z = loc.loc(y, loc.thiet_ke_thong_thap(4000, FS, 65))
        khong, co = (do_luong.bien_do_tai(loc.giam_mau(s[65:-65], 6), 0, 8000) for s in (y, z))
        self.assertGreater(abs(khong - 0.4) / 0.4, 0.5)
        self.assertLess(abs(co - 0.4) / 0.4, 0.001)

    def test_ct9_giam_nhieu(self):
        """SNR cải thiện đúng bằng 1/Σh² trong sai số 0,3 dB."""
        s = tin_hieu.tao_don_tan(0, FS, FS, 0.4)
        r = tin_hieu.them_nhieu(s, 10, 0.16, seed=3)
        h = loc.thiet_ke_thong_thap(4000, FS, 65)
        n = (loc.loc(r, h) - loc.loc(s, h))[65:-65]
        cai_thien = 10 * np.log10(0.16 / np.mean(np.abs(n) ** 2)) - 10
        self.assertAlmostEqual(cai_thien, -10 * np.log10(np.sum(h ** 2)), delta=0.3)


class SongThat(unittest.TestCase):
    def can(self, ten):
        tep = GOC / "du_lieu/thuc_te" / ten
        if not tep.exists():
            self.skipTest("chưa tải dữ liệu thật, chạy python tai_du_lieu.py")
        return tep

    def test_ct10_fm_rds(self):
        """Đọc được dòng chữ của đài FM, mọi khối đúng mã kiểm tra."""
        self.can("fm_rds_250k_1Msamples.iq")
        import thuc_te_1_fm_rds as t
        x = doc_ghi.doc_iq(t.TEP)
        x = tin_hieu.dich_tan(x, -np.mean(t.giai_dieu_che_fm(x, t.FS)), t.FS)
        mpx = t.giai_dieu_che_fm(x, t.FS)
        rds = loc.loc(tin_hieu.dich_tan(mpx, -57000, t.FS), loc.thiet_ke_thong_thap(4000, t.FS, 301))
        pilot = loc.loc(tin_hieu.dich_tan(mpx, -19000, t.FS), loc.thiet_ke_thong_thap(500, t.FS, 1001))
        nhom, dung, tong = t.tach_nhom(t.lay_bit_rds(rds, pilot)[0])
        self.assertEqual(dung, tong)
        self.assertIn("WayFM", t.doc_nhom(nhom)[2])

    def test_ct11_cam_bien(self):
        """Nhiệt độ của 10 bản thu trùng với kết quả của rtl_433."""
        self.can("acurite606_01.cu8")
        import thuc_te_2_cam_bien_433 as t
        for tep in sorted(t.TM.glob("acurite606_*.cu8")):
            x = doc_ghi.doc_iq(tep)
            kq, _ = t.doc_cam_bien(x, t.do_lech_tan(x, t.FS), 5000, 32, t.giai_ma_acurite)
            chuan = json.loads(tep.with_suffix(".json").read_text().splitlines()[0])
            self.assertEqual((kq["id"], kq["nhiet_do"]), (chuan["id"], chuan["temperature_C"]))

    def test_ct12_anh_ve_tinh(self):
        """Mỗi dòng ảnh dài đúng 2080 điểm (0,5 s), sai lệch đồng hồ dưới 200 ppm."""
        self.can("noaa_apt_argentina_11025hz.wav")
        import thuc_te_3_anh_ve_tinh as t
        x, fs = t.doc_wav(t.TEP)
        x = x[len(x) // 2:len(x) // 2 + 60 * fs]
        anh, dau = t.dung_anh(t.do_sang(x, fs, 2080), fs)
        self.assertGreater(len(anh), 110)
        self.assertLess(abs(np.mean(np.diff(dau)) / 2080 - 1), 200e-6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
