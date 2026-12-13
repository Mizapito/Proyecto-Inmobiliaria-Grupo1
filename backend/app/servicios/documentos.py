"""COMP-B07 Gestor de documentos (RF-09, RF-21, ADR-02).

Los archivos (PDF de contratos, comprobantes de egresos) se guardan en la
carpeta del volumen /data/documentos, NO dentro de la base de datos.
En la base solo queda la ruta relativa del archivo.

Reglas:
  - Contratos: SOLO PDF (RF-09). Se revisa la extensión y también los primeros
    bytes del archivo (%PDF-), para que no pasen otros archivos renombrados.
  - Comprobantes de egresos: PDF, JPG o PNG.
  - El nombre en disco es aleatorio (uuid): nunca se usa el nombre que envía
    el usuario, así nadie puede escribir fuera de la carpeta.
"""
import os
import uuid

from flask import abort, current_app, send_file

# extensión -> primeros bytes que debe tener el archivo
FIRMAS = {
    "pdf": (b"%PDF-",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG\r\n\x1a\n",),
}
SOLO_PDF = ("pdf",)
PDF_O_IMAGEN = ("pdf", "jpg", "jpeg", "png")


def guardar(archivo, subcarpeta, permitidos=SOLO_PDF):
    """Valida y guarda un archivo subido. Devuelve (ruta_relativa, nombre_original)."""
    if archivo is None or not archivo.filename:
        abort(400, description="Falta elegir el archivo")
    nombre = os.path.basename(archivo.filename)
    extension = nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""
    if extension not in permitidos:
        tipos = ", ".join(p.upper() for p in permitidos if p != "jpeg")
        abort(400, description=f"Ese tipo de archivo no sirve aquí. Elija uno de estos: {tipos}")
    inicio = archivo.stream.read(8)
    archivo.stream.seek(0)
    if not any(inicio.startswith(f) for f in FIRMAS[extension]):
        abort(400, description=f"El archivo está dañado o no es un {extension.upper()} de verdad. Elija otro")

    carpeta = os.path.join(current_app.config["CARPETA_DOCUMENTOS"], subcarpeta)
    os.makedirs(carpeta, exist_ok=True)
    ruta_relativa = f"{subcarpeta}/{uuid.uuid4().hex}.{extension}"
    archivo.save(os.path.join(current_app.config["CARPETA_DOCUMENTOS"], ruta_relativa))
    return ruta_relativa, nombre[:255]


def enviar(ruta_relativa, nombre_descarga=None):
    """Entrega un archivo guardado para descargarlo."""
    if not ruta_relativa:
        abort(404)
    base = os.path.realpath(current_app.config["CARPETA_DOCUMENTOS"])
    ruta = os.path.realpath(os.path.join(base, ruta_relativa))
    if not ruta.startswith(base + os.sep) or not os.path.isfile(ruta):
        abort(404)
    return send_file(ruta, as_attachment=True,
                     download_name=nombre_descarga or os.path.basename(ruta))
