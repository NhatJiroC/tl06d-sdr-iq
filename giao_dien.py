"""Ứng dụng có cửa sổ cho đề TL06-D: đọc tệp I/Q, dịch tần, lọc, đo suy giảm.

    python giao_dien.py        (trên Windows có thể bấm đúp vào run.bat)

Mọi phép tính đều gọi lại các mô-đun trong sdriq và ba chương trình thuc_te_*.py,
nên số hiện trên cửa sổ luôn trùng với số khi chạy bằng dòng lệnh.
"""
import csv
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

import numpy as np

import tai_du_lieu
import thuc_te_1_fm_rds as fm
import thuc_te_2_cam_bien_433 as cb
import thuc_te_3_anh_ve_tinh as vt
from chay_co_ban import xu_ly
from sdriq import do_luong, doc_ghi, loc, tin_hieu
from sdriq.ve import CAM, NGOC, XANH                             # nạp luôn kiểu đồ thị chung
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

GOC = Path(__file__).parent
NEN, GIAY, MUC, MO, VIEN, DAM = "#eef2ef", "#ffffff", "#23323a", "#5c6b6e", "#cfd9d4", "#4f7a71"
VANG = "#e6b450"
CUA_SO = {"Hamming": "hamming", "Hann": "hann", "Blackman": "blackman", "Chữ nhật": "chu_nhat"}
LOAI_TEP = [("Tệp I/Q", "*.cs16 *.cf32 *.iq *.cu8 *.csv"), ("Mọi tệp", "*.*")]


