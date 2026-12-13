# Contenedor del backend: Apache + mod_wsgi + Flask (ADR-01, DADS §4)
FROM python:3.12-slim

# Apache y lo necesario para compilar mod_wsgi
RUN apt-get update \
    && apt-get install -y --no-install-recommends apache2 apache2-dev gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt mod_wsgi==5.0.2

COPY . .

# Carpeta de los PDF (volumen /data/documentos, ADR-02 y RNF-05)
RUN mkdir -p /data/documentos && chown -R www-data:www-data /data/documentos

EXPOSE 8000
# mod_wsgi-express arranca un Apache propio dentro del contenedor.
# No usa el Apache2 del servidor ni los puertos 80/443 (RNF-12).
CMD ["mod_wsgi-express", "start-server", "wsgi.py", \
     "--port", "8000", "--processes", "1", "--threads", "5", \
     "--user", "www-data", "--group", "www-data", "--log-to-terminal"]
