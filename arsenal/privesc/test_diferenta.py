import importlib.util
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path = [
    p for p in sys.path
    if os.path.abspath(p or os.getcwd()) != _SCRIPT_DIR
]
if _SCRIPT_DIR not in sys.path:
    sys.path.append(_SCRIPT_DIR)

from pathlib import Path  # noqa: E402

from diferenta import calculeaza_diferenta_suid, filtreaza_periculoase  # noqa: E402


def _incarca_modul_enum():
    cale_enum = Path(__file__).resolve().parent / "enum.py"
    spec = importlib.util.spec_from_file_location("privesc_enum_test", cale_enum)
    if spec is None or spec.loader is None:
        raise ImportError(f"Nu pot încărca {cale_enum}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


_ENUM_MOD = _incarca_modul_enum()
BAZA_SUID = _ENUM_MOD.BAZA_SUID
construieste_raport = _ENUM_MOD.construieste_raport


def test_diferenta_suid_si_periculoase():
    noi_asteptate = [
        "/bin/cp",
        "/bin/find",
        "/usr/bin/nmap",
        "/usr/bin/vim.basic",
    ]
    curente = BAZA_SUID | set(noi_asteptate)

    noi = calculeaza_diferenta_suid(curente, BAZA_SUID)
    periculoase = filtreaza_periculoase(noi)

    assert len(noi) == 4
    assert noi == sorted(noi_asteptate)
    assert periculoase == sorted(noi_asteptate)


def test_structura_raport_enum():
    raport = construieste_raport()
    assert "categorii" in raport
    assert "rezumat" in raport
    assert "suid" in raport["rezumat"]
    assert "sudo" in raport["rezumat"]
    assert "cron" in raport["rezumat"]