def so(v, le=2):
    """Viết số theo kiểu Việt Nam: 1.520,64 và dấu trừ dài."""
    if abs(v) < 0.5 * 10 ** -le:
        v = 0
    return f"{v:,.{le}f}".replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def rut_gon(f, P, n=1600):
    """Gộp phổ dài thành n đoạn, giữ giá trị nhỏ nhất và lớn nhất nên không mất đỉnh."""
    k = len(f) // n
    if k < 2:
        return f, P
    P = P[:n * k].reshape(n, k)
    f = f[:n * k].reshape(n, k)
    return np.repeat(f[:, k // 2], 2), np.column_stack([P.min(axis=1), P.max(axis=1)]).ravel()


# ---------------------------------------------------------------- thành phần dùng chung
class ViecNen:
    """Chạy phép tính nặng ở luồng phụ để cửa sổ không bị đơ.

    Khi người dùng kéo thanh liên tục, chỉ lần gọi mới nhất được tính tiếp.
    """

    def __init__(self, cua_so):
        self.cua_so, self.hang, self.ban, self.cho = cua_so, queue.Queue(), False, None
        self._nghe()

    def chay(self, ham, xong, bao_loi):
        if self.ban:
            self.cho = (ham, xong, bao_loi)
            return
        self.ban = True

        def lam():
            try:
                self.hang.put((xong, ham()))
            except Exception as e:                               # đưa lỗi về luồng chính để báo
                self.hang.put((bao_loi, e))
        threading.Thread(target=lam, daemon=True).start()

    def _nghe(self):
        while not self.hang.empty():
            ham, gia_tri = self.hang.get()
            self.ban = False
            ham(gia_tri)
            if self.cho:
                viec, self.cho = self.cho, None
                self.chay(*viec)
        self.cua_so.after(40, self._nghe)


class Truot(ttk.Frame):
    """Thanh kéo kèm ô gõ số. Gọi ham() mỗi khi giá trị đổi."""

    def __init__(self, cha, ten, tu, den, buoc, gia_tri, don_vi, ham, le=False):
        super().__init__(cha, style="Giay.TFrame")
        self.tu, self.den, self.buoc, self.le, self.ham = tu, den, buoc, le, ham
        self.gia_tri = gia_tri
        self.columnconfigure(0, weight=1)
        ttk.Label(self, text=ten, style="Giay.TLabel").grid(row=0, column=0, sticky="w")
        self.o = ttk.Entry(self, width=8, justify="right")
        self.o.grid(row=0, column=1)
        ttk.Label(self, text=don_vi, style="Mo.TLabel", width=6).grid(row=0, column=2, padx=(4, 0))
        self.thanh = ttk.Scale(self, from_=tu, to=den, command=self._keo)
        self.thanh.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(2, 0))
        for phim in ("<Return>", "<FocusOut>", "<KP_Enter>"):
            self.o.bind(phim, self._go)
        self.dat(gia_tri, goi=False)

    def _tron(self, v):
        v = self.tu + round((v - self.tu) / self.buoc) * self.buoc
        return min(max(v, self.tu), self.den)

    def _hien(self):
        self.o.delete(0, "end")
        v = self.gia_tri
        self.o.insert(0, str(int(v)) if float(v).is_integer() else f"{v:g}".replace(".", ","))

    def _keo(self, v):
        v = self._tron(float(v))
        if v != self.gia_tri:
            self.gia_tri = v
            self._hien()
            self.ham()

    def _go(self, _=None):
        try:
            v = float(self.o.get().replace(",", "."))
        except ValueError:
            self._hien()                                         # gõ sai thì trả lại số cũ
            return
        if self.le:                                              # số hệ số phải lẻ
            v = 2 * round((v - 1) / 2) + 1
        v = min(max(v, self.tu), self.den)
        if v != self.gia_tri:
            self.dat(v)
        else:
            self._hien()

    def dat(self, v, goi=True):
        self.gia_tri = v
        self.thanh.configure(command="")
        self.thanh.set(v)
        self.thanh.configure(command=self._keo)
        self._hien()
        if goi:
            self.ham()


class CotCuon(ttk.Frame):
    """Cột điều khiển, tự hiện thanh cuộn khi màn hình thấp hơn nội dung."""

    def __init__(self, cha, rong):
        super().__init__(cha, style="Giay.TFrame")
        self.rowconfigure(0, weight=1)
        self.nen = tk.Canvas(self, bg=GIAY, highlightthickness=0, width=rong)
        self.nen.grid(row=0, column=0, sticky="ns")
        self.cuon = ttk.Scrollbar(self, command=self.nen.yview)
        self.nen.configure(yscrollcommand=self.cuon.set)
        self.trong = ttk.Frame(self.nen, style="Giay.TFrame", padding=(14, 4, 14, 10))
        self.trong.columnconfigure(0, weight=1)
        self.nen.create_window(0, 0, window=self.trong, anchor="nw", width=rong)
        for w in (self.trong, self.nen):
            w.bind("<Configure>", self._can)
        self.nen.bind("<Enter>", lambda _: self.nen.bind_all("<MouseWheel>", self._lan))
        self.nen.bind("<Leave>", lambda _: self.nen.unbind_all("<MouseWheel>"))

    def _tran(self):
        return self.trong.winfo_reqheight() > self.nen.winfo_height() + 2

    def _can(self, _=None):
        self.nen.configure(scrollregion=(0, 0, 0, self.trong.winfo_reqheight()))
        if self._tran():
            self.cuon.grid(row=0, column=1, sticky="ns")
        else:
            self.cuon.grid_remove()
            self.nen.yview_moveto(0)

    def _lan(self, e):
        if self._tran():
            self.nen.yview_scroll(-1 if e.delta > 0 else 1, "units")


class The(ttk.Frame):
    """Khung chung của một thẻ: cột điều khiển bên trái, kết quả và đồ thị bên phải."""

    def __init__(self, cha, app, ty_le):
        super().__init__(cha, style="Nen.TFrame", padding=12)
        self.app, self.hen = app, None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        cot = CotCuon(self, app.px(330))
        cot.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 12))
        self.trai = cot.trong
        hang = ttk.Frame(self, style="Nen.TFrame")
        hang.grid(row=0, column=1, sticky="ew", pady=(0, 10))
        self.o_so = []
        for i, rong in enumerate(ty_le):                         # ty_le: độ rộng tương đối của từng ô số
            hang.columnconfigure(i, weight=rong, uniform="o")
            k = ttk.Frame(hang, style="Giay.TFrame", padding=(14, 8))
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            ten = ttk.Label(k, style="Mo.TLabel")
            ten.pack(anchor="w")
            gia_tri = ttk.Label(k, style="Lon.TLabel" if i == 0 else "Vua.TLabel")
            gia_tri.pack(anchor="w")
            self.o_so.append((ten, gia_tri))
        khung = ttk.Frame(self, style="Giay.TFrame", padding=6)
        khung.grid(row=1, column=1, sticky="nsew")
        self.hinh = Figure(figsize=(8, 5.6), layout="constrained", facecolor=GIAY)
        self.ve = FigureCanvasTkAgg(self.hinh, khung)
        self.ve.get_tk_widget().pack(fill="both", expand=True)
        self.ve.mpl_connect("motion_notify_event", self._con_tro)

    def dien(self, *cac_o):
        for (ten, gia_tri), (a, b) in zip(self.o_so, cac_o):
            ten.configure(text=a)
            gia_tri.configure(text=b)

    def tieu_de(self, chu):
        ttk.Label(self.trai, text=chu, style="Dau.TLabel").grid(sticky="w", pady=(12, 4))

    def them(self, w, pady=(0, 8)):
        w.grid(sticky="ew", pady=pady)
        return w

    def nut(self, *cac_nut):
        """Một hàng nút, mỗi nút là cặp (chữ, hàm)."""
        o = self.them(ttk.Frame(self.trai, style="Giay.TFrame"), (0, 6))
        for i, (chu, ham) in enumerate(cac_nut):
            o.columnconfigure(i, weight=1, uniform="n")
            n = ttk.Button(o, text=chu, command=ham)
            n.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
        return n

    def ghi_chu(self, chu):
        return self.them(ttk.Label(self.trai, text=chu, style="Mo.TLabel", wraplength=self.app.px(300), justify="left"))

    def doi(self, *_, tre=80):
        """Có tham số đổi: chờ một chút rồi mới tính, để kéo thanh được mượt."""
        if self.hen:
            self.after_cancel(self.hen)
        self.hen = self.after(tre, self.tinh)

    def _con_tro(self, e):
        if e.inaxes and e.inaxes.get_xlabel().endswith("(kHz)"):
            self.app.bao(f"Con trỏ: {so(e.xdata, 2)} kHz, {so(e.ydata, 1)} dB")

    def loi(self, e):
        self.app.bao(f"Lỗi: {e}", loi=True)

    def luu_hinh(self):
        tep = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("Hình PNG", "*.png")],
                                           initialdir=GOC / "ket_qua", initialfile="hinh.png")
        if tep:
            self.hinh.savefig(tep, dpi=200, facecolor="white")
            self.app.bao(f"Đã lưu hình: {tep}")


