// Validación al momento de cada campo (sesión de validación 10/12/2026 y correcciones del 12/12/2026).
// Si el dato está mal, el borde se pone rojo y el aviso aparece ARRIBA del campo, en palabras
// sencillas. Así la persona no espera a «Guardar» para enterarse de qué falta.
// El servidor vuelve a validar todo (la pantalla solo ayuda): nunca se confía solo en el navegador.
//
// Reglas que se ponen en el HTML con atributos:
//   required, type="email", type="number" min/max, minlength, maxlength -> reglas normales de HTML5
//   type="number"                        -> no deja escribir letras (ni la «e»), + ni -
//   data-entero                          -> número sin decimales
//   data-tipo="telefono"                 -> solo números, 9 o 10 dígitos
//   data-tipo="identificacion" data-doc="id_del_select"  -> cédula 10 / RUC 13 (solo números) / pasaporte
//   data-despues-de="id_fecha_inicio"    -> la fecha debe ser posterior a esa otra fecha
//   data-no-futura                       -> la fecha no puede ser después de hoy
//   data-campo="nombre_en_la_api"        -> a qué dato del servidor corresponde, si el id es distinto
(function () {
  const hoyISO = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  const fechaTexto = (iso) => iso ? iso.split("-").reverse().join("/") : "";
  const DOC = {
    CEDULA: { largo: 10, ejemplo: "Ej: 1712345678", solo: "En la cédula solo van números",
              mal: (n) => `La cédula lleva 10 números y aquí hay ${n}` },
    RUC: { largo: 13, ejemplo: "Ej: 1712345678001", solo: "En el RUC solo van números",
           mal: (n) => `El RUC lleva 13 números y aquí hay ${n}` },
    PASAPORTE: { largo: 20, ejemplo: "Ej: AB123456", solo: "En el pasaporte solo van letras y números",
                 mal: () => "El pasaporte lleva de 5 a 20 letras o números" },
  };

  function tipoDocumento(campo) {
    const origen = campo.dataset.doc && document.getElementById(campo.dataset.doc);
    if (!origen) return "CEDULA";
    const v = origen.value;
    return v === "NATURAL" ? "CEDULA" : v === "EMPRESA" ? "RUC" : v;
  }

  // Nombre del campo como se ve en la pantalla: su etiqueta, sin el asterisco
  function nombre(campo) {
    const etiqueta = campo.parentElement.querySelector(":scope > label");
    return etiqueta ? etiqueta.textContent.replace("*", "").trim() : "este campo";
  }

  // Devuelve el mensaje de error del campo, o "" si está bien
  function error(campo) {
    const v = campo.type === "password" ? campo.value : (campo.value || "").trim();
    if (campo.type === "number" && campo.validity.badInput) return "Escriba solo números. Ej: 350.50";
    if (campo.type === "date" && campo.validity.badInput) return "La fecha está incompleta o no existe. Elíjala en el calendario";
    if (campo.required && !v) {
      if (campo.tagName === "SELECT") return `Elija una opción en «${nombre(campo)}»`;
      return campo.type === "date" ? `Falta elegir «${nombre(campo)}»` : `Falta llenar «${nombre(campo)}»`;
    }
    if (!v) return "";
    const tipo = campo.dataset.tipo;
    if (tipo === "telefono" && !/^[0-9]{9,10}$/.test(v))
      return `El teléfono lleva 10 números si es celular o 9 si es fijo, y aquí hay ${v.length}`;
    if (tipo === "identificacion") {
      const doc = tipoDocumento(campo);
      const ok = doc === "CEDULA" ? /^[0-9]{10}$/.test(v) : doc === "RUC" ? /^[0-9]{13}$/.test(v) : /^[A-Za-z0-9]{5,20}$/.test(v);
      if (!ok) return DOC[doc].mal(v.length);
    }
    if (campo.type === "email" && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v))
      return "El correo no está completo. Ej: nombre@gmail.com";
    if (campo.type === "number") {
      const n = Number(v);
      if (campo.min !== "" && n < Number(campo.min))
        return Number(campo.min) > 0 && Number(campo.min) < 1 ? "Escriba un número mayor que 0" : `Escriba ${campo.min} o un número mayor`;
      if (campo.max !== "" && n > Number(campo.max)) return `Escriba ${campo.max} o un número menor`;
      if (campo.dataset.entero !== undefined && !Number.isInteger(n)) return "Escriba un número sin decimales";
    }
    if (campo.type === "date") {
      if (campo.dataset.despuesDe) {
        const inicio = document.getElementById(campo.dataset.despuesDe).value;
        if (inicio && v <= inicio) return `Elija una fecha posterior a la de inicio (${fechaTexto(inicio)})`;
      }
      if (campo.dataset.noFutura !== undefined && v > hoyISO()) return "La fecha no puede ser después de hoy";
    }
    if (campo.minLength > 0 && v.length < campo.minLength) return `Escriba ${campo.minLength} letras o números como mínimo`;
    if (campo.maxLength > 0 && v.length > campo.maxLength) return `Escriba máximo ${campo.maxLength} letras`;
    return "";
  }

  function visible(campo) {
    return !campo.disabled && campo.type !== "hidden" && !campo.closest("[hidden]");
  }

  // Pone (o quita, con mensaje vacío) el aviso justo arriba de un campo
  function pintar(campo, mensaje) {
    let aviso = campo.previousElementSibling;
    if (!aviso || !aviso.classList.contains("aviso-campo")) aviso = null;
    if (mensaje && !aviso) {
      aviso = document.createElement("div");
      aviso.className = "aviso-campo";
      aviso.id = "aviso_" + campo.id;
      aviso.setAttribute("role", "alert");
      campo.insertAdjacentElement("beforebegin", aviso);
    }
    if (aviso && mensaje) aviso.textContent = mensaje;
    else if (aviso) aviso.remove();
    alinear(campo.closest("form"));
    campo.classList.toggle("is-invalid", !!mensaje);
    campo.setAttribute("aria-invalid", mensaje ? "true" : "false");
    if (mensaje) campo.setAttribute("aria-describedby", "aviso_" + campo.id);
    else campo.removeAttribute("aria-describedby");
  }

  // Los campos de una misma línea quedan al mismo nivel aunque uno tenga un aviso arriba:
  // a los demás se les agrega el mismo espacio entre su título y su casilla (12/12/2026).
  // Así los títulos quedan en una línea y las casillas en otra.
  const pendientesAlinear = new Set();
  function alinear(form) {
    if (!form) return;
    if (!pendientesAlinear.size) requestAnimationFrame(() => { pendientesAlinear.forEach(alinearYa); pendientesAlinear.clear(); });
    pendientesAlinear.add(form);
  }
  function alinearYa(form) {
    const cols = [...form.querySelectorAll(".row > [class*='col']")].filter((c) => c.offsetParent);
    form.querySelectorAll("[data-alineado]").forEach((x) => { x.style.marginTop = ""; delete x.dataset.alineado; });
    const lineas = new Map();
    cols.forEach((c) => {
      if (c.querySelector(".row")) return;   // una columna que tiene otra fila adentro se alinea por dentro
      const control = c.querySelector(".input-group, .zona-archivo, input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea");
      if (!control) return;
      const arriba = c.getBoundingClientRect().top;
      const clave = c.parentElement.dataset.fila || (c.parentElement.dataset.fila = Math.random());
      const k = clave + "|" + Math.round(arriba);
      if (!lineas.has(k)) lineas.set(k, []);
      lineas.get(k).push([control, control.getBoundingClientRect().top - arriba]);
    });
    lineas.forEach((grupo) => {
      const max = Math.max(...grupo.map(([, d]) => d));
      grupo.forEach(([control, d]) => {
        if (max - d <= 1) return;
        control.dataset.alineado = "1";
        control.style.marginTop = (max - d) + "px";
      });
    });
  }
  // Se vuelve a alinear cada vez que el formulario cambia de tamaño: aparece o se quita un aviso,
  // se abre la tarjeta o se achica la ventana
  const observador = "ResizeObserver" in window ? new ResizeObserver((lista) => lista.forEach((x) => alinear(x.target))) : null;

  function validarCampo(campo) {
    const m = visible(campo) ? error(campo) : "";
    pintar(campo, m);
    return !m;
  }

  const campos = (form) => [...form.querySelectorAll("input, select, textarea")]
    .filter((c) => !["checkbox", "radio", "file", "submit", "button", "reset"].includes(c.type));

  // Aviso general (errores que no son de un solo campo): va arriba del formulario
  function avisoGeneral(form, mensaje) {
    let caja = form.querySelector(".aviso-form");
    if (!mensaje) { if (caja) caja.remove(); return; }
    if (!caja) {
      caja = document.createElement("div");
      caja.className = "aviso-form alert alert-danger";
      caja.setAttribute("role", "alert");
      (form.querySelector(".modal-body") || form).prepend(caja);
    }
    caja.textContent = mensaje;
    caja.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function irA(campo) {
    campo.focus({ preventScroll: true });
    campo.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  // Valida todo el formulario: pone el aviso arriba de cada campo mal y lleva al primero
  function formValido(form) {
    avisoGeneral(form, "");
    const malos = campos(form).filter((c) => !validarCampo(c));
    if (malos.length) irA(malos[0]);
    return malos.length === 0;
  }

  // Error que respondió el servidor: si dice de qué campo es, el aviso va arriba de ese campo
  function mostrarError(form, err) {
    const c = err.campo && campos(form).find((x) => visible(x) &&
      (x.dataset.campo ? x.dataset.campo === err.campo : x.id === err.campo || x.id.replace(/^[a-z]_/, "") === err.campo));
    if (c) { avisoGeneral(form, ""); pintar(c, err.message); irA(c); }
    else avisoGeneral(form, err.message);
  }

  // Cédula y RUC: solo números. Pasaporte: letras y números. Cambia según el documento elegido.
  function ajustarDocumentos(form) {
    campos(form).filter((c) => c.dataset.tipo === "identificacion").forEach((c) => {
      const doc = DOC[tipoDocumento(c)];
      c.maxLength = doc.largo;
      c.placeholder = doc.ejemplo;
      c.inputMode = doc === DOC.PASAPORTE ? "text" : "numeric";
    });
  }

  // Caracteres que NO se aceptan en el campo, y qué decir si la persona los escribe
  function prohibidos(c) {
    if (c.type === "number")
      return c.dataset.entero !== undefined ? [/[^0-9]/g, "Aquí solo van números, sin letras ni decimales"]
                                            : [/[^0-9.,]/g, "Aquí solo van números, sin letras"];
    if (c.dataset.tipo === "telefono") return [/[^0-9]/g, "En el teléfono solo van números"];
    if (c.dataset.tipo === "identificacion") {
      const t = tipoDocumento(c);
      return [t === "PASAPORTE" ? /[^A-Za-z0-9]/g : /[^0-9]/g, DOC[t].solo];
    }
    return null;
  }

  function limpiar(form) {
    avisoGeneral(form, "");
    campos(form).forEach((c) => pintar(c, ""));
    ajustarDocumentos(form);
  }

  // Si la persona está pulsando un botón, el aviso no debe mover la pantalla antes del clic
  let pulsandoBoton = false;
  document.addEventListener("pointerdown", (e) => { pulsandoBoton = !!e.target.closest("button, a, [onclick]"); }, true);
  document.addEventListener("keydown", () => { pulsandoBoton = false; }, true);

  function preparar(form) {
    if (form.dataset.validacion) return;
    form.dataset.validacion = "1";
    form.noValidate = true;
    if (observador) observador.observe(form);
    campos(form).forEach((c) => {
      if (c.dataset.tipo === "telefono") { c.maxLength = 10; c.inputMode = "numeric"; c.placeholder = "Ej: 0991234567"; }
      if (c.dataset.anioHastaHoy !== undefined) c.max = new Date().getFullYear();
    });
    ajustarDocumentos(form);

    // Antes de que la letra entre al campo: si no se acepta (por ejemplo la «e» en un número), no entra
    form.addEventListener("beforeinput", (e) => {
      const c = e.target, regla = e.data && prohibidos(c);
      if (!regla || !e.data.match(regla[0])) return;
      e.preventDefault();
      const limpio = e.data.replace(regla[0], "");
      // Al pegar un teléfono o una cédula con espacios o guiones quedan solo los caracteres buenos
      if (c.type !== "number" && limpio && e.data.length > 1) {
        const a = c.selectionStart, b = c.selectionEnd;
        const libre = Math.max(c.maxLength - (c.value.length - (b - a)), 0);
        c.setRangeText(limpio.slice(0, libre), a, b, "end");
        validarCampo(c);
      } else pintar(c, regla[1]);
    });
    // Al escribir: si ya estaba en rojo, se revisa enseguida (el aviso se quita apenas se corrige)
    form.addEventListener("input", (e) => {
      const c = e.target, regla = prohibidos(c);
      if (c.type !== "number" && regla && c.value.match(regla[0])) c.value = c.value.replace(regla[0], "");
      if (c.type !== "file" && c.classList.contains("is-invalid")) validarCampo(c);
    });
    form.addEventListener("focusout", (e) => {
      const c = e.target;
      if (!c.matches("input, select, textarea") || ["file", "checkbox", "radio"].includes(c.type)) return;
      if (!pulsandoBoton) validarCampo(c);
    });
    form.addEventListener("change", (e) => {
      const c = e.target;
      if (["checkbox", "radio", "file"].includes(c.type)) return;
      if (!pulsandoBoton) validarCampo(c);
      // si cambia una fecha de inicio o el tipo de documento, se revisan los campos que dependen de él
      form.querySelectorAll(`[data-despues-de="${c.id}"]`).forEach((d) => d.value && validarCampo(d));
      if (c.tagName === "SELECT") {
        ajustarDocumentos(form);
        form.querySelectorAll('[data-tipo="identificacion"]').forEach((d) => d.value && validarCampo(d));
      }
    });
    // Antes de que la pantalla envíe los datos: si algo está mal, no se envía
    form.addEventListener("submit", (e) => {
      if (!formValido(form)) { e.preventDefault(); e.stopImmediatePropagation(); }
    }, true);
    form.addEventListener("reset", () => setTimeout(() => limpiar(form)));
  }

  // Archivo elegido: se revisa el tipo y el tamaño apenas se elige. Devuelve el aviso o "".
  function errorArchivo(input) {
    const f = input.files[0];
    if (!f) return "";
    const tipos = (input.accept || "").split(",").map((t) => t.trim()).filter((t) => t.startsWith("."));
    if (tipos.length && !tipos.some((t) => f.name.toLowerCase().endsWith(t)))
      return `«${f.name}» no sirve aquí. Elija un archivo ${tipos.filter((t) => t !== ".jpeg").map((t) => t.slice(1).toUpperCase()).join(", ")}`;
    return f.size > 10 * 1024 * 1024 ? `«${f.name}» pesa demasiado. El máximo es 10 MB` : "";
  }

  function prepararTodo() { document.querySelectorAll("form").forEach(preparar); }

  window.Validacion = { validarCampo, formValido, limpiar, preparar, prepararTodo, pintar, mostrarError, errorArchivo };
  prepararTodo();
})();
