<p align="center">
  <img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/bia.png" alt="TL06-D: nghe đúng một tín hiệu giữa nhiều tín hiệu" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-2f6db5" alt="Python 3.10 trở lên">
  <img src="https://img.shields.io/badge/suy_gi%E1%BA%A3m-63%2C64_dB-d9734e" alt="Mức suy giảm 63,64 dB">
  <img src="https://img.shields.io/badge/ki%E1%BB%83m_th%E1%BB%AD-12_ca-3a9188" alt="12 ca kiểm thử">
  <img src="https://img.shields.io/badge/s%C3%B3ng_th%E1%BA%ADt-3_ngu%E1%BB%93n-e3b04b" alt="3 nguồn sóng thật">
</p>

<p align="center">
  <a href="#video-giải-thích">Video</a> ·
  <a href="#hiểu-nhanh">Hiểu nhanh</a> ·
  <a href="#kết-quả">Kết quả</a> ·
  <a href="#thử-với-sóng-thật">Sóng thật</a> ·
  <a href="#cách-chạy">Cách chạy</a> ·
  <a href="#bên-trong-có-gì">Bên trong</a>
</p>

Tiểu luận cuối kỳ học phần **Kỹ thuật lập trình trong Điện tử - Viễn thông**, mã đề tài **TL06-D**, thuộc nhóm đề "Xây dựng công cụ đọc và phân tích tệp mẫu I/Q cho SDR (Python)".

> **Đề bài.** Tạo tín hiệu tại +4 và +12 kHz, lấy mẫu 48 kHz. Dịch tín hiệu +4 kHz về 0 Hz, lọc thông thấp và đo mức suy giảm của thành phần còn lại.

## Video giải thích

Cả đề tài trong 1 phút 38 giây, có giọng đọc và phụ đề, không cần biết gì trước.

https://github.com/user-attachments/assets/36574246-428b-4c4e-9e43-91b947cf3163

Không phát được thì tải tệp [`video/tl06d_giai_thich.mp4`](video/tl06d_giai_thich.mp4).

## Hiểu nhanh

Coi các tần số là một dãy ghế. **A** ngồi ghế 4 là tín hiệu cần nghe, **B** ngồi ghế 12 là tín hiệu gây nhiễu. Máy chỉ nghe được ai ngồi gần ghế 0.

<p align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/day_ghe.png" alt="Kéo A về ghế 0, B về ghế 8, rồi chặn B" width="760"></p>

1. **Kéo** (dịch tần): cả dãy sang trái 4 ghế. A về 0, B về 8.
2. **Chặn** (lọc thông thấp): chỉ cho người ngồi gần ghế 0 đi qua.
3. **Đo** (mức suy giảm): B còn lọt qua bao nhiêu.

## Kết quả

| Thành phần | Sau khi dịch | Biên độ trước lọc | Biên độ sau lọc | Suy giảm |
| :-- | :-: | :-: | :-: | :-: |
| A, +4 kHz (giữ lại) | 0 Hz | 0,4000 | 0,4000 | 0,00 dB |
| B, +12 kHz (còn lại) | +8 kHz | 0,4000 | 0,000263 | **63,64 dB** |

B chỉ còn khoảng **1 phần 1.520** so với ban đầu. Số đo trùng với đáp ứng lý thuyết của bộ lọc.

<details>
<summary>Xem phổ trước và sau khi xử lý</summary>
<p align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/ket_qua/co_ban_pho.png" alt="Phổ của tín hiệu đọc từ tệp, sau khi dịch tần và sau khi lọc" width="700"></p>
</details>

## Thử với sóng thật

Cùng một chuỗi kéo rồi chặn, áp dụng cho ba bản thu có thật.

<table>
  <tr>
    <td width="33%" align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/the_1.png" alt="Phổ sóng FM và dòng chữ đọc được"></td>
    <td width="33%" align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/the_2.png" alt="Hai nhiệt kế phát chồng nhau được tách ra"></td>
    <td width="33%" align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/the_3.png" alt="Ảnh vệ tinh vùng Nam Mỹ"></td>
  </tr>
  <tr>
    <td valign="top"><b>Chữ từ đài FM</b><br>Kéo 57 kHz về 0, chặn tín hiệu 67 kHz bên cạnh. Đúng 180/180 khối dữ liệu.</td>
    <td valign="top"><b>Nhiệt kế 433 MHz</b><br>Đúng nhiệt độ cả 10 bản thu. Tách được hai nhiệt kế phát chồng nhau.</td>
    <td valign="top"><b>Ảnh vệ tinh NOAA</b><br>Kéo 2.400 Hz về 0, chặn phần ở −4.800 Hz. Ra ảnh 1.643 dòng × 2.080 điểm.</td>
  </tr>
  <tr>
    <td><a href="thuc_te_1_fm_rds.py"><code>thuc_te_1_fm_rds.py</code></a></td>
    <td><a href="thuc_te_2_cam_bien_433.py"><code>thuc_te_2_cam_bien_433.py</code></a></td>
    <td><a href="thuc_te_3_anh_ve_tinh.py"><code>thuc_te_3_anh_ve_tinh.py</code></a></td>
  </tr>