# ---------------------------------------------------------------- thẻ 1: đề TL06-D
class TheDe(The):
    def __init__(self, cha, app):
        super().__init__(cha, app, (4, 3, 4, 4))
        self.kq, self.doi_tep = None, True
        self.tieu_de("1. Đọc tín hiệu I/Q")
        self.nut(("Tín hiệu của đề", self.dung_de), ("Mở tệp I/Q…", self.mo_tep))
        self.ten_tep = self.ghi_chu("")
        o = self.them(ttk.Frame(self.trai, style="Giay.TFrame"))
        o.columnconfigure(0, weight=1)
        ttk.Label(o, text="Tần số lấy mẫu", style="Giay.TLabel").grid(row=0, column=0, sticky="w")
        self.o_fs = ttk.Entry(o, width=10, justify="right")
        self.o_fs.grid(row=0, column=1)
        ttk.Label(o, text="Hz", style="Mo.TLabel", width=6).grid(row=0, column=2, padx=(4, 0))
        for phim in ("<Return>", "<KP_Enter>", "<FocusOut>"):
            self.o_fs.bind(phim, self.doi_fs)
        self.tieu_de("2. Kéo (dịch tần)")
        self.f_giu = self.them(Truot(self.trai, "Tần số cần giữ", -24000, 24000, 100, 4000, "Hz", self.doi))
        self.f_loai = self.them(Truot(self.trai, "Thành phần còn lại", -24000, 24000, 100, 12000, "Hz", self.doi))
        self.tieu_de("3. Chặn (lọc FIR thông thấp)")
        self.fc = self.them(Truot(self.trai, "Tần số cắt fc", 500, 12000, 100, 4000, "Hz", self.doi))
        self.M = self.them(Truot(self.trai, "Số hệ số", 5, 201, 2, 65, "", self.doi, le=True))
        self.cua = tk.StringVar(value="Hamming")
        o = self.them(ttk.Frame(self.trai, style="Giay.TFrame"))
        o.columnconfigure(0, weight=1)
        ttk.Label(o, text="Kiểu cửa sổ", style="Giay.TLabel").grid(row=0, column=0, sticky="w")
        c = ttk.Combobox(o, textvariable=self.cua, values=list(CUA_SO), state="readonly", width=12)
        c.grid(row=0, column=1)
        c.bind("<<ComboboxSelected>>", self.doi)
        self.tieu_de("4. Đo và lưu")
        self.nut(("Về tham số của đề", self.ve_goc))
        self.nut(("Lưu hình…", self.luu_hinh), ("Lưu số liệu…", self.luu_so))
        self._lap_do_thi()
        self.dung_de()

    def _lap_do_thi(self):
        self.truc = self.hinh.subplots(3, 1, sharex=True)
        self.duong = [t.plot([], [], color=XANH, lw=0.9)[0] for t in self.truc]
        self.duong_loc = self.truc[1].plot([], [], color=CAM, lw=1.5, label="Đáp ứng bộ lọc")[0]
        self.truc[1].legend(loc="upper left", fontsize=9)
        self.nhan = []
        for t in self.truc:
            t.set(ylabel="Biên độ (dB)", ylim=(-130, 14))
        self.truc[2].set_xlabel("Tần số (kHz)")

    # ----- nguồn tín hiệu
    def nap(self, x, fs, ten):
        self.x, self.fs, self.doi_tep = x, fs, True
        self.o_fs.delete(0, "end")
        self.o_fs.insert(0, f"{fs:g}")
        nua = fs / 2
        for t in (self.f_giu, self.f_loai):
            t.tu, t.den = -nua, nua
            t.thanh.configure(from_=-nua, to=nua)
        self.fc.den = nua / 2
        self.fc.thanh.configure(to=nua / 2)
        for t in (self.f_giu, self.f_loai, self.fc):
            t.dat(min(max(t.gia_tri, t.tu), t.den), goi=False)
        self.ten_tep.configure(text=f"{ten}: {so(len(x), 0)} mẫu, dài {so(len(x) / fs, 2)} giây")
        self.doi()

    def dung_de(self):
        """Sinh tín hiệu +4 và +12 kHz, ghi ra tệp I/Q rồi đọc lại đúng như đề yêu cầu."""
        tep = GOC / "du_lieu/mau/tl06d_4k_12k.cs16"
        x = tin_hieu.tao_tin_hieu_tl06d()
        try:
            doc_ghi.ghi_iq(tep, x)
            x = doc_ghi.doc_iq(tep)
        except OSError:                                          # thư mục chỉ cho đọc: dùng thẳng tín hiệu vừa sinh
            pass
        self.nap(x, 48000, tep.name)
        self.ve_goc()

    def mo_tep(self):
        tep = filedialog.askopenfilename(filetypes=LOAI_TEP, initialdir=GOC / "du_lieu")
        if tep:
            self.mo(tep)

    def mo(self, tep):
        try:
            x = doc_ghi.doc_iq(tep)
            if len(x) < 1000:
                raise ValueError("Tệp quá ngắn, cần ít nhất 1.000 mẫu")
        except (ValueError, OSError) as e:
            self.app.bao(f"Không đọc được {Path(tep).name}: {e}", loi=True)
            return
        fs = 250000 if Path(tep).suffix.lower() in (".cu8", ".iq") else self.fs
        self.nap(x, fs, Path(tep).name)
        self.app.bao(f"Đã mở {Path(tep).name}. Kiểm tra lại tần số lấy mẫu cho đúng với tệp.")

    def doi_fs(self, _=None):
        try:
            fs = float(self.o_fs.get().replace(",", "."))
            if fs <= 0:
                raise ValueError
        except ValueError:
            self.o_fs.delete(0, "end")
            self.o_fs.insert(0, f"{self.fs:g}")
            self.app.bao("Tần số lấy mẫu phải là số dương", loi=True)
            return
        if fs != self.fs:
            self.nap(self.x, fs, self.ten_tep.cget("text").split(":")[0])

    def ve_goc(self):
        for t, v in ((self.f_giu, 4000), (self.f_loai, 12000), (self.fc, 4000), (self.M, 65)):
            t.dat(min(v, t.den), goi=False)
        self.cua.set("Hamming")
        self.doi()

    # ----- tính và vẽ
    def tinh(self):
        self.hen = None
        x, fs, ts = self.x, self.fs, (self.f_giu.gia_tri, self.f_loai.gia_tri, self.fc.gia_tri,
                                      int(self.M.gia_tri), CUA_SO[self.cua.get()])
        doi_tep, self.doi_tep = self.doi_tep, False

        def lam():
            y, h, z, kq = xu_ly(x, fs, *ts)
            return ts, h, kq, [rut_gon(*do_luong.pho(s, fs)) if s is not None else None
                               for s in (x if doi_tep else None, y, z)]
        self.app.nen.chay(lam, self.hien, self.loi)

    def hien(self, r):
        (f1, f2, fc, M, cua), h, kq, pho = r
        self.kq = {"tan_so_lay_mau_hz": self.fs, "tan_so_giu_hz": f1, "tan_so_con_lai_hz": f2, "fc_hz": fc,
                   "so_he_so": M, "cua_so": cua, **kq}
        self.dien(("Suy giảm đo được", so(kq["suy_giam_con_lai_db"]) + " dB"),
                  ("Lý thuyết", so(kq["suy_giam_ly_thuyet_db"]) + " dB"),
                  ("Tín hiệu giữ lại", f"{so(kq['bien_do_chon_truoc'], 4)} → {so(kq['bien_do_chon_sau'], 4)}"),
                  ("Thành phần còn lại", f"{so(kq['bien_do_con_lai_truoc'], 4)} → {so(kq['bien_do_con_lai_sau'], 6)}"))
        for d, p in zip(self.duong, pho):
            if p is not None:
                d.set_data(p[0] / 1e3, p[1])
        nua = self.fs / 2e3
        ff = np.linspace(-self.fs / 2, self.fs / 2, 1601)
        self.duong_loc.set_data(ff / 1e3, np.maximum(do_luong.db(loc.dap_ung(h, ff, self.fs)), -200))
        self.truc[0].set_xlim(-nua, nua)
        for n in self.nhan:
            n.remove()
        self.nhan = []
        moi = (f2 - f1 + self.fs / 2) % self.fs - self.fs / 2    # vị trí sau khi dịch, có tính quay vòng
        cho = [(f1, kq["bien_do_chon_truoc"], f2, kq["bien_do_con_lai_truoc"]),
               (0, kq["bien_do_chon_truoc"], moi, kq["bien_do_con_lai_truoc"]),
               (0, kq["bien_do_chon_sau"], moi, kq["bien_do_con_lai_sau"])]
        for t, (fa, a, fb, b) in zip(self.truc, cho):
            for f, bd, mau, trai in ((fa, a, NGOC, fa <= fb), (fb, b, CAM, fa > fb)):
                muc = do_luong.db(bd)
                self.nhan.append(t.plot(f / 1e3, muc, "o", ms=6, color=mau, zorder=5)[0])
                self.nhan.append(t.annotate(f"{so(f / 1e3, 1)} kHz: {so(muc, 1)} dB", (f / 1e3, muc),
                                            xytext=(-9 if trai else 9, 0), textcoords="offset points", fontsize=9,
                                            va="center", ha="right" if trai else "left", annotation_clip=True,
                                            bbox={"fc": "white", "ec": "none", "pad": 1, "alpha": 0.85}))
        for t, chu in zip(self.truc, ("Đọc: tín hiệu trong tệp I/Q", f"Kéo: dịch {so(-f1 / 1e3, 1)} kHz",
                                      f"Chặn: sau bộ lọc fc = {so(fc / 1e3, 1)} kHz, {M} hệ số")):
            t.set_title(chu)
        self.ve.draw_idle()

    def luu_so(self):
        tep = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("Bảng CSV", "*.csv")],
                                           initialdir=GOC / "ket_qua", initialfile="so_lieu.csv")
        if tep and self.kq:
            with open(tep, "w", newline="", encoding="utf-8-sig") as f:
                csv.writer(f).writerows([["dai_luong", "gia_tri"], *self.kq.items()])
            self.app.bao(f"Đã lưu số liệu: {tep}")


