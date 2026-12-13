// Pasos del proceso y ayuda de cada pantalla (sesión de validación 10/12/2026 · INC-16, ajustes del 12/12/2026).
//
//  - Barra de pasos: SIEMPRE visible arriba de cada pantalla. Dice en qué paso está la persona y la
//    lleva al paso anterior o al siguiente con un clic, sin tener que ir al menú de la izquierda.
//  - Ayuda: el botón «Ayuda» del menú izquierdo abre una ventana con la explicación de la pantalla
//    en la que está la persona, escrita para su rol (propietario, contador o administrador).
const PROCESO = {
  PROPIETARIO: [
    ["inmuebles.html", "Inmuebles", "Registra tu inmueble con su modalidad de renta (tradicional o temporal)."],
    ["inquilinos.html", "Inquilino", "Registra a la persona o empresa que va a arrendar (renta tradicional)."],
    ["contratos.html", "Contrato", "Registra el contrato del inquilino con fechas, renta y garantía, y sube el PDF."],
    ["inventario.html", "Inventario", "Si el inmueble es amoblado, anota sus bienes y su valor."],
    ["ingresos_egresos.html", "Ingresos y egresos", "Registra cada mes la renta que cobras y los gastos con su factura."],
  ],
  CONTADOR: [
    ["inmuebles.html", "Inmuebles", "Revisa los inmuebles de los propietarios que te asignaron."],
    ["inquilinos.html", "Inquilino", "Registra a la persona o empresa que va a arrendar."],
    ["contratos.html", "Contrato", "Registra el contrato con fechas, renta y garantía, y sube el PDF."],
    ["ingresos_egresos.html", "Ingresos y egresos", "Registra cada mes la renta cobrada y los gastos con su factura."],
  ],
  ADMIN: [
    ["usuarios.html", "Usuarios", "Crea las cuentas de propietarios y contadores, y asigna a cada contador sus propietarios."],
    ["inmuebles.html", "Inmuebles", "Registra los inmuebles y elige a su propietario."],
    ["inquilinos.html", "Inquilino", "Registra a la persona o empresa que va a arrendar."],
    ["contratos.html", "Contrato", "Registra el contrato con fechas, renta y garantía, y sube el PDF."],
    ["inventario.html", "Inventario", "Si el inmueble es amoblado, anota sus bienes y su valor."],
    ["ingresos_egresos.html", "Ingresos y egresos", "Registra la renta cobrada y los gastos con su factura."],
  ],
};
// Pantallas fuera del camino principal: a qué paso vuelven
const DESVIO = { "administradores.html": ["contratos.html#temporales", "Asignar el administrador a un inmueble temporal en Contratos"] };

// ---------------------------------------------------------------------------------------------
// Texto de la ayuda. Cada pantalla tiene: para qué sirve, cómo se usa (pasos) y consejos.
// "roles" cambia o agrega lo que es distinto para un rol.
// ---------------------------------------------------------------------------------------------
const BOTONES = `<ul class="ayuda-botones">
  <li><span class="btn-cuadro agregar" aria-hidden="true">${ICONO.mas}</span> <b>Agregar</b>: pasa los datos a la lista.</li>
  <li><span class="btn-cuadro" aria-hidden="true">${ICONO.editar}</span> <b>Editar</b>: sube la fila al formulario para corregirla.</li>
  <li><span class="btn-cuadro listo" aria-hidden="true">${ICONO.listo}</span> <b>Listo</b>: guarda la corrección de esa fila.</li>
  <li><span class="btn-cuadro borrar" aria-hidden="true">${ICONO.borrar}</span> <b>Eliminar</b>: quita la fila (en el inventario, da de baja el bien). Antes de hacerlo, el sistema pregunta «¿Está seguro?».</li>
</ul>`;

