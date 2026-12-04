"""Proje ağacını `proje_agaci.txt` dosyasına yazan yardımcı betik."""
import sys
from pathlib import Path
from datetime import datetime

# Windows konsolu varsayılan olarak cp1254 açıldığında emoji/Türkçe karakterler
# yazdırılamıyor ve betik dosyayı yazmadan düşüyordu. Çıktıyı UTF-8'e sabitle.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def get_size_format(b, factor=1024, suffix="B"):
    for unit in ["", "K", "M", "G", "T", "P", "E", "Z"]:
        if b < factor:
            return f"{b:.1f} {unit}{suffix}"
        b /= factor
    return f"{b:.1f} Y{suffix}"


def get_icon(path):
    if path.is_dir(): return "📁"
    ext = path.suffix.lower()
    if ext == ".py": return "🐍"
    if ext in [".html", ".htm"]: return "🌐"
    if ext in [".js", ".css"]: return "🎨"
    if ext in [".json", ".yaml", ".yml", ".ini"]: return "⚙️"
    if ext in [".md", ".txt"]: return "📄"
    if ext in [".png", ".jpg", ".jpeg", ".svg", ".ico"]: return "🖼️"
    if ext == ".pdf": return "📕"
    if ext in [".zip", ".tar", ".gz"]: return "📦"
    return "📄"


def build_tree(directory, prefix="", ignore_dirs=None, stats=None):
    if ignore_dirs is None:
        ignore_dirs = {'.git', '__pycache__', 'venv', '.venv', 'node_modules', '.idea', '.vscode', '.pytest_cache', 'backups'}
    if stats is None:
        stats = {"folders": 0, "files": 0, "py_files": 0, "py_lines": 0}

    path = Path(directory)
    try:
        # Dosya ve klasörleri sırala (Klasörler önce, sonra dosyalar)
        entries = sorted([e for e in path.iterdir() if e.name not in ignore_dirs and not e.name.startswith('.')],
                         key=lambda x: (x.is_file(), x.name.lower()))
    except PermissionError:
        return []

    lines = []
    for i, entry in enumerate(entries):
        is_last = (i == len(entries) - 1)
        connector = "└── " if is_last else "├── "
        icon = get_icon(entry)

        if entry.is_dir():
            stats["folders"] += 1
            lines.append(f"{prefix}{connector}{icon} {entry.name}/")
            # Alt klasörleri recursive olarak tara
            sub_lines = build_tree(entry, prefix + ("    " if is_last else "│   "), ignore_dirs, stats)
            lines.extend(sub_lines)
        else:
            stats["files"] += 1
            size_str = get_size_format(entry.stat().st_size)

            # Python dosyası ise satır sayısını hesapla
            if entry.suffix.lower() == '.py':
                stats["py_files"] += 1
                try:
                    with open(entry, 'r', encoding='utf-8', errors='ignore') as f:
                        stats["py_lines"] += sum(1 for _ in f)
                except Exception:
                    pass

            lines.append(f"{prefix}{connector}{icon} {entry.name}  ({size_str})")

    return lines


def main():
    print("Proje agaci olusturuluyor, lutfen bekleyin...\n")
    root_dir = Path(".")
    abs_path = root_dir.resolve()

    header = [
        "🌳 PROJE AĞACI: Harezmi MEP Web Sitesi",
        f"📅 Tarih: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"📂 Konum: {abs_path.name} (yerel çalışma dizini)",
        "=" * 70
    ]

    stats = {"folders": 0, "files": 0, "py_files": 0, "py_lines": 0}
    tree_lines = build_tree(root_dir, stats=stats)

    footer = [
        "=" * 70,
        "📊 ÖZET",
        f"   Toplam Klasör : {stats['folders']}",
        f"   Toplam Dosya  : {stats['files']}",
        f"   Python Dosya  : {stats['py_files']}",
        f"   Toplam Python Satırı : {stats['py_lines']:,}",
        "=" * 70
    ]

    full_output = "\n".join(header + tree_lines + footer)

    # Önce dosyaya yaz: konsol kodlaması hata verse bile çıktı kaybolmasın.
    with open("proje_agaci.txt", "w", encoding="utf-8") as f:
        f.write(full_output)

    # Terminale yazdır
    print(full_output)

    print("\n[OK] Ağaç yapısı 'proje_agaci.txt' dosyasına kaydedildi.")


if __name__ == "__main__":
    main()
