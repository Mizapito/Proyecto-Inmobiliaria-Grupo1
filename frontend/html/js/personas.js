// Pantalla compartida de personas externas: inquilinos (RF-06) y administradores externos (RF-14).
// La página define antes: const RUTA = "/inquilinos" o "/administradores-externos" y const NOMBRE.
let yo = null;
let lista = [];
const CAMPOS_P = ["tipo_persona", "tipo_identificacion", "identificacion", "nombres", "apellidos", "correo", "telefono", "direccion"];

async function cargar() {
  lista = await api("GET", RUTA);
  const puedeEliminar = yo.rol !== "CONTADOR";
  document.getElementById("tabla").innerHTML = lista.map((p) => `
    <tr>
      <td>${seguro(p.nombre_completo)}</td>
      <td>${p.tipo_persona === "EMPRESA" ? '<span class="chip chip-azul">Empresa · RUC</span>' : '<span class="chip chip-teal">Persona · ' + (p.tipo_identificacion === "PASAPORTE" ? "pasaporte" : "cédula") + "</span>"}</td>
      <td>${seguro(p.identificacion)}</td>
      <td>${seguro(p.correo)}</td>
      <td>${seguro(p.telefono)}</td>
      ${yo.rol !== "PROPIETARIO" ? `<td>${seguro(p.propietario)}</td>` : ""}
      <td class="acciones">
        <button class="btn btn-borde" onclick="abrir(${p.id})">Editar</button>
        ${puedeEliminar ? botonIcono("borrar", "Eliminar este registro", `eliminar(${p.id})`) : ""}
      </td>
    </tr>`).join("") || `<tr><td colspan="7" class="text-secondary">Todavía no hay registros</td></tr>`;

  // Solo en la pantalla de administradores externos: asignaciones (contratos temporales, RF-15)
  const tablaAsig = document.getElementById("tablaAsignaciones");
  if (tablaAsig) {
    const asig = (await api("GET", "/contratos/temporales")).filter((c) => c.estado === "VIGENTE");
    tablaAsig.innerHTML = asig.map((c) => `
      <tr><td>${seguro(c.inmueble)}</td><td>${seguro(c.administrador)}</td><td><span class="chip chip-ambar">${seguro(c.plataforma)}</span></td>
      <td>${Number(c.porcentaje_comision)} %</td><td>${fechaCorta(c.fecha_inicio)} – ${fechaCorta(c.fecha_fin)}</td>
      <td class="acciones">${c.tiene_pdf ? `<a class="btn btn-borde" href="${API}/contratos/temporales/${c.id}/pdf">Ver contrato</a>` : '<a class="btn btn-borde" href="contratos.html#temporales">Subir contrato</a>'}</td></tr>`).join("")
      || '<tr><td colspan="6" class="text-secondary">Todavía no hay asignaciones vigentes</td></tr>';
  }
}

// Después de registrar: botón para seguir con el proceso (sesión de validación 10/12/2026, INC-16).
// Un inquilino se registra para hacerle un contrato; un administrador externo, para asignarle un inmueble.
function guiaSiguiente(idNuevo, datos) {
  const g = document.getElementById("guia");
  if (!g) return;
  const nombre = seguro(`${datos.nombres} ${datos.apellidos || ""}`.trim());
  const destino = RUTA === "/inquilinos"
    ? [`contratos.html?inquilino=${idNuevo}`, "Registrar su contrato →"]
    : ["contratos.html#temporales", "Asignarle un inmueble →"];
  g.innerHTML = `<div><b>${nombre}</b> quedó registrado. ¿Sigue con el proceso?</div>
    <div class="d-flex gap-2"><a class="btn btn-inmo btn-sm" href="${destino[0]}">${destino[1]}</a>
    <button type="button" class="btn btn-borde" onclick="this.closest('.guia').hidden = true">Quedarme aquí</button></div>`;
  g.hidden = false;
  g.scrollIntoView({ behavior: "smooth", block: "center" });
}

function ajustarTipo() {
  const empresa = document.getElementById("tipo_persona").value === "EMPRESA";
  document.getElementById("bloqueApellidos").hidden = empresa;
  document.getElementById("etiquetaNombres").textContent = empresa ? "Razón social *" : "Nombres *";
  const ti = document.getElementById("tipo_identificacion");
  if (empresa) ti.value = "RUC";
  else if (ti.value === "RUC") ti.value = "CEDULA";
}

function abrir(id) {
  const p = lista.find((x) => x.id === id);
  document.getElementById("formPersona").reset();
  document.getElementById("idPersona").value = p ? p.id : "";
  document.getElementById("tituloForm").textContent = p ? `Editar ${NOMBRE} · ${p.nombre_completo}` : `Registrar ${NOMBRE}`;
  document.getElementById("bloqueDueno").hidden = !!p || yo.rol === "PROPIETARIO";
  if (p) CAMPOS_P.forEach((c) => (document.getElementById(c).value = p[c] || ""));
  ajustarTipo();
  Validacion.limpiar(document.getElementById("formPersona"));
  mostrarTarjeta("tarjetaForm");
}

async function eliminar(id) {
  if (!await confirmar({ titulo: "¿Eliminar este registro?", texto: "Sale de la lista. Sus contratos anteriores se conservan." })) return;
  try {
    const r = await api("DELETE", `${RUTA}/${id}`);
    mostrarMensaje(r.mensaje, "success");
    cargar();
  } catch (err) { mostrarMensaje(err.message); }
}

document.getElementById("tipo_persona").addEventListener("change", ajustarTipo);
document.getElementById("formPersona").addEventListener("submit", async (e) => {
  e.preventDefault();
  const datos = {};
  CAMPOS_P.forEach((c) => (datos[c] = document.getElementById(c).value));
  const id = document.getElementById("idPersona").value;
  try {
    let nuevo = null;
    if (id) await api("PUT", `${RUTA}/${id}`, datos);
    else {
      if (yo.rol !== "PROPIETARIO") datos.id_propietario = Number(document.getElementById("id_propietario").value);
      nuevo = await api("POST", RUTA, datos);
    }
    mostrarTarjeta("tarjetaForm", false);
    mostrarMensaje("Datos guardados", "success");
    if (nuevo) guiaSiguiente(nuevo.id, datos);
    cargar();
  } catch (err) { Validacion.mostrarError(e.target, err); }
});

(async () => {
  yo = await cargarMenu();
  if (!yo) return;
  if (yo.rol !== "PROPIETARIO") {
    document.getElementById("colPropietario").hidden = false;
    const propietarios = await api("GET", "/propietarios");
    document.getElementById("id_propietario").innerHTML = opciones(propietarios, "id", "nombre");
    // Sin propietarios no hay a quién registrarle el inquilino: se explica qué hacer
    if (!propietarios.length) {
      document.querySelectorAll('[onclick="abrir()"]').forEach((b) => (b.disabled = true));
      const aviso = document.createElement("div");
      aviso.className = "alert alert-warning";
      aviso.textContent = yo.rol === "CONTADOR"
        ? `Para registrar un ${NOMBRE} primero necesita tener un propietario asignado. Pida al administrador del sistema que le asigne uno en Usuarios, con el botón «Propietarios».`
        : `Para registrar un ${NOMBRE} primero cree la cuenta de un propietario en Usuarios.`;
      document.getElementById("mensaje").insertAdjacentElement("beforebegin", aviso);
    }
  }
  cargar();
})();