const AYUDA = {
  "inicio.html": {
    titulo: "Inicio",
    para: "Es el resumen del mes: cuánto entró, cuánto salió y la utilidad de cada inmueble.",
    pasos: ["Revise los números de arriba: ingresos, egresos y utilidad del mes.",
            "Para empezar a trabajar, use la barra de pasos: va en orden de la 1 a la última.",
            "Pulse «Ver» en un inmueble para ir a su ficha."],
    roles: {
      CONTADOR: { para: "Muestra los propietarios que el administrador le asignó y lo que usted registró este mes.",
                  pasos: ["Revise sus propietarios asignados. Solo ve los datos de ellos.",
                          "Use «Ingresos y egresos» o «Contratos» al lado de cada propietario para ir directo."] },
      ADMIN: { para: "Es el resumen de todo el sistema: usuarios activos, inmuebles y movimiento del mes." },
    },
  },
  "usuarios.html": {
    titulo: "Usuarios",
    para: "Aquí se crean las cuentas de las personas que entran al sistema: propietarios, contadores o asistentes y administradores.",
    pasos: ["Pulse «+ Nuevo usuario» y llene los datos. Los que tienen * son obligatorios.",
            "Elija el rol. El nombre de usuario y la contraseña (mínimo 8) son los que la persona usará para entrar.",
            "Si es un contador o asistente, después de guardar marque los propietarios que va a atender. Sin eso no podrá registrar nada.",
            "«Editar» cambia los datos; «Desactivar» le quita la entrada sin borrar su historial."],
    consejos: ["La etiqueta roja «Sin propietarios» avisa qué contador todavía no tiene a quién atender.",
               "Inquilinos y administradores externos no tienen usuario: se registran en sus propias pantallas."],
  },
  "inmuebles.html": {
    titulo: "Inmuebles",
    para: "Es la lista de inmuebles con su ubicación, precio, modalidad de renta y si es amoblado.",
    pasos: ["Pulse «+ Nuevo inmueble» y llene nombre, ubicación, metros, precio y año.",
            "Elija la modalidad: tradicional (con inquilino) o temporal (con un administrador externo, por ejemplo en Airbnb).",
            "Marque «Amoblado: Sí» si tiene muebles: así podrá registrar su inventario.",
            "«Historial» muestra los cambios de modalidad y permite cambiarla. Nada anterior se borra."],
    roles: {
      CONTADOR: { para: "Muestra los inmuebles de los propietarios que le asignaron. Usted solo los consulta: no los crea ni los cambia.",
                  pasos: ["Busque por nombre o ubicación, o filtre por modalidad.",
                          "Pulse «Historial» para ver cómo cambió la modalidad.",
                          "En los amoblados, «Inventario» muestra sus bienes."] },
      ADMIN: { consejos: ["Al crear un inmueble elija a su propietario.",
                          "En «Historial» puede agregar un copropietario (por ejemplo, un hermano)."] },
    },
  },
  "inquilinos.html": {
    titulo: "Inquilinos",
    para: "Aquí se guarda la ficha de cada persona o empresa que arrienda un inmueble de renta tradicional.",
    pasos: ["Pulse «+ Registrar inquilino».",
            "Elija si es persona natural o empresa, y el documento: cédula (10 números), RUC (13 números) o pasaporte (letras y números).",
            "Llene nombres, apellidos y correo. El teléfono es opcional.",
            "Pulse «Guardar». Luego puede pasar directo a registrar su contrato."],
    consejos: ["Si algo está mal escrito, el aviso en rojo sale justo arriba del campo.",
               "Una empresa no lleva apellidos: en «Nombres» va la razón social."],
    roles: {
      CONTADOR: { consejos: ["Elija para cuál de sus propietarios registra al inquilino.",
                             "Si no tiene propietarios asignados, pida al administrador que le asigne uno.",
                             "Su rol puede registrar y editar inquilinos, pero no eliminarlos."] },
      ADMIN: { consejos: ["Elija para qué propietario registra al inquilino.",
                          "«Eliminar» no borra sus contratos anteriores: solo lo saca de la lista."] },
      PROPIETARIO: { consejos: ["«Eliminar» no borra sus contratos anteriores: solo lo saca de la lista."] },
    },
  },
  "contratos.html": {
    titulo: "Contratos",
    para: "Aquí se registran los contratos: de renta tradicional (con un inquilino) y de renta temporal (con un administrador externo).",
    pasos: ["Pestaña «Renta tradicional»: elija el inmueble y el inquilino. Si el inquilino es nuevo, use «+ Registrar inquilino nuevo aquí».",
            "Elija las fechas de inicio y fin, y los días de aviso antes del vencimiento (15 o 30).",
            "Escriba el valor mensual y la garantía.",
            "Si tiene el contrato firmado en PDF, arrástrelo a la zona punteada (también puede subirlo después).",
            "Pulse «Guardar contrato».",
            "Pestaña «Administradores externos»: igual, pero con la plataforma (Airbnb, Booking u otra) y la comisión entre 20 % y 30 %."],
    consejos: ["Un inmueble no puede tener dos contratos vigentes en las mismas fechas.",
               "La fecha de fin tiene que ser después de la de inicio."],
    roles: {
      CONTADOR: { consejos: ["Puede registrar contratos y subir su PDF, pero no eliminarlos."] },
    },
  },
  "inventario.html": {
    titulo: "Inventario",
    para: "Es la lista de bienes de un inmueble amoblado (muebles, electrodomésticos) con su valor. El sistema suma solo el total.",
    pasos: ["Elija el inmueble amoblado arriba.",
            "En «Agregar bien» escriba la descripción, la cantidad, el estado y el valor de cada uno.",
            "Pulse el botón + para agregarlo.",
            "Para corregir un bien pulse el lápiz; los datos suben al formulario. Escriba el motivo del cambio y pulse el visto para guardar.",
            "El tacho da de baja un bien que ya no está. No se borra: queda en su historial (botón del reloj)."],
    botones: true,
    roles: {
      CONTADOR: { para: "Muestra los bienes de los inmuebles amoblados de sus propietarios. Usted solo los consulta.",
                  pasos: ["Elija el inmueble amoblado arriba.", "Revise los bienes, el valor del inventario y la inversión total.",
                          "El botón del reloj muestra el historial de cambios de cada bien."], botones: false },
    },
  },
  "administradores.html": {
    titulo: "Administradores externos",
    para: "Un administrador externo es quien maneja un inmueble de renta temporal (por ejemplo en Airbnb) a cambio de una comisión.",
    pasos: ["Pulse «+ Registrar administrador externo» y llene su ficha (persona o empresa).",
            "Para que atienda un inmueble, pulse «+ Nueva asignación»: le lleva a Contratos, pestaña de administradores externos.",
            "Arriba verá las asignaciones vigentes con su plataforma, comisión y fechas."],
    consejos: ["El informe mensual, la comisión y la factura del administrador llegan en el Incremento 2."],
  },
  "ingresos_egresos.html": {
    titulo: "Ingresos y egresos",
    para: "Aquí se anota el dinero que entra (renta y garantía) y el que sale (agua, luz, alícuota, mantenimiento...).",
    pasos: ["Si quiere ver un solo inmueble, elíjalo en el filtro de arriba.",
            "Ingresos: pulse «+ Registrar ingreso», elija el contrato y el concepto (renta del mes o garantía). El monto se llena solo con el del contrato.",
            "Egresos: llene inmueble, categoría, fecha y monto. La factura y el comprobante (PDF o foto) son opcionales.",
            "Pulse el botón + (o Enter) para pasarlo a la lista. Puede agregar varios egresos seguidos.",
            "Si se equivocó, pulse el lápiz de esa fila, corrija arriba y pulse el visto. El tacho la quita.",
            "Al final pulse «Guardar egresos» una sola vez: se guardan todos juntos."],
    botones: true,
    consejos: ["El sistema dice quién asume cada gasto: el mantenimiento siempre el propietario; los servicios en renta temporal el propietario y en tradicional el inquilino.",
               "La fecha no puede ser después de hoy."],
  },
};

