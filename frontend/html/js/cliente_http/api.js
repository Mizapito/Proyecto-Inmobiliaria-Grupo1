// Cliente HTTP (COMP-F08 · Fetch API): es el enlace de comunicación del frontend con el backend.
// Todas las pantallas llaman a la API REST /api/v1 con estas funciones: arman el JSON, lo envían
// con la cookie de sesión y devuelven la respuesta. Nginx (frontend/nginx/default.conf) pasa
// /api/ al backend Apache + Flask (backend/app/modulos). Ver comunicacion/README.md.
const API = "/api/v1";

// Errores en palabras que entienda cualquier persona (nunca «Error 500» ni «Failed to fetch»)
async function pedir(url, opciones) {
  // Mientras se guarda, el botón queda bloqueado: un doble clic no registra dos veces lo mismo
  const botones = opciones.method === "GET" ? []
    : [...document.querySelectorAll("form button")].filter((b) => b.type === "submit" && !b.disabled);
  botones.forEach((b) => (b.disabled = true));
  try { return await fetch(url, opciones); }
  catch (e) { throw new Error("No hay conexión con el sistema. Revise su internet e intente otra vez"); }
  finally { botones.forEach((b) => (b.disabled = false)); }
}
function errorDe(respuesta, cuerpo) {
  const texto = (cuerpo && cuerpo.error) || (respuesta.status === 413 ? "El archivo pesa demasiado. El máximo es 10 MB"
    : "El sistema no responde en este momento. Espere un minuto e intente otra vez");
  const err = new Error(texto);
  err.campo = cuerpo && cuerpo.campo;   // en qué campo está el problema (si el servidor lo dice)
  return err;
}

async function api(metodo, ruta, datos) {
  const opciones = { method: metodo, credentials: "same-origin", headers: {} };
  if (datos !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(datos);
  }
  const respuesta = await pedir(API + ruta, opciones);
  let cuerpo = null;
  try { cuerpo = await respuesta.json(); } catch (e) { cuerpo = null; }

  // Sin sesión: volver al inicio de sesión (menos en la propia pantalla de login)
  if (respuesta.status === 401 && !location.pathname.endsWith("index.html") && location.pathname !== "/") {
    sessionStorage.removeItem("yo");
    location.href = "index.html";
    return null;
  }
  if (!respuesta.ok) {
    throw errorDe(respuesta, cuerpo);
  }
  return cuerpo;
}

// Envía un formulario con archivos (multipart). "formData" es un objeto FormData.
async function apiArchivo(ruta, formData, metodo = "POST") {
  const respuesta = await pedir(API + ruta, { method: metodo, credentials: "same-origin", body: formData });
  let cuerpo = null;
  try { cuerpo = await respuesta.json(); } catch (e) { cuerpo = null; }
  if (!respuesta.ok) throw errorDe(respuesta, cuerpo);
  return cuerpo;
}

