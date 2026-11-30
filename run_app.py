import uvicorn
import webbrowser
import threading
import time
import sys
from pathlib import Path

# Projenin kök dizinini sys.path'e ekle
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# Windows'ta yönlendirilmiş çıktı cp1254 olabildiğinden emoji/Unicode baskısı
# UnicodeEncodeError ile sunucuyu düşürmesin.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def open_browser():
    # Sunucunun ayağa kalkması için 2 saniye bekle
    time.sleep(2)
    url = "http://127.0.0.1:8000/"
    print(f"\nTarayıcı açılıyor: {url}")
    webbrowser.open(url)

if __name__ == "__main__":
    print("==================================================")
    print("🚀 HAREZMİ JARVIS WEB UYGULAMASI BAŞLATILIYOR...")
    print("==================================================")
    print("Sunucu arka planda çalışıyor. Kapatmak için bu terminalde CTRL+C yapın.\n")
    
    # Tarayıcıyı arka planda açmak için bir thread başlat
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Uvicorn sunucusunu başlat (reload=False ile daha kararlı çalışır)
    try:
        uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=False)
    except KeyboardInterrupt:
        print("\nSunucu kapatıldı.")
    except Exception as e:
        print(f"\n[HATA] Sunucu başlatılamadı: {e}")
        input("Kapatmak için Enter'a basın...")