</table>

Bộ lọc quyết định ảnh vệ tinh rõ hay hỏng:

<p align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/anh_loc.png" alt="Không lọc thì đầy sọc, lọc đúng thì rõ, lọc hẹp quá thì mờ" width="820"></p>

## Cách chạy

**Có cửa sổ, dễ nhất.** Trên Windows, tải mã nguồn về, giải nén rồi bấm đúp vào `run.bat`. Lần đầu nó tự cài thư viện nếu máy chưa có. Hệ điều hành khác thì gõ `python giao_dien.py`.

<p align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/ung_dung.png" alt="Cửa sổ ứng dụng: chỉnh tham số bên trái, phổ sau từng bước và mức suy giảm bên phải" width="860"></p>

Trong ứng dụng có thể mở tệp I/Q khác, kéo thanh để đổi tham số và thấy phổ đổi theo ngay. Ba thẻ còn lại là ba thử nghiệm sóng thật.

**Bằng dòng lệnh.**

```bash
pip install -r requirements.txt
python chay_co_ban.py       # kết quả chính của đề
python tai_du_lieu.py       # tải khoảng 32 MB sóng thật, cần mạng, chỉ một lần
python chay_tat_ca.py       # chạy hết: đề, khảo sát, sóng thật, kiểm thử
```

Đồ thị và bảng số liệu được lưu vào [`ket_qua/`](ket_qua).

**Đổi một tham số để xem ảnh hưởng.** Mức gốc là 63,64 dB.

| Lệnh | Suy giảm | Vì sao |
| :-- | :-: | :-- |
| `python chay_co_ban.py --fc 7000` | 32,73 dB | Mép bộ lọc chạm tới 8 kHz |
| `python chay_co_ban.py --so-he-so 17` | 32,12 dB | Bộ lọc ngắn, mép nghiêng nhiều |
| `python chay_co_ban.py --cua-so chu_nhat` | 39,38 dB | Cắt đột ngột nên còn rò |
| `python chay_co_ban.py --cua-so blackman` | 83,91 dB | Dải chặn sâu hơn |

## Bên trong có gì

<p align="center"><img src="https://cdn.jsdelivr.net/gh/NhatJiroC/tl06d-sdr-iq@main/hinh/so_do.png" alt="Tệp I/Q đi qua bốn bước đọc, kéo, chặn, đo; phần đã chặn được dùng cho đài FM, nhiệt kế và vệ tinh" width="760"></p>

| Đường dẫn | Nội dung |
| :-- | :-- |
| [`sdriq/`](sdriq) | Lõi dùng chung: đọc ghi tệp (cs16, cf32, cu8, csv), dịch tần, lọc FIR, đo lường |
| [`giao_dien.py`](giao_dien.py) | Ứng dụng có cửa sổ, mở bằng [`run.bat`](run.bat) trên Windows |
| [`chay_co_ban.py`](chay_co_ban.py) | Phần chính của đề TL06-D |
| [`khao_sat.py`](khao_sat.py) | Khảo sát độ dịch, tần số cắt, số hệ số, cửa sổ, giảm mẫu và nhiễu |
| [`kiem_thu/`](kiem_thu) | 12 ca kiểm thử: `python -m unittest discover -s kiem_thu -v` |
| [`du_lieu/mau/`](du_lieu/mau) | Tệp I/Q mẫu của đề |
| [`ket_qua/`](ket_qua) | Đồ thị và bảng số liệu đã chạy |

## Nguồn dữ liệu

| Bản thu | Nguồn |
| :-- | :-- |
| Đài FM | [777arc/498x](https://github.com/777arc/498x), dùng trong giáo trình [PySDR](https://pysdr.org/content/rds.html) |
| Cảm biến 433 MHz | [merbanan/rtl_433_tests](https://github.com/merbanan/rtl_433_tests), định dạng gói tin theo [rtl_433](https://github.com/merbanan/rtl_433) |
| Vệ tinh NOAA | [martinber/noaa-apt](https://github.com/martinber/noaa-apt) |

Các bản thu thuộc về dự án gốc nên không lưu lại ở đây; `tai_du_lieu.py` tải về và kiểm tra mã SHA-256. Trường hợp hai nhiệt kế phát chồng nhau được tạo bằng cách cộng hai bản thu thật.

Giọng đọc trong video là giọng máy, tạo bằng [Piper](https://github.com/OHF-Voice/piper1-gpl) với giọng [VAIS1000](https://ieee-dataport.org/documents/vais-1000-vietnamese-speech-synthesis-corpus) (CC BY 4.0).
