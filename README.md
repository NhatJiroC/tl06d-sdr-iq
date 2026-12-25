# TL06-D: đọc tệp I/Q, dịch tần, lọc thông thấp và đo mức suy giảm

Tiểu luận cuối kỳ học phần Kỹ thuật lập trình trong Điện tử - Viễn thông, đề tài TL06
"Xây dựng công cụ đọc và phân tích tệp mẫu I/Q cho SDR (Python)", mã TL06-D.

**Yêu cầu của đề:** tạo tín hiệu tại +4 và +12 kHz, lấy mẫu 48 kHz. Dịch tín hiệu +4 kHz về 0 Hz,
lọc thông thấp và đo mức suy giảm của thành phần còn lại.

**Kết quả:** với bộ lọc FIR 65 hệ số, cửa sổ Hamming, tần số cắt 4 kHz, thành phần còn lại
(nằm ở +8 kHz sau khi dịch) giảm **63,64 dB**, tín hiệu giữ lại không đổi.

![Phổ trước và sau khi xử lý](ket_qua/co_ban_pho.png)

## Cách chạy

Cần Python 3.10 trở lên.

```
pip install -r requirements.txt
python chay_co_ban.py        # phần chính của đề
python khao_sat.py           # khảo sát tham số (thêm dich, loc hoặc giam để chạy từng phần)
python tai_du_lieu.py        # tải khoảng 32 MB sóng thật, cần mạng, chỉ chạy một lần
python thuc_te_1_fm_rds.py
python thuc_te_2_cam_bien_433.py
python thuc_te_3_anh_ve_tinh.py
python -m unittest discover -s kiem_thu -v
```

Hoặc chạy tất cả bằng một lệnh: `python chay_tat_ca.py`. Đồ thị và bảng số liệu nằm trong `ket_qua/`.

Đổi một tham số để xem ảnh hưởng:

```
python chay_co_ban.py --fc 7000          # tần số cắt sát 8 kHz, suy giảm chỉ còn khoảng 33 dB
python chay_co_ban.py --so-he-so 17      # bộ lọc ngắn, suy giảm khoảng 32 dB
python chay_co_ban.py --cua-so blackman  # suy giảm khoảng 84 dB
```

## Ba thử nghiệm với sóng thật

| | Tín hiệu giữ lại | Thành phần phải loại | Kết quả |
| --- | --- | --- | --- |
| 1. Đài FM | RDS 57 kHz về 0 Hz | dữ liệu 67 kHz, nằm ở +10 kHz | 180/180 khối đúng, đọc được "WayFM Uplifting. Upbeat. Real." |
| 2. Cảm biến 433 MHz | cảm biến Acurite về 0 Hz | cảm biến TFA cách 25 kHz | đúng nhiệt độ cả 10 bản thu, tách được hai cảm biến phát chồng nhau |
| 3. Vệ tinh NOAA | sóng mang phụ 2400 Hz về 0 Hz | thành phần −2400 Hz, nằm ở −4800 Hz | dựng được ảnh 1643 dòng × 2080 điểm |

![Ảnh vệ tinh khi không lọc, lọc đúng và lọc quá hẹp](ket_qua/tt3_so_sanh.png)

## Cấu trúc

```
sdriq/doc_ghi.py      đọc, ghi tệp I/Q (cs16, cf32, cu8, csv)
sdriq/tin_hieu.py     sinh tín hiệu, cộng nhiễu, dịch tần
sdriq/loc.py          thiết kế FIR, lọc, giảm mẫu
sdriq/do_luong.py     phổ, đo biên độ, đo suy giảm
sdriq/ve.py           kiểu đồ thị chung
chay_co_ban.py        phần chính của đề TL06-D
khao_sat.py           khảo sát tham số
thuc_te_*.py          ba thử nghiệm với sóng thật
tai_du_lieu.py        tải bản ghi sóng thật, kiểm tra SHA-256
kiem_thu/             12 ca kiểm thử
du_lieu/mau/          tệp I/Q mẫu của đề
ket_qua/              đồ thị và bảng số liệu
```

Nguồn dữ liệu thật: xem [du_lieu/thuc_te/README.md](du_lieu/thuc_te/README.md).
Định dạng gói tin của hai cảm biến tham khảo từ mã nguồn dự án [rtl_433](https://github.com/merbanan/rtl_433).
