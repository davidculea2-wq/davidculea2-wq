import hashlib
import importlib.util
import io
import zipfile
from pathlib import Path
from PIL import Image

from arsenal.forensics.decode import (
    analizeaza_intrare,
    decodare_straturi,
    sparge_hash,
    xor_brute_force,
)


def _incarca_modul_b():
    repo_root = Path(__file__).resolve().parent.parent
    candidati = [
        repo_root / "arsenal" / "forensics" / "forensics_b.py",
        repo_root / "arsenal" / "forensics" / "partea_b.py",
        repo_root / "arsenal.forencsis_b.py",
    ]
    for cale in candidati:
        if cale.exists():
            spec = importlib.util.spec_from_file_location("modul_partea_b", cale)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise FileNotFoundError("Nu am gasit fisierul pentru Partea B.")


def test_straturi_multiple():
    mesaj = "FLAG{straturi_ok}"
    strat1 = mesaj.encode("utf-8").hex()
    strat2 = __import__("base64").b64encode(strat1.encode("utf-8")).decode("utf-8")
    final, pasi = decodare_straturi(strat2)
    assert final == mesaj
    assert len(pasi) >= 2


def test_xor_brute_force():
    cheie = 128
    clar = b"FLAG(xor_un_octet)"
    cifrat = bytes(b ^ cheie for b in clar)
    candidati = xor_brute_force(cifrat)
    assert any(c["cheie"] == cheie and "FLAG(xor_un_octet)" in c["text"] for c in candidati)


def test_sparge_hash(tmp_path):
    wl = tmp_path / "wordlist.txt"
    wl.write_text("admin\nparola123\nsecrit2026\n", encoding="utf-8")
    h = hashlib.md5(b"secrit2026").hexdigest()
    rez = sparge_hash(h, str(wl))
    assert rez is not None
    assert rez["parola"] == "secrit2026"


def test_analizeaza_intrare(tmp_path):
    wl = tmp_path / "wordlist.txt"
    wl.write_text("testpass\n", encoding="utf-8")
    h = hashlib.sha256(b"testpass").hexdigest()
    fisa = analizeaza_intrare("SGVsbG8=", wordlist=str(wl), hash_tinta=h)
    assert fisa["text_final"] == "Hello"
    assert fisa["hash_spart"]["parola"] == "testpass"


def test_forensics_si_lsb(tmp_path):
    pb = _incarca_modul_b()

    png_path = tmp_path / "test.png"
    Image.new("RGB", (64, 64), color=(100, 150, 200)).save(png_path, format="PNG")
    assert pb.tip_real(str(png_path)) == "png"

    stego_path = tmp_path / "stego.png"
    pb.ascunde_lsb(str(png_path), "MESAJ_LSB_TEST", str(stego_path))
    assert pb.dezvalui_lsb(str(stego_path)) == "MESAJ_LSB_TEST"

    exif_res = pb.citeste_exif_si_gps(str(png_path))
    assert "exif" in exif_res and "gps_dd" in exif_res

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("secret.txt", "CONTINUT_CARVING")
    carve_src = tmp_path / "carve.bin"
    carve_src.write_bytes(b"HEADER_ASCUNS_1234" + buf.getvalue())
    assert "HEADER_ASCUNS_1234" in pb.extrage_strings(str(carve_src))

    carve_out = tmp_path / "extras.zip"
    res = pb.file_carving(str(carve_src), str(carve_out))
    assert res["gasit"] is True
    assert res["detalii"]["continut_fisiere"]["secret.txt"] == "CONTINUT_CARVING"teste/test_decode.py