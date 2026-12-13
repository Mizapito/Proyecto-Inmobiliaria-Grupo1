// Menú lateral y barra superior según el rol (RF-02), con el diseño del prototipo de Figma.
// Cada pantalla tiene <div id="menu"></div> y <main class="contenido"> y llama a cargarMenu().
// Las opciones marcadas con "I2" se construyen en el Incremento 2 y se muestran desactivadas.
const OPCIONES = {
  PROPIETARIO: [
    ["inicio.html", "Inicio"], ["inmuebles.html", "Inmuebles"], ["contratos.html", "Contratos"],
    ["inventario.html", "Inventario"], ["inquilinos.html", "Inquilinos"],
    ["administradores.html", "Adm. externos y liquidaciones"], ["ingresos_egresos.html", "Ingresos y egresos"],
    [null, "Reportes"], [null, "Avisos"],
  ],
  CONTADOR: [
    ["inicio.html", "Inicio"], ["inmuebles.html", "Inmuebles"], ["contratos.html", "Contratos"],
    ["inquilinos.html", "Inquilinos"], ["administradores.html", "Administradores externos"],
    ["ingresos_egresos.html", "Ingresos y egresos"], [null, "Facturas y liquidaciones"], [null, "Reportes"],
  ],
  ADMIN: [
    ["inicio.html", "Inicio"], ["usuarios.html", "Usuarios"], ["inmuebles.html", "Inmuebles"],
    ["contratos.html", "Contratos"], ["inventario.html", "Inventario"], ["inquilinos.html", "Inquilinos"],
    ["administradores.html", "Administradores externos"], ["ingresos_egresos.html", "Ingresos y egresos"],
    [null, "Reportes"], [null, "Avisos"],
  ],
};
const NOMBRE_ROL = { ADMIN: "Administrador del sistema", PROPIETARIO: "Propietario", CONTADOR: "Contador o asistente" };

// Pinta el menú. Se llama apenas carga la página con los datos guardados de la sesión
// (sessionStorage), así el menú aparece al instante y no se ve la página «recargarse»
// al cambiar de opción (sesión de validación 10/12/2026, INC-17). Luego se confirma con el servidor.
function pintarMenu(yo) {
  const pagina = location.pathname.split("/").pop() || "inicio.html";
  const enlaces = OPCIONES[yo.rol].map(([url, texto]) => url
    ? `<a href="${url}" class="${pagina === url ? "activo" : ""}">${texto}</a>`
    : `<span class="proximo" title="Se construye en el Incremento 2">${texto} <em>I2</em></span>`).join("");

  document.body.classList.add("con-menu");
  document.getElementById("menu").innerHTML = `
    <aside class="lateral" id="lateral">
      <div class="marca"><strong>Gestión Inmobiliaria</strong></div>
      <div class="rol"><small>Rol</small><span>${NOMBRE_ROL[yo.rol]}</span></div>
      <nav>${enlaces}</nav>
      <button type="button" class="btn-guia" id="btnGuia" aria-haspopup="dialog" onclick="abrirAyuda()"title="Explicación de esta pantalla">¿Ayuda?</button>
      <a href="#" class="salir" onclick="salir(); return false;">Cerrar sesión</a>
    </aside>
    <header class="barra">
      <div><button class="btn-menu" aria-label="Abrir menú" onclick="document.getElementById('lateral').classList.toggle('abierto')">☰</button></div>
      <div class="quien">${seguro(yo.nombres)} ${seguro(yo.apellidos || "")} · <b>${NOMBRE_ROL[yo.rol]}</b></div>
    </header>`;
}

const yoGuardado = (() => { try { return JSON.parse(sessionStorage.getItem("yo")); } catch (e) { return null; } })();
if (yoGuardado && OPCIONES[yoGuardado.rol] && document.getElementById("menu")) pintarMenu(yoGuardado);

async function cargarMenu(rolesPermitidos) {
  const yo = await api("GET", "/auth/yo");
  if (!yo) { sessionStorage.removeItem("yo"); return null; }
  if (rolesPermitidos && !rolesPermitidos.includes(yo.rol)) {
    location.href = "inicio.html";
    return null;
  }
  const texto = JSON.stringify(yo);
  if (texto !== JSON.stringify(yoGuardado)) {   // primera vez o cambió algo: se vuelve a pintar
    sessionStorage.setItem("yo", texto);
    pintarMenu(yo);
  }
  // Barra de pasos del proceso (js/proceso.js), siempre visible
  if (typeof pintarProceso === "function" && !document.querySelector(".proceso")) pintarProceso(yo);
  return yo;
}

async function salir() {
  sessionStorage.removeItem("yo");
  await api("POST", "/auth/logout");
  location.href = "index.html";
}
