import os
import sys

# Scoate folderul scriptului din sys.path ca `import enum` din librăria standard
# (folosit de `re` în Python 3.14) să nu încarce acest fișier în loc de modulul standard.
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path = [
    p for p in sys.path
    if os.path.abspath(p or os.getcwd()) != _SCRIPT_DIR
]

import json  # noqa: E402
from pathlib import Path  # noqa: E402

BAZA_DIR = Path(_SCRIPT_DIR).resolve()
START_DIR = BAZA_DIR / "start"

BAZA_SUID = {
    "/bin/cat",
    "/bin/grep",
    "/bin/less",
    "/bin/ls",
    "/bin/more",
    "/bin/nano",
    "/usr/bin/awk",
    "/usr/bin/head",
    "/usr/bin/tail",
}

BINARE_SUID_PERICULOASE = {
    "/bin/cp",
    "/bin/find",
    "/usr/bin/nmap",
    "/usr/bin/vim.basic",
}


def gaseste_fisier(nume: str) -> Path:
    """Caută fișierul în `start/` sau direct în `arsenal/privesc/`."""
    cale_start = START_DIR / nume
    if cale_start.exists():
        return cale_start
    return BAZA_DIR / nume


def citeste_linii(cale: Path) -> list[str]:
    """Citește liniile nevide și fără comentarii dintr-un fișier text."""
    if not cale.exists():
        return []
    with cale.open("r", encoding="utf-8") as f:
        return [
            linie.strip()
            for linie in f
            if linie.strip() and not linie.strip().startswith("#")
        ]


def analizeaza_suid(linii: list[str]) -> list[dict]:
    return [
        {
            "cale": element,
            "nou": element not in BAZA_SUID,
            "risc": (
                "mare"
                if element in BINARE_SUID_PERICULOASE or element not in BAZA_SUID
                else "scazut"
            ),
        }
        for element in sorted(set(linii))
    ]


def analizeaza_sudo(linii: list[str]) -> list[dict]:
    return [
        {
            "regula": linie,
            "risc": (
                "mare"
                if ("ALL" in linie or "/bin/sh" in linie or "/bin/bash" in linie)
                else "mediu"
            ),
        }
        for linie in sorted(set(linii))
    ]


def analizeaza_cron(linii: list[str]) -> list[dict]:
    return [
        {
            "task": linie,
            "risc": (
                "mare"
                if ("/tmp/" in linie or "curl" in linie or "wget" in linie or "sh " in linie)
                else "scazut"
            ),
        }
        for linie in sorted(set(linii))
    ]


def extrage_utilizatori(intrari_sudo: list[dict], intrari_cron: list[dict]) -> list[str]:
    utilizatori = {"root", "ana", "www-data"}
    for item in intrari_sudo:
        regula = item.get("regula", "")
        token = regula.split()[0] if regula.split() else ""
        if token and token.isidentifier():
            utilizatori.add(token)
    for item in intrari_cron:
        task = item.get("task", "")
        parti = task.split()
        if len(parti) >= 6 and parti[5].isidentifier():
            utilizatori.add(parti[5])
    return sorted(utilizatori)


def construieste_raport(baza_dir: Path = BAZA_DIR) -> dict:
    suid_linii = citeste_linii(gaseste_fisier("suid.txt"))
    sudo_linii = citeste_linii(gaseste_fisier("sudo.txt"))
    cron_linii = citeste_linii(gaseste_fisier("crontab.txt"))

    suid_items = analizeaza_suid(suid_linii)
    sudo_items = analizeaza_sudo(sudo_linii)
    cron_items = analizeaza_cron(cron_linii)
    utilizatori = extrage_utilizatori(sudo_items, cron_items)

    return {
        "categorii": {
            "suid": suid_items,
            "sudo": sudo_items,
            "cron": cron_items,
        },
        "rezumat": {
            "suid": {
                "gasite": len(suid_items),
                "risc_mare": sum(1 for x in suid_items if x.get("risc") == "mare"),
            },
            "sudo": {
                "gasite": len(sudo_items),
                "risc_mare": sum(1 for x in sudo_items if x.get("risc") == "mare"),
            },
            "cron": {
                "gasite": len(cron_items),
                "risc_mare": sum(1 for x in cron_items if x.get("risc") == "mare"),
            },
            "utilizatori": utilizatori,
        },
    }


def salveaza_json(date: dict, iesire: Path = BAZA_DIR / "enum.json") -> Path:
    iesire.parent.mkdir(parents=True, exist_ok=True)
    with iesire.open("w", encoding="utf-8") as f:
        json.dump(date, f, indent=4, ensure_ascii=False)
    return iesire


def main() -> None:
    raport = construieste_raport()
    cale_json = salveaza_json(raport)

    rez = raport.get("rezumat", {})
    suid_info = rez.get("suid", {})
    sudo_info = rez.get("sudo", {})
    cron_info = rez.get("cron", {})
    users = rez.get("utilizatori", [])

    print(f"SUID: {suid_info.get('gasite', 0)}/{suid_info.get('risc_mare', 0)}")
    print(f"Sudo: {sudo_info.get('gasite', 0)}/{sudo_info.get('risc_mare', 0)}")
    print(f"Cron: {cron_info.get('gasite', 0)}/{cron_info.get('risc_mare', 0)}")
    print(f"Utilizatori: {', '.join(users)}")
    print(f"JSON salvat in: {cale_json}")


if __name__ == "__main__":
    main()