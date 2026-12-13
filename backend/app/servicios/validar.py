"""Funciones pequeñas para validar los datos que llegan en JSON."""
import re
from decimal import Decimal

from werkzeug.exceptions import BadRequest


# Nombre de cada campo tal como lo ve la persona en la pantalla. Los mensajes de error
# nunca muestran el nombre interno (por ejemplo «valor_unitario»).
NOMBRES = {
    "nombres": "Nombres", "apellidos": "Apellidos", "correo": "Correo electrónico",
    "telefono": "Teléfono", "direccion": "Dirección", "identificacion": "Número de documento",
    "tipo_identificacion": "Documento", "tipo_persona": "Tipo", "rol": "Rol",
    "nombre_usuario": "Nombre de usuario", "nombre": "Nombre", "ubicacion": "Ubicación",
    "metros_cuadrados": "Metros cuadrados", "caracteristicas_infra": "Características",
    "precio": "Precio de adquisición", "anio_adquisicion": "Año de adquisición",
    "modalidad": "Modalidad", "modalidad_actual": "Modalidad", "id_propietario": "Propietario",
    "id_inmueble": "Inmueble", "id_inquilino": "Inquilino", "id_admin_externo": "Administrador externo",
    "id_contrato_trad": "Contrato", "fecha_inicio": "Fecha de inicio", "fecha_fin": "Fecha de fin",
    "valor_mensual": "Valor mensual", "monto_garantia": "Garantía",
    "dias_aviso_vencimiento": "Días de aviso", "porcentaje_comision": "Comisión",
    "plataforma": "Plataforma", "plataforma_otra": "¿Cuál plataforma?", "concepto": "Concepto",
    "monto": "Monto", "mes": "Mes que paga", "anio": "Año", "fecha_pago": "Fecha de pago",
    "observacion": "Observación", "categoria": "Categoría", "fecha_egreso": "Fecha",
    "numero_factura": "N.º factura", "descripcion": "Descripción", "cantidad": "Cantidad",
    "estado_fisico": "Estado físico", "valor_unitario": "Valor unitario",
}
MAXIMO_DINERO = Decimal("9999999999.99")   # lo que cabe en NUMERIC(12,2)


class ErrorDeCampo(BadRequest):
    """Error 400 que dice en qué campo está el problema, para que la pantalla
    ponga el aviso justo arriba de ese campo."""

    def __init__(self, campo, mensaje):
        super().__init__(description=mensaje)
        self.campo = campo


def error_campo(campo, mensaje):
    raise ErrorDeCampo(campo, mensaje)


def nombre_de(campo):
    return NOMBRES.get(campo, campo.replace("_", " ").capitalize())


def texto(datos, campo, obligatorio=True, maximo=255):
    valor = (datos.get(campo) or "")
    valor = str(valor).strip()
    if obligatorio and not valor:
        error_campo(campo, f"Falta llenar «{nombre_de(campo)}»")
    if len(valor) > maximo:
        error_campo(campo, f"«{nombre_de(campo)}» es muy largo: escriba máximo {maximo} letras")
    return valor or None


def telefono(datos, campo="telefono", obligatorio=False):
    """Teléfono de Ecuador: solo números, 9 dígitos (fijo con código de
    provincia, ej. 022345678) o 10 dígitos (celular, ej. 0991234567).
    Observación de la sesión de validación del 10/12/2026 (INC-12)."""
    valor = str(datos.get(campo) or "").strip().replace(" ", "")
    if not valor:
        if obligatorio:
            error_campo(campo, "Falta llenar el teléfono")
        return None
    if not re.fullmatch(r"[0-9]{9,10}", valor):
        error_campo(campo, "El teléfono lleva solo números: 10 si es celular (0991234567) "
                           "o 9 si es fijo (022345678)")
    return valor