# ---------------------------------------------------------------- ba thẻ sóng thật
class TheThat(The):
    """Phần chung của ba thẻ sóng thật: thiếu dữ liệu thì mời tải, đủ thì nạp một lần."""
    can = ()

    def __init__(self, cha, app, ty_le=(1, 1, 1)):
        super().__init__(cha, app, ty_le)
        self.dl = None

    def mo_the(self):
        """Gọi khi người dùng chuyển sang thẻ này."""
        if self.dl is not None:
            return
        if not all((tai_du_lieu.NOI_LUU / t).exists() for t in self.can):
            self.app.moi_tai(self)
            return
        self.app.bao("Đang đọc bản thu…")
        self.app.nen.chay(self.nap, self._nap_xong, self.loi)

    def _nap_xong(self, dl):
        self.dl = dl
        self.app.bao("")
        self.tinh()

    def co_loc(self):
        self.bat = tk.BooleanVar(value=True)
        o = self.them(ttk.Frame(self.trai, style="Giay.TFrame"))
        tk.Checkbutton(o, text="Bật bộ lọc", variable=self.bat, command=self.doi, bg=GIAY, activebackground=GIAY,
                       fg=MUC, selectcolor=GIAY, font=self.app.phong, highlightthickness=0, bd=0).pack(anchor="w")

    def ve_muc(self, f0, fc):
        self.fc.dat(fc, goi=False)
        self.f0.dat(f0, goi=False)
        self.bat.set(True)
        self.doi()

    def ve_cua(self, t, f0, fc):
        """Tô khoảng tần số mà bộ lọc cho qua."""
        if self.bat.get():
            t.axvspan(f0 - fc, f0 + fc, color=VANG, alpha=0.3, lw=0)
        t.axvline(f0, color="#a87a1e", lw=1.4, ls="--")


