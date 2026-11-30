"""DWG → DXF dönüşüm köprüsü.

DWG kapalı bir formattır; ezdxf doğrudan okuyamaz. Bu modül, kullanıcının
sisteminde kurulu ODA File Converter (ücretsiz) veya LibreDWG ``dwg2dxf``
aracını güvenli bir alt süreçle çalıştırır. Araç yoksa dosya sessizce
reddedilmez; kurulum yönergesi içeren açık bir hata döner.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

_DWG_MAGIC = (b"AC1012", b"AC1014", b"AC1015", b"AC1018", b"AC1021", b"AC1024", b"AC1027", b"AC1032")


def is_dwg(content: bytes, filename: str = "") -> bool:
    return (filename or "").lower().endswith(".dwg") or content[:6].upper() in _DWG_MAGIC


def _oda_executable() -> str | None:
    configured = os.getenv("HAREZMI_ODA_CONVERTER") or os.getenv("HAREZMI_DWG_CONVERTER")
    if configured:
        path = Path(configured)
        if path.is_file():
            return str(path)
        if path.is_dir():
            for name in ("ODAFileConverter.exe", "ODAFileConverter"):
                candidate = path / name
                if candidate.is_file():
                    return str(candidate)
    for name in ("ODAFileConverter.exe", "ODAFileConverter"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _dwg2dxf_executable() -> str | None:
    for name in ("dwg2dxf.exe", "dwg2dxf"):
        found = shutil.which(name)
        if found:
            return found
    return None


def status() -> dict[str, Any]:
    oda = _oda_executable()
    libredwg = _dwg2dxf_executable()
    return {
        "available": bool(oda or libredwg),
        "converter": "ODA File Converter" if oda else "LibreDWG dwg2dxf" if libredwg else None,
        "path": oda or libredwg,
        "env": "HAREZMI_ODA_CONVERTER",
        "note": "DWG dosyaları DXF'e çevrilerek denetlenir; dönüşüm sadakati araca ve DWG sürümüne bağlıdır.",
    }


def convert_dwg(content: bytes, filename: str = "") -> tuple[bytes, str]:
    """DWG içeriğini DXF baytlarına çevirir; araç yoksa açıklayıcı hata verir."""
    oda = _oda_executable()
    dwg2dxf = _dwg2dxf_executable()
    if not oda and not dwg2dxf:
        raise ValueError(
            "DWG dosyası doğrudan okunamaz. ODA File Converter kurup HAREZMI_ODA_CONVERTER "
            "ortam değişkenini yürütülebilir dosyaya/dizine ayarlayın veya dosyayı DXF olarak yükleyin."
        )
    with tempfile.TemporaryDirectory(prefix="harezmi-dwg-") as folder:
        root = Path(folder)
        source = root / "input.dwg"
        source.write_bytes(content)
        output_dir = root / "out"
        output_dir.mkdir()
        if oda:
            # ODA File Converter: inputFolder outputFolder outVersion outFileType recurse audit [filter]
            command = [oda, str(root), str(output_dir), "ACAD2018", "DXF", "0", "1", source.name]
            converter = "ODA File Converter"
        else:
            target = output_dir / "input.dxf"
            command = [dwg2dxf, "-o", str(target), str(source)]
            converter = "LibreDWG dwg2dxf"
        try:
            completed = subprocess.run(command, capture_output=True, timeout=120, check=False)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("DWG → DXF dönüşümü 120 saniyelik sınırı aştı. Dosyayı küçültün veya DXF yükleyin.") from exc
        candidates = list(output_dir.glob("*.dxf")) + list(output_dir.glob("*.DXF"))
        if completed.returncode or not candidates:
            error = (completed.stderr or completed.stdout or b"").decode("utf-8", errors="replace")[-800:]
            raise ValueError(f"DWG → DXF dönüşümü başarısız ({converter}). {error}".strip())
        target = max(candidates, key=lambda path: path.stat().st_size)
        return target.read_bytes(), converter
