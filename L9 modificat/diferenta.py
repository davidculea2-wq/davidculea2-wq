import importlib.util
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path = [
    p for p in sys.path
    if os.path.abspath(p or os.getcwd()) != _SCRIPT_DIR
]

from pathlib import Path  # noqa: E402

BAZA_DIR = Path(_SCRIPT_DIR).resolve()
START_DIR = BAZA_DIR / "start"


def _incarca_modul_enum():
    cale_enum = BAZA_DIR / "enum.py"
    spec = importlib.util.spec_from_file_location("privesc_enum", cale_enum)
    if spec is None or spec.loader is None:
        raise ImportError(f"Nu pot încărca {cale_enum}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


_ENUM_MOD = _incarca_modul_enum()
BAZA_SUID = _ENUM_MOD.BAZA_SUID
BINARE_SUID_PERICULOASE = _ENUM_MOD.BINARE_SUID_PERICULOASE
citeste_linii = _ENUM_MOD.citeste_linii
gaseste_fisier = _ENUM_MOD.gaseste_fisier


def calculeaza_diferenta_suid(
    curente: set[str],
    baza: set[str] = BAZA_SUID,
) -> list[str]:
    """Returnează elementele SUID noi față de starea curată de bază."""
    return sorted(curente - baza)


def filtreaza_periculoase(
    elemente_noi: list[str],
    cunoscute_periculoase: set[str] = BINARE_SUID_PERICULOASE,
) -> list[str]:
    """Filtrează elementele noi care prezintă risc ridicat de escaladare."""
    return sorted(
        [
            el
            for el in elemente_noi
            if el in cunoscute_periculoase
            or el.startswith("/usr/bin/")
            or el.startswith("/bin/")
        ]
    )


def main() -> None:
    cale_suid = gaseste_fisier("suid.txt")
    curente = set(citeste_linii(cale_suid))
    noi = calculeaza_diferenta_suid(curente, BAZA_SUID)
    periculoase = filtreaza_periculoase(noi)

    print(f"{len(noi)} SUID noi fata de sistemul curat")
    for item in noi:
        print(f" {item}")

    print("\npericuloase")
    print(f"NOI: {periculoase}")


if __name__ == "__main__":
    main()