class TheFM(TheThat):
    can = ("fm_rds_250k_1Msamples.iq",)

    def __init__(self, cha, app):
        super().__init__(cha, app, (5, 2, 3))
        self.tieu_de("Đọc chữ từ đài FM")
        self.ghi_chu("Đài gửi kèm một dòng chữ ở 57 kHz. Ngay bên cạnh, ở 67 kHz, còn một thành phần dữ liệu khác.")
        self.f0 = self.them(Truot(self.trai, "Kéo tần số này về 0", 0, 100, 0.5, 57, "kHz", self.doi))
        self.fc = self.them(Truot(self.trai, "Tần số cắt fc", 0.5, 30, 0.5, 4, "kHz", self.doi))
        self.co_loc()
        self.nut(("Về mức đọc được", lambda: self.ve_muc(57, 4)))
        self.nut(("Lưu hình…", self.luu_hinh))

    @staticmethod
    def nap():
        x = doc_ghi.doc_iq(fm.TEP)
        lech = float(np.mean(fm.giai_dieu_che_fm(x, fm.FS)))
        mpx = fm.giai_dieu_che_fm(tin_hieu.dich_tan(x, -lech, fm.FS), fm.FS)
        mpx = mpx - mpx.mean()
        pilot = loc.loc(tin_hieu.dich_tan(mpx, -19000, fm.FS), loc.thiet_ke_thong_thap(500, fm.FS, 1001))
        return mpx, pilot, do_luong.mat_do_pho(mpx, fm.FS, 8192)

    def tinh(self):
        self.hen = None
        if self.dl is None:
            return
        (mpx, pilot, pho), f0, fc, bat = self.dl, self.f0.gia_tri, self.fc.gia_tri, self.bat.get()
        self.app.bao("Đang giải mã…")

        def lam():
            y = tin_hieu.dich_tan(mpx, -f0 * 1e3, fm.FS)
            z = loc.loc(y, loc.thiet_ke_thong_thap(fc * 1e3, fm.FS, 301)) if bat else y
            nhom, dung, tong = fm.tach_nhom(fm.lay_bit_rds(z, pilot)[0])
            chu = fm.doc_nhom(nhom)[2] if dung > tong / 2 else None
            giam = [do_luong.cong_suat_bang(s, fm.FS, 64000 - f0 * 1e3, 70000 - f0 * 1e3, 8192) for s in (y, z)]
            return f0, fc, pho, do_luong.mat_do_pho(z, fm.FS, 8192), chu, dung, tong, giam[0] - giam[1]
        self.app.nen.chay(lam, self.hien, self.loi)

    def hien(self, r):
        f0, fc, (f, P), (f2, P2), chu, dung, tong, giam = r
        self.app.bao("")
        self.dien(("Dòng chữ đọc được", chu or "không đọc được"), ("Khối dữ liệu đúng", f"{dung}/{tong}"),
                  ("Thành phần 67 kHz giảm", so(giam, 1) + " dB"))
        self.hinh.clear()
        a, b = self.hinh.subplots(2, 1)
        a.plot(f / 1e3, P - P.max(), color=XANH, lw=1)
        self.ve_cua(a, f0, fc)
        for v, ten in ((7.5, "âm thanh"), (19, "pilot"), (38, "stereo"), (57, "chữ RDS"), (67, "dữ liệu khác")):
            a.text(v, 4, ten, ha="center", fontsize=9)
        a.set(xlim=(0, 100), ylim=(-70, 14), xlabel="Tần số (kHz)", ylabel="Mật độ phổ (dB)")
        a.set_title("Sau giải điều chế FM", pad=8)
        b.plot(f2 / 1e3, P2 - P.max(), color=CAM, lw=1.1)
        b.set(xlim=(-25, 25), ylim=(-130, 5), xlabel="Tần số (kHz)", ylabel="Mật độ phổ (dB)")
        b.set_title(f"Sau khi kéo {so(-f0, 1)} kHz" + (" và lọc" if self.bat.get() else ", không lọc"))
        self.ve.draw_idle()


