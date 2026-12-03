"""COMP-B15 Lector de PDF: lee un PDF y sugiere monto, fecha y número de factura."""
import re
import pdfplumber

def leer_texto(ruta_pdf):
    """Devuelve el texto del PDF. Si no tiene texto (es escaneado), usa OCR."""
    with pdfplumber.open(ruta_pdf) as pdf:
        texto = "\n".join((p.extract_text() or "") for p in pdf.pages)
    if texto.strip():
        return texto
    # PDF escaneado: convertir cada página en imagen y pasarla a Tesseract
    import pytesseract                      # pip install pytesseract
    from pdf2image import convert_from_path  # pip install pdf2image (usa poppler-utils)
    paginas = convert_from_path(ruta_pdf, dpi=300)
    return "\n".join(pytesseract.image_to_string(img, lang="spa") for img in paginas)

def sugerir_datos(texto):
    """Busca los datos con expresiones regulares sencillas. Si no encuentra uno, queda en None."""
    monto = re.search(r"total[^0-9$]*\$?\s*([0-9]{1,3}(?:[.,][0-9]{3})*[.,][0-9]{2})", texto, re.I)
    fecha = re.search(r"\b([0-3]?[0-9])[/-]([01]?[0-9])[/-](20[0-9]{2})\b", texto)
    numero = re.search(r"\b(\d{3}-\d{3}-\d{9})\b", texto)  # formato de factura en Ecuador
    return {
        "monto": monto.group(1).replace(",", ".") if monto else None,
        "fecha": f"{fecha.group(3)}-{int(fecha.group(2)):02d}-{int(fecha.group(1)):02d}" if fecha else None,
        "numero_factura": numero.group(1) if numero else None,
    }