// Íconos de los botones cuadrados (agregar, editar, listo, eliminar, historial). Usan el color del botón.
const _svg = (d) => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2"
  stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${d}</svg>`;
const ICONO = {
  mas: _svg('<path d="M12 5v14M5 12h14"/>'),
  editar: _svg('<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>'),
  listo: _svg('<path d="M5 12.5l4.5 4.5L19 7"/>'),
  borrar: _svg('<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>'),
  historial: _svg('<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>'),
};
// Botón cuadrado con ícono. "titulo" es lo que dice al pasar el mouse y lo que lee un lector de pantalla.
function botonIcono(tipo, titulo, onclick, clase = "") {
  const estilo = { mas: "agregar", listo: "listo", borrar: "borrar" }[tipo] || "";
  return `<button type="button" class="btn-cuadro ${estilo} ${clase}" title="${titulo}" aria-label="${titulo}" onclick="${onclick}">${ICONO[tipo]}</button>`;
}

// Ventana para confirmar antes de eliminar, quitar o desactivar algo (en vez del confirm() del navegador).
// Devuelve true si la persona pulsa «Sí». Con "motivo" pide además un texto y devuelve ese texto
// (o null si pulsa «No»).
function confirmar({ titulo = "¿Está seguro?", texto = "", si = "Sí, eliminar", no = "No", motivo = null } = {}) {
  let modal = document.getElementById("modalConfirmar");
  if (!modal) {
    modal = document.createElement("div");
    modal.className = "modal fade";
    modal.id = "modalConfirmar";
    modal.tabIndex = -1;
    modal.setAttribute("aria-labelledby", "tituloConfirmar");
    modal.innerHTML = `<div class="modal-dialog modal-dialog-centered"><div class="modal-content">
      <div class="modal-header"><h2 class="modal-title fs-5" id="tituloConfirmar"></h2>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Cerrar"></button></div>
      <div class="modal-body"><p id="textoConfirmar" class="mb-0"></p>
        <div id="bloqueMotivo" class="mt-3" hidden><label class="form-label" for="motivoConfirmar" id="etiquetaMotivo"></label>
          <input class="form-control" id="motivoConfirmar" maxlength="255"></div></div>
      <div class="modal-footer"><button type="button" class="btn btn-cancelar" data-bs-dismiss="modal" id="noConfirmar"></button>
        <button type="button" class="btn btn-peligro-lleno" id="siConfirmar"></button></div>
    </div></div>`;
    document.body.appendChild(modal);
  }
  const $m = (id) => document.getElementById(id);
  $m("tituloConfirmar").textContent = titulo;
  $m("textoConfirmar").textContent = texto;
  $m("siConfirmar").textContent = si;
  $m("noConfirmar").textContent = no;
  $m("bloqueMotivo").hidden = !motivo;
  $m("etiquetaMotivo").textContent = motivo || "";
  $m("motivoConfirmar").value = "";
  const ventana = bootstrap.Modal.getOrCreateInstance(modal);
  return new Promise((resolver) => {
    let respuesta = motivo ? null : false;
    const alSi = () => { respuesta = motivo ? $m("motivoConfirmar").value.trim() : true; ventana.hide(); };
    $m("siConfirmar").onclick = alSi;
    $m("motivoConfirmar").onkeydown = (e) => { if (e.key === "Enter") alSi(); };
    modal.addEventListener("hidden.bs.modal", () => resolver(respuesta), { once: true });
    modal.addEventListener("shown.bs.modal", () => (motivo ? $m("motivoConfirmar") : $m("noConfirmar")).focus(), { once: true });
    ventana.show();
  });
}

// Opciones <option> para un <select> a partir de una lista
function opciones(lista, valor, texto) {
  return lista.map((x) => `<option value="${seguro(x[valor])}">${seguro(x[texto])}</option>`).join("");
}

// Muestra un mensaje en un div con id="mensaje"
function mostrarMensaje(texto, tipo = "danger") {
  const div = document.getElementById("mensaje");
  if (!div) return alert(texto);
  div.className = "alert alert-" + tipo;
  div.textContent = texto;
  div.hidden = false;
  if (div.getBoundingClientRect().top < 0) div.scrollIntoView({ behavior: "smooth", block: "center" });
  clearTimeout(div._temporizador);
  div._temporizador = setTimeout(() => (div.hidden = true), tipo === "success" ? 5000 : 8000);
}

// Evita inyectar HTML al pintar datos en tablas
function seguro(texto) {
  const span = document.createElement("span");
  span.textContent = texto === null || texto === undefined ? "" : String(texto);
  return span.innerHTML;
}

// ---------- Ayudas de presentación (diseño del Figma) ----------

// Dinero con formato del prototipo: USD 1.234,50
function usd(valor) {
  const n = Number(valor || 0);
  return "USD " + n.toLocaleString("es-EC", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// Fecha AAAA-MM-DD -> DD/MM/AAAA
function fechaCorta(iso) {
  if (!iso) return "";
  const [a, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${a}`;
}

function chipModalidad(m) {
  return m === "TEMPORAL" ? '<span class="chip chip-temporal">Temporal</span>'
                          : '<span class="chip chip-tradicional">Tradicional</span>';
}

// Muestra u oculta una tarjeta de formulario y la lleva a la vista
function mostrarTarjeta(id, visible = true) {
  const t = document.getElementById(id);
  t.hidden = !visible;
  if (visible) t.scrollIntoView({ behavior: "smooth", block: "start" });
}

// Zona para soltar o elegir un archivo. Devuelve una función que da el archivo elegido.
function zonaArchivo(idZona, idInput, textoInicial) {
  const zona = document.getElementById(idZona);
  const input = document.getElementById(idInput);
  const pintar = () => {
    const mal = Validacion.errorArchivo(input);
    if (mal) input.value = "";
    Validacion.pintar(zona, mal);   // aviso arriba de la zona del archivo
    const f = input.files[0];
    zona.classList.toggle("lista", !!f);
    zona.textContent = f ? `${f.name} · listo para subir` : textoInicial;
  };
  zona.textContent = textoInicial;
  zona.addEventListener("click", () => input.click());
  zona.addEventListener("dragover", (e) => e.preventDefault());
  zona.addEventListener("drop", (e) => { e.preventDefault(); input.files = e.dataTransfer.files; pintar(); });
  input.addEventListener("change", pintar);
  return { archivo: () => input.files[0], limpiar: () => { input.value = ""; pintar(); } };
}