class TheNhietKe(TheThat):
    can = tuple(f"acurite606_{i:02d}.cu8" for i in range(1, 11)) + ("tfa_01.cu8",)
    CHONG = "Hai nhiệt kế phát chồng nhau"

    def __init__(self, cha, app):
        super().__init__(cha, app)
        self.tieu_de("Đọc nhiệt kế 433 MHz")
        self.chon = tk.StringVar(value=self.CHONG)
        c = self.them(ttk.Combobox(self.trai, textvariable=self.chon, state="readonly",
                                   values=[self.CHONG] + [f"Nhiệt kế 1, bản thu {i:02d}" for i in range(1, 11)]
                                   + ["Nhiệt kế 2"]))
        c.bind("<<ComboboxSelected>>", self.tu_do)
        self.f0 = self.them(Truot(self.trai, "Kéo tần số này về 0", -125, 125, 0.1, 32.6, "kHz", self.doi))
        self.fc = self.them(Truot(self.trai, "Tần số cắt fc", 1, 40, 0.5, 5, "kHz", self.doi))
        self.co_loc()
        self.nut(("Nghe nhiệt kế 1", lambda: self.nghe(32.6)), ("Nghe nhiệt kế 2", lambda: self.nghe(57.7)))
        self.nut(("Lưu hình…", self.luu_hinh))
        self.ghi_chu("Bản thu chồng nhau được tạo bằng cách cộng hai bản thu thật.")

    def nghe(self, f):
        self.chon.set(self.CHONG)
        self.ve_muc(f, 5)

    def nap(self):
        dl = {f"Nhiệt kế 1, bản thu {i:02d}": doc_ghi.doc_iq(cb.TM / f"acurite606_{i:02d}.cu8") for i in range(1, 11)}
        dl["Nhiệt kế 2"] = doc_ghi.doc_iq(cb.TM / "tfa_01.cu8")
        a, b = dl["Nhiệt kế 1, bản thu 01"], dl["Nhiệt kế 2"]
        n = min(len(a), len(b))
        a, b = a[:n] - a.mean(), b[:n] - b.mean()
        dl[self.CHONG] = a + b * np.percentile(np.abs(a), 99) / np.percentile(np.abs(b), 99)
        return dl

    def tu_do(self, _=None):
        """Chọn bản thu khác thì tự dò lại độ lệch tần."""
        if self.dl is not None:
            f = 32.6 if self.chon.get() == self.CHONG else cb.do_lech_tan(self.dl[self.chon.get()], cb.FS) / 1e3
            self.f0.dat(round(f, 1))

    def tinh(self):
        self.hen = None
        if self.dl is None:
            return
        x, f0, fc, bat = self.dl[self.chon.get()], self.f0.gia_tri, self.fc.gia_tri, self.bat.get()

        def lam():
            f, P = do_luong.mat_do_pho(x - np.mean(x), cb.FS, 4096)
            bao = cb.duong_bao(x, cb.FS, f0 * 1e3, fc * 1e3, bat)
            nghi, nguong = cb.doc_xung(bao, cb.FS)
            doc = [[kq for kq in map(giai, cb.tach_goi(nghi, n)) if kq]
                   for n, giai in ((32, cb.giai_ma_acurite), (36, cb.giai_ma_tfa))]
            return f0, fc, f, P, bao, nguong, doc
        self.app.nen.chay(lam, self.hien, self.loi)

    def hien(self, r):
        f0, fc, f, P, bao, nguong, (d1, d2) = r
        goi, ten = (d1, "Nhiệt kế 1") if len(d1) >= len(d2) else (d2, "Nhiệt kế 2")
        # một gói lẻ có thể đúng tình cờ, nên cần ít nhất hai gói giống nhau
        kq = max(goi, key=goi.count) if goi and goi.count(max(goi, key=goi.count)) >= 2 else None
        self.dien(("Nhiệt độ", so(kq["nhiet_do"], 1) + " °C" if kq else "không đọc được"),
                  ("Máy phát", (ten + (f", độ ẩm {kq['do_am']}%" if "do_am" in kq else "")) if kq else "không rõ"),
                  ("Gói tin đúng mã kiểm tra", str(len(goi))))
        self.hinh.clear()
        a, b = self.hinh.subplots(2, 1)
        a.plot(f / 1e3, P - P.max(), color=XANH, lw=1)
        self.ve_cua(a, f0, fc)
        a.set(xlim=(-125, 125), ylim=(-60, 6), xlabel="Tần số (kHz)", ylabel="Mật độ phổ (dB)",
              title="Phổ của bản thu")
        t = np.arange(len(bao)) / cb.FS * 1e3
        giua = np.argmax(np.convolve(bao > nguong, np.ones(5000), mode="same"))
        d = min(max(0, giua - 6000), max(0, len(bao) - 30000))
        s = slice(d, d + 30000)
        b.plot(t[s], bao[s], color=NGOC if kq else CAM, lw=0.9)
        b.axhline(nguong, color="#666666", lw=1, ls="--")
        b.set(xlim=(t[s][0], t[s][-1]), xlabel="Thời gian (ms)", ylabel="Biên độ",
              title="Đường bao: nghỉ khoảng 2 ms là bit 0, khoảng 4 ms là bit 1")
        self.ve.draw_idle()