function textoAyuda(pagina, rol) {
  const base = AYUDA[pagina];
  if (!base) return null;
  const r = (base.roles && base.roles[rol]) || {};
  const a = { ...base, ...r };
  const lista = (items, ordenada) => items && items.length
    ? `<${ordenada ? "ol" : "ul"}>${items.map((x) => `<li>${x}</li>`).join("")}</${ordenada ? "ol" : "ul"}>` : "";
  return { titulo: a.titulo, html: `
    <p><b>¿Para qué sirve?</b> ${a.para}</p>
    <h3 class="ayuda-sub">¿Cómo se usa?</h3>${lista(a.pasos, true)}
    ${a.botones ? `<h3 class="ayuda-sub">Botones</h3>${BOTONES}` : ""}
    ${a.consejos && a.consejos.length ? `<h3 class="ayuda-sub">Tenga en cuenta</h3>${lista(a.consejos)}` : ""}
    <p class="text-secondary small mb-0">Si algo está mal escrito, el aviso en rojo aparece arriba del campo que hay que corregir.</p>` };
}

// Ventana de ayuda de la pantalla actual (botón «Ayuda» del menú izquierdo)
function abrirAyuda() {
  const yo = window._yoProceso || yoGuardado;
  const pagina = location.pathname.split("/").pop() || "inicio.html";
  const t = textoAyuda(pagina, yo && yo.rol) || { titulo: "Ayuda", html: "<p>Use el menú de la izquierda para elegir qué hacer.</p>" };
  let modal = document.getElementById("modalAyuda");
  if (!modal) {
    modal = document.createElement("div");
    modal.className = "modal fade";
    modal.id = "modalAyuda";
    modal.tabIndex = -1;
    modal.setAttribute("aria-labelledby", "tituloAyuda");
    modal.innerHTML = `<div class="modal-dialog modal-lg modal-dialog-scrollable"><div class="modal-content">
      <div class="modal-header"><h2 class="modal-title fs-5" id="tituloAyuda"></h2>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Cerrar"></button></div>
      <div class="modal-body ayuda" id="cuerpoAyuda"></div>
      <div class="modal-footer"><button type="button" class="btn btn-inmo" data-bs-dismiss="modal">Entendido</button></div>
    </div></div>`;
    document.body.appendChild(modal);
  }
  document.getElementById("tituloAyuda").textContent = "Ayuda · " + t.titulo;
  document.getElementById("cuerpoAyuda").innerHTML = t.html;
  document.getElementById("lateral").classList.remove("abierto");   // en el celular se cierra el menú
  bootstrap.Modal.getOrCreateInstance(modal).show();
}

