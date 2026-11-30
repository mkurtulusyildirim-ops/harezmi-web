# Yük duman testi

`smoke_load.py` gerçek HTTP sunucusu açmadan ASGI taşıyıcısıyla 80 isteği 10
eşzamanlı işçiyle çalıştırır. Amaç kapasite sertifikası değil; sağlık, katalog,
şema ve proje uçlarında belirgin kilitlenme/500 regresyonunu yakalamaktır.

```powershell
.\venv\Scripts\python.exe tests\load\smoke_load.py
```

Çıktıda istek sayısı, hata sayısı, saniyedeki istek (rps), ortalama ve p95
gecikme görünür. Üretim kapasite testi için gerçek sunucu, ayrı veritabanı ve
`httpx`/`locust` gibi bir yük üreteci kullanılmalıdır.