class TheVeTinh(TheThat):
    can = ("noaa_apt_argentina_11025hz.wav",)
    DONG, COT = slice(640, 1040), slice(49, 959)                 # đoạn 200 giây có đất liền, một kênh ảnh

    def __init__(self, cha, app):
        super().__init__(cha, app)
        self.ca = False
        self.tieu_de("Dựng ảnh vệ tinh NOAA")
        self.ghi_chu("Vệ tinh gửi độ sáng bằng độ to của tiếng 2.400 Hz. Phần còn lại phải lọc bỏ nằm ở −4.800 Hz.")
        self.f0 = self.them(Truot(self.trai, "Kéo tần số này về 0", 0, 4000, 50, 2400, "Hz", self.doi))
        self.fc = self.them(Truot(self.trai, "Tần số cắt fc", 200, 4500, 20, 2080, "Hz", self.doi))
        self.co_loc()
        self.nut(("Về mức ảnh nét", lambda: self.ve_muc(2400, 2080)))
        self.nut_ca = self.nut(("Dựng cả bản thu 13,7 phút", self.doi_che_do))
        self.nut(("Lưu hình…", self.luu_hinh))

    @staticmethod
    def nap():
        X, fs = vt.doc_wav(vt.TEP)
        return X, fs, vt.dung_anh(vt.do_sang(X, fs, 2080), fs)[1]    # vị trí đầu dòng dùng chung

    def doi_che_do(self):
        self.ca = not self.ca
        self.nut_ca.configure(text="Chỉ xem đoạn có đất liền" if self.ca else "Dựng cả bản thu 13,7 phút")
        self.tinh()

    def tinh(self):
        self.hen = None
        if self.dl is None:
            return
        (X, fs, dau), f0, fc, ca = self.dl, self.f0.gia_tri, self.fc.gia_tri if self.bat.get() else None, self.ca
        self.app.bao("Đang dựng ảnh…")

        def lam():
            d = dau if ca else dau[self.DONG]
            i0 = 0 if ca else int(d[0] / 4160 * fs) - 400
            x = X if ca else X[i0:int((d[-1] + 2080) / 4160 * fs) + 400]
            y = tin_hieu.dich_tan(x, -f0, fs)
            z = loc.loc(y, loc.thiet_ke_thong_thap(fc, fs, vt.HE_SO_LOC)) if fc else y
            anh = vt.dung_anh(2 * np.abs(z), fs, d - i0 / fs * 4160)[0]
            guong = -2400 - f0
            muc = [do_luong.cong_suat_bang(s[:60 * fs], fs, guong - 30, guong + 30, 8192) for s in (y, z)]
            return (anh if ca else anh[:, self.COT])[::-1, ::-1], guong, muc[0] - muc[1]
        self.app.nen.chay(lam, self.hien, self.loi)

    def hien(self, r):
        anh, guong, giam = r
        self.app.bao("")
        self.dien(("Thành phần còn lại giảm", so(giam) + " dB"), ("Vị trí của nó sau khi kéo", so(guong, 0) + " Hz"),
                  ("Kích thước ảnh", f"{so(anh.shape[0], 0)} dòng × {so(anh.shape[1], 0)} điểm"))
        self.hinh.clear()
        a = self.hinh.subplots()
        a.imshow(vt.ve_xam(anh), cmap="gray", aspect="equal", interpolation="antialiased")
        a.axis("off")
        self.ve.draw_idle()