// Barra de pasos: siempre visible, para ir al paso anterior o al siguiente sin usar el menú
function pintarProceso(yo) {
  if (!yo || !PROCESO[yo.rol]) return;
  window._yoProceso = yo;
  const pasos = PROCESO[yo.rol];
  const pagina = location.pathname.split("/").pop() || "inicio.html";
  const titulo = document.querySelector("main .subtitulo") || document.querySelector("main h1");
  if (!titulo) return;
  const barra = document.createElement("section");
  barra.className = "proceso";

  const i = pasos.findIndex(([url]) => url === pagina);
  const chips = `<nav class="proceso-chips" aria-label="Pasos del proceso">${pasos.map(([url, nombre], n) =>
    `<a href="${url}" class="${n === i ? "actual" : n < i ? "hecho" : ""}" title="${seguro(pasos[n][2])}"
        ${n === i ? 'aria-current="step"' : ""}>${n + 1} · ${nombre}</a>`).join("")}</nav>`;

  if (pagina === "inicio.html") {
    barra.innerHTML = `${chips}
      <div class="proceso-ayuda"><b>¿Por dónde empiezo?</b> Siga los pasos en orden; puede entrar a cualquiera con un clic.</div>
      <div><a class="btn btn-inmo btn-sm" href="${pasos[0][0]}">Empezar el proceso: ${pasos[0][1]} →</a></div>`;
  } else if (i >= 0) {
    const sig = pasos[i + 1], ant = pasos[i - 1];
    barra.innerHTML = `${chips}
      <div class="proceso-ayuda"><b>Paso ${i + 1} de ${pasos.length}:</b> ${pasos[i][2]}</div>
      <div class="d-flex flex-wrap gap-2">
        ${ant ? `<a class="btn btn-borde" href="${ant[0]}">← Volver a ${ant[1]}</a>` : ""}
        ${sig ? `<a class="btn btn-inmo btn-sm" href="${sig[0]}">Seguir con el proceso: ${sig[1]} →</a>`
              : `<a class="btn btn-inmo btn-sm" href="inicio.html">Proceso completo · ver el resumen en Inicio</a>`}
      </div>`;
  } else if (DESVIO[pagina]) {
    const [url, texto] = DESVIO[pagina];
    barra.innerHTML = `${chips}
      <div class="proceso-ayuda"><b>Renta temporal:</b> registre aquí al administrador externo y luego asígnelo a un inmueble.</div>
      <div><a class="btn btn-inmo btn-sm" href="${url}">${texto} →</a></div>`;
  } else {   // pantalla que no es un paso para este rol: se muestran los pasos
    barra.innerHTML = `${chips}
      <div class="proceso-ayuda">Esta pantalla es de consulta. Elija un paso para seguir con el proceso.</div>`;
  }
  titulo.insertAdjacentElement("afterend", barra);
}

// Se pinta apenas carga la página con la sesión guardada, sin esperar al servidor
if (typeof yoGuardado !== "undefined" && yoGuardado && document.getElementById("menu")) pintarProceso(yoGuardado);
