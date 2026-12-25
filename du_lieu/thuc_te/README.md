# Dữ liệu sóng thật

Thư mục này trống khi mới tải repo về. Chạy `python tai_du_lieu.py` ở thư mục gốc để tải (khoảng 32 MB).

| Tệp | Nội dung | Nguồn |
| --- | --- | --- |
| `fm_rds_250k_1Msamples.iq` | Sóng đài FM, I/Q float32, 250 kHz, 4 s | [777arc/498x](https://github.com/777arc/498x), dùng trong giáo trình [PySDR](https://pysdr.org/content/rds.html) |
| `acurite606_01..10.cu8`, `tfa_01.cu8` | Cảm biến 433,92 MHz thu bằng RTL-SDR, I/Q uint8, 250 kHz. Tệp `.json` đi kèm là kết quả của phần mềm rtl_433, dùng để đối chiếu | [merbanan/rtl_433_tests](https://github.com/merbanan/rtl_433_tests) |
| `noaa_apt_argentina_11025hz.wav` | Tín hiệu APT của vệ tinh NOAA, 11.025 Hz, 13,7 phút | [martinber/noaa-apt](https://github.com/martinber/noaa-apt) |

Bản quyền các bản ghi thuộc về dự án gốc.