# ---------------------------------------------------------------- cửa sổ chính
class UngDung(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Công cụ I/Q cho SDR, đề TL06-D")
        self.phong_to = max(1.0, self.winfo_fpixels("1i") / 96)  # Windows phóng to 125%, 150%… thì khung cũng rộng theo
        rong = min(self.px(1360), int(self.winfo_screenwidth() * 0.96))
        cao = min(self.px(860), int(self.winfo_screenheight() * 0.88))
        self.geometry(f"{rong}x{cao}+{(self.winfo_screenwidth() - rong) // 2}+10")
        self.minsize(min(rong, self.px(980)), min(cao, self.px(600)))
        self.configure(bg=NEN)
        try:
            self.bieu_tuong = tk.PhotoImage(file=GOC / "hinh/bieu_tuong.png")
            self.iconphoto(True, self.bieu_tuong)
        except tk.TclError:
            pass                                                 # thiếu hình biểu tượng vẫn chạy bình thường
        self._kieu()
        self.nen = ViecNen(self)
        self.trang_thai = tk.Label(self, anchor="w", bg=NEN, fg=MO, font=self.phong, padx=14, pady=5)
        self.trang_thai.pack(side="bottom", fill="x")
        self.so_the = ttk.Notebook(self)
        self.so_the.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        self.the = []
        for lop, ten in ((TheDe, "Đề TL06-D"), (TheFM, "Đài FM"), (TheNhietKe, "Nhiệt kế 433 MHz"),
                         (TheVeTinh, "Ảnh vệ tinh")):
            t = lop(self.so_the, self)
            self.so_the.add(t, text=ten)
            self.the.append(t)
        self.so_the.bind("<<NotebookTabChanged>>", self._doi_the)

    def px(self, n):
        return int(n * self.phong_to)

    def _kieu(self):
        ho = "Segoe UI" if sys.platform == "win32" else "Arial"
        self.phong = (ho, 10)
        k = ttk.Style(self)
        k.theme_use("clam")
        k.configure(".", font=self.phong, background=NEN, foreground=MUC, bordercolor=VIEN, focuscolor=DAM)
        k.configure("Nen.TFrame", background=NEN)
        k.configure("Giay.TFrame", background=GIAY)
        k.configure("Giay.TLabel", background=GIAY)
        k.configure("Mo.TLabel", background=GIAY, foreground=MO)
        k.configure("Dau.TLabel", background=GIAY, foreground=DAM, font=(ho, 11, "bold"))
        k.configure("Lon.TLabel", background=GIAY, foreground="#b4532f", font=(ho, 17, "bold"))
        k.configure("Vua.TLabel", background=GIAY, font=(ho, 13, "bold"))
        k.configure("TButton", background="#e3ebe7", padding=(10, 6), relief="flat", borderwidth=1)
        k.map("TButton", background=[("active", "#d3e0da"), ("pressed", "#c3d4cc")])
        k.configure("Chinh.TButton", background=VANG, font=(ho, 10, "bold"))
        k.map("Chinh.TButton", background=[("active", "#efc36a")])
        k.configure("Horizontal.TScale", background=DAM, troughcolor="#dde6e1", borderwidth=0, lightcolor=DAM,
                    darkcolor=DAM, sliderlength=self.px(22))
        k.map("Horizontal.TScale", background=[("active", "#3f655d")])
        k.configure("TNotebook", background=NEN, borderwidth=0)
        k.configure("TNotebook.Tab", padding=(18, 8), background="#dbe4df", font=(ho, 11))
        k.map("TNotebook.Tab", background=[("selected", GIAY)], foreground=[("selected", DAM)],
              padding=[("selected", (18, 8))], expand=[("selected", (0, 0, 0, 0))])
        k.map("TCombobox", fieldbackground=[("readonly", GIAY)], selectbackground=[("readonly", GIAY)],
              selectforeground=[("readonly", MUC)])

    def bao(self, chu, loi=False):
        self.trang_thai.configure(text=chu, fg="#b3261e" if loi else MO)

    def report_callback_exception(self, _loai, e, _tb):
        self.bao(f"Lỗi: {e}", loi=True)

    def _doi_the(self, _=None):
        t = self.the[self.so_the.index("current")]
        if isinstance(t, TheThat):
            t.mo_the()

    # ----- tải dữ liệu ngay trong ứng dụng
    def moi_tai(self, the):
        if getattr(the, "khung_tai", None):
            return
        the.khung_tai = k = ttk.Frame(the, style="Giay.TFrame", padding=24)
        k.place(relx=0.62, rely=0.45, anchor="center")
        ttk.Label(k, text="Chưa có bản thu sóng thật", style="Dau.TLabel").pack()
        the.chu_tai = ttk.Label(k, text="Cần tải khoảng 32 MB, chỉ một lần.", style="Mo.TLabel")
        the.chu_tai.pack(pady=(4, 10))
        the.thanh_tai = ttk.Progressbar(k, length=320, maximum=len(tai_du_lieu.DANH_SACH))
        the.thanh_tai.pack(pady=(0, 12))
        the.nut_tai = ttk.Button(k, text="Tải dữ liệu", style="Chinh.TButton", command=lambda: self.tai(the))
        the.nut_tai.pack()

    def tai(self, the):
        the.nut_tai.state(["disabled"])
        dem, loi = [0, ""], []

        def lam():
            tai_du_lieu.NOI_LUU.mkdir(parents=True, exist_ok=True)
            for i, (ten, (url, sha)) in enumerate(tai_du_lieu.DANH_SACH.items()):
                dem[:] = [i, ten]
                tep = tai_du_lieu.NOI_LUU / ten
                if tep.exists() and tai_du_lieu.ma_sha(tep.read_bytes()) == sha:
                    continue
                du_lieu, ly_do = tai_du_lieu.tai(url, sha)
                if du_lieu is None:
                    loi.append(f"{ten}: {ly_do}")
                else:
                    tep.write_bytes(du_lieu)
            dem[0] = len(tai_du_lieu.DANH_SACH)

        def cap_nhat():
            the.thanh_tai.configure(value=dem[0])
            the.chu_tai.configure(text=f"Đang tải {dem[1]}")
            if luong.is_alive():
                self.after(150, cap_nhat)
            elif loi:
                the.chu_tai.configure(text=f"Còn {len(loi)} tệp chưa tải được. Kiểm tra mạng rồi bấm lại.")
                the.nut_tai.state(["!disabled"])
                self.bao(loi[0], loi=True)
            else:
                for t in self.the:
                    if getattr(t, "khung_tai", None):
                        t.khung_tai.destroy()
                        t.khung_tai = None
                self._doi_the()
        luong = threading.Thread(target=lam, daemon=True)
        luong.start()
        cap_nhat()


def main():
    if sys.platform == "win32":                                  # chữ và hình không bị nhòe trên màn hình phóng to
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    UngDung().mainloop()


if __name__ == "__main__":
    main()