def identificacion(tipo, valor):
    """Cédula 10 dígitos, RUC 13 dígitos, pasaporte de 5 a 20 letras o números."""
    if tipo == "CEDULA" and not re.fullmatch(r"[0-9]{10}", valor):
        error_campo("identificacion", "La cédula lleva 10 números, sin letras ni guiones")
    if tipo == "RUC" and not re.fullmatch(r"[0-9]{13}", valor):
        error_campo("identificacion", "El RUC lleva 13 números, sin letras ni guiones")
    if tipo == "PASAPORTE" and not re.fullmatch(r"[A-Za-z0-9]{5,20}", valor):
        error_campo("identificacion", "El pasaporte lleva de 5 a 20 letras o números, sin espacios")
    return valor


def correo(datos, campo="correo"):
    valor = texto(datos, campo, maximo=150)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", valor):
        error_campo(campo, "El correo no está completo. Ej: nombre@gmail.com")
    return valor


def decimal(datos, campo, minimo=None, mayor_que=None):
    crudo = str(datos.get(campo) if datos.get(campo) is not None else "").strip()
    if not crudo:
        error_campo(campo, f"Falta llenar «{nombre_de(campo)}»")
    # Solo cifras: no se acepta la «e» (1e5), ni otras letras
    if not re.fullmatch(r"-?([0-9]+(\.[0-9]*)?|\.[0-9]+)", crudo):
        error_campo(campo, f"En «{nombre_de(campo)}» escriba solo números. Ej: 350.50")
    valor = Decimal(crudo)
    if minimo is not None and valor < minimo:
        error_campo(campo, f"«{nombre_de(campo)}» no puede ser menor que {minimo}")
    if mayor_que is not None and valor <= mayor_que:
        error_campo(campo, f"«{nombre_de(campo)}» debe ser mayor que {mayor_que}")
    if valor > MAXIMO_DINERO:
        error_campo(campo, f"«{nombre_de(campo)}» es un número demasiado grande. Revise si sobran cifras")
    return valor


def entero(datos, campo, minimo=None, maximo=None):
    crudo = str(datos.get(campo) if datos.get(campo) is not None else "").strip()
    es_lista = campo.startswith("id_")      # en la pantalla se elige de una lista
    if not crudo or (es_lista and crudo == "0"):
        error_campo(campo, f"Elija una opción en «{nombre_de(campo)}»" if es_lista
                    else f"Falta llenar «{nombre_de(campo)}»")
    if not re.fullmatch(r"-?[0-9]+", crudo):
        error_campo(campo, f"En «{nombre_de(campo)}» escriba un número sin decimales ni letras")
    valor = int(crudo)
    if minimo is not None and valor < minimo:
        error_campo(campo, f"«{nombre_de(campo)}» no puede ser menor que {minimo}")
    if maximo is not None and valor > maximo:
        error_campo(campo, f"«{nombre_de(campo)}» no puede ser mayor que {maximo}")
    if abs(valor) > 2147483647:             # lo que cabe en INTEGER
        error_campo(campo, f"«{nombre_de(campo)}» es un número demasiado grande. Revise si sobran cifras")
    return valor


def opcion(datos, campo, opciones, por_defecto=None):
    valor = datos.get(campo, por_defecto)
    if valor not in opciones:
        error_campo(campo, f"Elija una de las opciones de «{nombre_de(campo)}»")
    return valor


def fecha(datos, campo, obligatorio=True):
    """Fecha en formato AAAA-MM-DD."""
    from datetime import date as _date
    valor = str(datos.get(campo) or "").strip()
    if not valor:
        if obligatorio:
            error_campo(campo, f"Falta elegir «{nombre_de(campo)}»")
        return None
    try:
        return _date.fromisoformat(str(valor))
    except ValueError:
        error_campo(campo, f"La fecha de «{nombre_de(campo)}» no existe. Elíjala en el calendario")


def a_json(fila):
    """Convierte una fila de la base a JSON: los NUMERIC se envían como texto
    (para no perder centavos, RNF-04) y las fechas como AAAA-MM-DD."""
    from datetime import date as _date, datetime as _datetime
    resultado = {}
    for clave, valor in dict(fila).items():
        if isinstance(valor, Decimal):
            valor = str(valor)
        elif isinstance(valor, (_date, _datetime)):
            valor = valor.isoformat()
        resultado[clave] = valor
    return resultado
