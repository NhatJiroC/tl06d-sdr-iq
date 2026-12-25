"""Tải các bản ghi sóng thật dùng cho ba thử nghiệm thực tế (khoảng 32 MB).

    python tai_du_lieu.py

Bản ghi thuộc về các dự án gốc nên repo này chỉ lưu đường dẫn và mã SHA-256,
không lưu lại tệp. Mã SHA-256 bảo đảm tệp tải về đúng là tệp nhóm đã dùng.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

NOI_LUU = Path(__file__).parent / "du_lieu/thuc_te"
RAW = "https://raw.githubusercontent.com/"
RTL = RAW + "merbanan/rtl_433_tests/master/tests/"

DANH_SACH = {
    "fm_rds_250k_1Msamples.iq": (RAW + "777arc/498x/master/fm_rds_250k_1Msamples.iq",
        "c336b7be8e08081521465916921bf995253701eb84d218cf73a02dde958a890b"),
    "noaa_apt_argentina_11025hz.wav": (RAW + "martinber/noaa-apt/master/docs/examples/argentina.wav",
        "50160851becd599796c0603a67c4d6b865cd70a096dca8ae7807dc3d3bd78691"),
    "acurite606_01.cu8": (RTL + "acurite/Acurite_606TX/05/gfile001.cu8",
        "0562297543d27a06a23c40964a327c347b3e5d3af8e71cf07bfaafc1eb2f509a"),
    "acurite606_01.json": (RTL + "acurite/Acurite_606TX/05/gfile001.json",
        "0e939705b37c5b4cee674a60aec4072956f1500f4745bbfc8043d478b31f8d6f"),
    "acurite606_02.cu8": (RTL + "acurite/Acurite_606TX/05/gfile002.cu8",
        "a0dd8f672acb049f0279b06bf22faa8eeb09c003b1d92c99dc77ad34c67050e2"),
    "acurite606_02.json": (RTL + "acurite/Acurite_606TX/05/gfile002.json",
        "7c7f16a1892e08875b3ed19193b2b3f4a8901eca3ac93ebff836619cd2fe2e1c"),
    "acurite606_03.cu8": (RTL + "acurite/Acurite_606TX/05/gfile003.cu8",
        "a961d503e73ae0b94268ad619d6eab16a13f8d04f20b0cb2e2238163aceb9097"),
    "acurite606_03.json": (RTL + "acurite/Acurite_606TX/05/gfile003.json",
        "c73b38cee387c725cbeec9629903ca728176464fbffd484d5d02efa98f799e16"),
    "acurite606_04.cu8": (RTL + "acurite/Acurite_606TX/05/gfile004.cu8",
        "2319368045f11c75a2463eec937296d7ae60f3bcd3605472c3becc32db2d3fef"),
    "acurite606_04.json": (RTL + "acurite/Acurite_606TX/05/gfile004.json",
        "03194aa80cb31a40bf7be65ae379d51024148ed3276bdfa74f747f6a86ac1d51"),
    "acurite606_05.cu8": (RTL + "acurite/Acurite_606TX/05/gfile005.cu8",
        "1c0c7ed8f95140789666f052343dbc1fddb60e5b756cabcf0406726aecb29a40"),
    "acurite606_05.json": (RTL + "acurite/Acurite_606TX/05/gfile005.json",
        "aac525a8456d08fb7c86fdeaa62c5b9146dbceb3f6ab0ba1f96a4cacdd86fe17"),
    "acurite606_06.cu8": (RTL + "acurite/Acurite_606TX/05/gfile006.cu8",
        "89526f55f4828b42c01498efec3d3529f68f4f946a1aed686fbdcb91a53e6c89"),
    "acurite606_06.json": (RTL + "acurite/Acurite_606TX/05/gfile006.json",
        "e9cab2dceda618bb50f657e8f7e43886b85a9aa2eccc770b042682c2e313c45c"),
    "acurite606_07.cu8": (RTL + "acurite/Acurite_606TX/05/gfile007.cu8",
        "9e377ab5340c0c499b16fd903dca17a6221f922df60cd53f1c7c1347001ca954"),
    "acurite606_07.json": (RTL + "acurite/Acurite_606TX/05/gfile007.json",
        "fcd4002275bfc92e32c7547b3bad908f1a164ec3d8266ba1d4816f7e4f74665d"),
    "acurite606_08.cu8": (RTL + "acurite/Acurite_606TX/05/gfile008.cu8",
        "3e408d605ac84d941d59212261716cb9322809bc9585cb5ac6d068e565989ce7"),
    "acurite606_08.json": (RTL + "acurite/Acurite_606TX/05/gfile008.json",
        "cf1d630de5d035c44893e1f3e6d6ec158d59e5f62d184f585b0592b9f54fd521"),
    "acurite606_09.cu8": (RTL + "acurite/Acurite_606TX/05/gfile009.cu8",
        "6a85efa3a275436a1260cd5015a00db9f4bfdd7bf2f4558d9314b11d6ca3dca0"),
    "acurite606_09.json": (RTL + "acurite/Acurite_606TX/05/gfile009.json",
        "d257694a3abf66f5a2dc1ffd1844241229d465db8c1c5094e136cd073a3e57d5"),
    "acurite606_10.cu8": (RTL + "acurite/Acurite_606TX/05/gfile010.cu8",
        "6ba551f8774cfdf444a43b9d55b1fc77b388024553d9533c57e9ca98707742d0"),
    "acurite606_10.json": (RTL + "acurite/Acurite_606TX/05/gfile010.json",
        "e9aa0f29ae012cb0b0f8fb6b005288a8b42ec395f79ad33591285c42e0bcc738"),
    "tfa_01.cu8": (RTL + "TFA-Twin-Plus-30.3049/01/gfile001.cu8",
        "bbf5bf6fbd4cbd25849db58e17473a159be92d0db9d7eeb7dfffe15eb022ee46"),
    "tfa_01.json": (RTL + "TFA-Twin-Plus-30.3049/01/gfile001.json",
        "c31f9a4f979e20c677deb2ae55d22d7ec4d8d67d1472aab0dde862661ee8bbbf"),
}


def ma_sha(du_lieu):
    return hashlib.sha256(du_lieu).hexdigest()


def duong_du_phong(url):
    """Cùng tệp đó trên jsDelivr, dùng khi máy chủ của GitHub quá tải."""
    chu, repo, nhanh, tep = url[len(RAW):].split("/", 3)
    return f"https://cdn.jsdelivr.net/gh/{chu}/{repo}@{nhanh}/{tep}"


def tai(url, sha):
    """Thử GitHub trước, lỗi thì chuyển sang đường dự phòng. Trả về (dữ liệu, lỗi cuối)."""
    loi = None
    for dia_chi in (url, duong_du_phong(url), url):
        try:
            with urllib.request.urlopen(dia_chi, timeout=60) as r:
                du_lieu = r.read()
        except OSError as e:
            loi = str(e)
            continue
        if ma_sha(du_lieu) == sha:
            return du_lieu, None
        loi = "tệp trên mạng khác với tệp nhóm đã dùng"
    return None, loi


def main():
    NOI_LUU.mkdir(parents=True, exist_ok=True)
    loi = 0
    for ten, (url, sha) in DANH_SACH.items():
        tep = NOI_LUU / ten
        if tep.exists() and ma_sha(tep.read_bytes()) == sha:
            print(f"  có sẵn   {ten}")
            continue
        du_lieu, ly_do = tai(url, sha)
        if du_lieu is None:
            print(f"  LỖI TẢI  {ten}: {ly_do}")
            loi += 1
            continue
        tep.write_bytes(du_lieu)
        print(f"  đã tải   {ten} ({len(du_lieu) / 1e6:.1f} MB)")
    print("Xong." if not loi else f"Còn {loi} tệp bị lỗi. Chạy lại lệnh này để tải tiếp.")
    return 1 if loi else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
