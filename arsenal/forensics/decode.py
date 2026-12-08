import argparse, base64, hashlib, json, re, string, urllib.parse
from pathlib import Path

def este_text_curat(text: str) -> bool:
    return bool(text) and (sum(1 for ch in text if ch in string.printable) / len(text)) > 0.90

def incearca_base64(s: str):
    curat = "".join(s.split())
    if len(curat) < 4 or len(curat) % 4 != 0 or not re.fullmatch(r"[A-Za-z0-9+/=_-]+", curat):
        return None
    try:
        dec = base64.b64decode(curat, validate=True).decode("utf-8")
        return dec if este_text_curat(dec) and dec != s else None
    except Exception:
        return None

def incearca_hex(s: str):
    curat = s.strip().removeprefix("0x").replace(" ", "")
    if len(curat) < 2 or len(curat) % 2 != 0 or not re.fullmatch(r"[0-9a-fA-F]+", curat):
        return None
    try:
        dec = bytes.fromhex(curat).decode("utf-8")
        return dec if este_text_curat(dec) and dec != s else None
    except Exception:
        return None

def incearca_url(s: str):
    if "%" not in s:
        return None
    dec = urllib.parse.unquote(s)
    return dec if dec != s and este_text_curat(dec) else None

def decodare_straturi(valoare: str, max_pasi: int = 10):
    curent, straturi = valoare.strip(), []
    for _ in range(max_pasi):
        for nume, fn in (("url", incearca_url), ("hex", incearca_hex), ("base64", incearca_base64)):
            urm = fn(curent)
            if urm is not None:
                straturi.append({"metoda": nume, "rezultat": urm})
                curent = urm
                break
        else:
            break
    return curent, straturi

def xor_brute_force(data: bytes):
    rez = []
    for cheie in range(256):
        try:
            txt = bytes(b ^ cheie for b in data).decode("utf-8")
        except UnicodeDecodeError:
            continue
        if txt and all(ch in string.printable for ch in txt):
            scor = sum(1 for ch in txt if ch.isalnum() or ch in " _{}-:.,!?()[]")
            if scor / len(txt) > 0.85:
                rez.append({"cheie": cheie, "text": txt, "scor": scor})
    return sorted(rez, key=lambda x: x["scor"], reverse=True)

def sparge_hash(hash_tinta: str, cale_wordlist: str):
    tinta = hash_tinta.strip().lower()
    if not tinta or not Path(cale_wordlist).exists():
        return None
    fn = {32: hashlib.md5, 40: hashlib.sha1, 64: hashlib.sha256, 128: hashlib.sha512}.get(len(tinta))
    if not fn:
        return None
    for linie in Path(cale_wordlist).read_text(encoding="utf-8", errors="ignore").splitlines():
        p = linie.strip()
        if p and fn(p.encode("utf-8")).hexdigest() == tinta:
            return {"algoritm": fn.__name__, "parola": p, "hash": tinta}
    return None

def analizeaza_intrare(intrare: str, wordlist: str | None = None, hash_tinta: str | None = None):
    fisa = {"intrare_originala": intrare, "straturi_decodate": [], "text_final": intrare, "xor_candidati": [], "hash_spart": None}
    p = Path(intrare)
    if p.exists() and p.is_file():
        raw = p.read_bytes()
        fisa["xor_candidati"] = xor_brute_force(raw)[:5]
        try:
            final_txt, straturi = decodare_straturi(raw.decode("utf-8").strip())
            fisa["text_final"], fisa["straturi_decodate"] = final_txt, straturi
        except UnicodeDecodeError:
            fisa["text_final"] = "<binar>"
    else:
        final_txt, straturi = decodare_straturi(intrare)
        fisa["text_final"], fisa["straturi_decodate"] = final_txt, straturi
    if hash_tinta and wordlist:
        fisa["hash_spart"] = sparge_hash(hash_tinta, wordlist)
    return fisa

def main():
    ap = argparse.ArgumentParser(description="Decodor universal Partea A")
    ap.add_argument("--input", required=True)
    ap.add_argument("--wordlist", default="probe/wordlist.txt")
    ap.add_argument("--hash", dest="hash_tinta", default=None)
    ap.add_argument("--out", default="arsenal/forensics/fisa.json")
    args = ap.parse_args()
    fisa = analizeaza_intrare(args.input, args.wordlist, args.hash_tinta)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(fisa, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(fisa, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
