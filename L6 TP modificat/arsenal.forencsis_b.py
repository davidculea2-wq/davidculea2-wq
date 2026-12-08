import io
import re
import zipfile
from pathlib import Path
from PIL import Image
from PIL.ExifTags import GPSTAGS, TAGS


def tip_real(cale: str) -> str:
    header = Path(cale).read_bytes()[:16]
    if header.startswith(b"%PDF-"):
        return "pdf"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if header.startswith(b"PK\x03\x04"):
        return "zip"
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return "webp"
    return f"necunoscut ({header[:8].hex()})"


def extrage_strings(cale: str, lungime_minima: int = 4):
    data = Path(cale).read_bytes()
    return [
        m.decode("ascii", errors="ignore")
        for m in re.findall(rf"[ -~]{{{lungime_minima},}}".encode("ascii"), data)
    ]


def _rat_to_float(val) -> float:
    if isinstance(val, tuple) and len(val) == 2:
        return val[0] / val[1] if val[1] else 0.0
    if hasattr(val, "numerator") and hasattr(val, "denominator"):
        return val.numerator / val.denominator if val.denominator else 0.0
    return float(val)


def _dms_to_dd(dms, ref: str) -> float:
    grade = _rat_to_float(dms[0])
    minute = _rat_to_float(dms[1])
    secunde = _rat_to_float(dms[2])
    dd = grade + (minute / 60.0) + (secunde / 3600.0)
    if ref in ("S", "W"):
        dd = -dd
    return round(dd, 6)


def citeste_exif_si_gps(cale: str) -> dict:
    img = Image.open(cale)
    exif_raw = img.getexif()
    rezultat = {"exif": {}, "gps_dms": None, "gps_dd": None}

    if not exif_raw:
        return rezultat

    for tag_id, val in exif_raw.items():
        tag_name = TAGS.get(tag_id, str(tag_id))
        if tag_name != "GPSInfo":
            rezultat["exif"][tag_name] = str(val)

    gps_ifd = None
    try:
        gps_ifd = exif_raw.get_ifd(0x8825)
    except Exception:
        gps_ifd = exif_raw.get(34853)

    if isinstance(gps_ifd, dict) and gps_ifd:
        gps_parsed = {GPSTAGS.get(k, str(k)): v for k, v in gps_ifd.items()}
        rezultat["gps_dms"] = {k: str(v) for k, v in gps_parsed.items()}

        lat = gps_parsed.get("GPSLatitude")
        lat_ref = gps_parsed.get("GPSLatitudeRef")
        lon = gps_parsed.get("GPSLongitude")
        lon_ref = gps_parsed.get("GPSLongitudeRef")

        if lat and lat_ref and lon and lon_ref:
            rezultat["gps_dd"] = {
                "latitudine": _dms_to_dd(lat, str(lat_ref)),
                "longitudine": _dms_to_dd(lon, str(lon_ref)),
            }

    return rezultat


def file_carving(
    cale: str,
    iesire: str = "probe/extras_carving.bin",
    semnatura: bytes = b"PK\x03\x04",
) -> dict:
    data = Path(cale).read_bytes()
    offset = data.find(semnatura)
    if offset == -1:
        return {
            "gasit": False,
            "offset": None,
            "cale_iesire": None,
            "detalii": "Semnatura nu a fost gasita",
        }

    extras = data[offset:]
    out_path = Path(iesire)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(extras)

    detalii = {"dimensiune_octeti": len(extras), "primele_16_hex": extras[:16].hex()}
    try:
        with zipfile.ZipFile(io.BytesIO(extras)) as zf:
            detalii["fisiere_in_zip"] = zf.namelist()
            detalii["continut_fisiere"] = {
                nume: zf.read(nume).decode("utf-8", errors="replace")
                for nume in zf.namelist()
            }
    except zipfile.BadZipFile:
        detalii["text_extras"] = extras.decode("utf-8", errors="ignore")

    return {
        "gasit": True,
        "offset": offset,
        "cale_iesire": str(out_path),
        "detalii": detalii,
    }


def ascunde_lsb(cale_poza: str, mesaj: str, cale_iesire: str = "stego.png") -> str:
    img = Image.open(cale_poza).convert("RGB")
    px = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
    biti = "".join(f"{b:08b}" for b in mesaj.encode("utf-8")) + "00000000"

    if len(biti) > len(px) * 3:
        raise ValueError("Mesajul este prea lung pentru imaginea selectata.")

    nou_px = []
    idx = 0
    for r, g, b in px:
        canal = []
        for c in (r, g, b):
            if idx < len(biti):
                c = (c & ~1) | int(biti[idx])
                idx += 1
            canal.append(c)
        nou_px.append(tuple(canal))

    out = Image.new("RGB", img.size)
    out.putdata(nou_px)
    out.save(cale_iesire, format="PNG")
    return cale_iesire


def dezvalui_lsb(cale_stego: str) -> str:
    img = Image.open(cale_stego).convert("RGB")
    px = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
    biti = "".join(str(c & 1) for r, g, b in px for c in (r, g, b))

    octeti = bytearray()
    for i in range(0, len(biti) - 7, 8):
        val = int(biti[i : i + 8], 2)
        if val == 0:
            break
        octeti.append(val)

    return octeti.decode("utf-8", errors="replace")