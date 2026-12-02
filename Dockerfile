# Trixie tabanı açıkça seçilir: libglib t64 paket adı Debian/Ubuntu sürümleri
# arasında değiştiği için `python:3.14-slim` etiketinin sessizce başka bir
# dağıtıma kayması imaj derlemesini kırabilir.
FROM python:3.14-slim-trixie
WORKDIR /app
# OpenCV/RapidOCR için minimal çalışma zamanı kütüphaneleri.
# fonts-dejavu-core: rapor PDF'leri Türkçe glifleri taşıyan bir yazı tipi
# gerektirir; imajda hiç font yoksa hakediş PDF'i üretilemiyordu.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libglib2.0-0t64 libgomp1 libsm6 libxext6 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt
# Konteyner root olarak çalışmaz. Kalıcı dizin adlandırılmış volume ile
# bağlandığında Docker boş volume'e bu sahipliği kopyalar.
RUN useradd --system --uid 10001 --create-home --home-dir /home/mek mek \
    && mkdir -p /app/data && chown mek:mek /app/data
COPY backend backend
COPY templates templates
COPY static static
ENV HAREZMI_MODE=production
# `backend/config.py` içe aktarılırken `backend/logs`, `backend/projeler` ve
# `backend/data` alt dizinlerini yaratır. Bu dizinler git'te izlenmediği için
# temiz bir `git clone` sonrası imajda yoklardı; konteyner
# `PermissionError: /app/backend/logs` ile ölüyordu. Yalnızca çalışma zamanı
# dizinleri `mek` adına sahiplenilir; kod ağacı root'a ait ve salt-okunur kalır.
RUN mkdir -p /app/backend/logs /app/backend/projeler /app/backend/data \
    && chown -R mek:mek /app/backend/logs /app/backend/projeler /app/backend/data
USER mek
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
