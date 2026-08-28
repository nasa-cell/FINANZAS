// Función principal que gestiona las acciones del panel web.
// Recibe el nombre de la acción ('resultados', 'informes', 'modelos' o 'eliminar'),
// llama al endpoint correspondiente y actualiza la interfaz del usuario.
async function ejecutarAccion(accion) {
  const estado = document.getElementById('estado');
  const resultado = document.getElementById('resultado');
  const indicador = document.getElementById('indicador');
  const contador = document.getElementById('contador');
  let timerInterval;
  let elapsedSeconds = 0;

  function startTimer() {
    elapsedSeconds = 0;
    if (contador) contador.textContent = `Tiempo transcurrido: ${elapsedSeconds}s`;
    clearInterval(timerInterval);
    timerInterval = setInterval(() => {
      elapsedSeconds += 1;
      if (contador) contador.textContent = `Tiempo transcurrido: ${elapsedSeconds}s`;
    }, 1000);
  }

  function stopTimer() {
    clearInterval(timerInterval);
    if (contador) contador.textContent = `Tiempo transcurrido: ${Math.max(0, elapsedSeconds)}s`;
  }

  if (indicador) indicador.className = 'indicador-estado procesando';
  if (estado) estado.textContent = 'Procesando...';
  if (resultado) {
    resultado.innerHTML = '<div style="opacity:0.7;">Espere mientras se ejecuta el proceso. Esto puede tomar 20 o 30 segundos según la tarea.</div>';
  }
  startTimer();

  try {
    const response = await fetch(`/${accion}`);
    const text = await response.text();
    let data = {};

    try {
      data = JSON.parse(text);
    } catch (error) {
      data = { mensaje: 'No se recibió respuesta válida del servidor.', detalle: text };
      console.warn('JSON parse error:', error);
    }

    if (response.ok) {
      if (indicador) indicador.className = 'indicador-estado exito';
      const accionTexto =
        accion === 'informes'
          ? 'Informe generado con éxito'
          : accion === 'resultados'
          ? 'Resultados generados con éxito'
          : accion === 'modelos'
          ? 'Modelos generados con éxito'
          : 'Acción completada con éxito';

      if (estado) estado.textContent = accionTexto;

      const ruta = data.ruta ? data.ruta.replace(/\\/g, '/') : '';
      const link = ruta ? `<br><br><strong>📂 Ruta generada:</strong><br><span class="ruta">${ruta}</span>` : '';
      let archivos = '';

      if (data.archivos && data.archivos.length) {
        const prefix = accion === 'resultados' ? '/download_result/' : accion === 'modelos' ? '/download_model/' : '#';
        archivos = `<br><br><strong>📄 Archivos generados:</strong><ul>${data.archivos
          .map((f) => `<li><a href="${prefix}${encodeURIComponent(f)}">${f}</a></li>`)
          .join('')}</ul>`;
      }

      if (resultado) resultado.innerHTML = `<span style="color:#fff;">${data.mensaje || accionTexto}</span>${link}${archivos}`;
    } else {
      if (indicador) indicador.className = 'indicador-estado error';
      if (estado) estado.textContent = 'Error en el proceso';
      const detalle = data.detalle || data.mensaje || 'Error desconocido.';
      if (resultado) resultado.innerHTML = `<strong style="color:#f87171;">⚠️ No se pudo completar la acción.</strong><br>${detalle}`;
    }
  } catch (error) {
    if (indicador) indicador.className = 'indicador-estado error';
    if (estado) estado.textContent = 'Error de conexión';
    if (resultado)
      resultado.innerHTML = `<strong style="color:#f87171;">⚠️ Servidor inalcanzable.</strong><br>Verifique que el servidor Flask esté corriendo en <code>http://127.0.0.1:5000/</code>.<br><br><span style="opacity:0.7">Detalle técnico: ${error}</span>`;
  } finally {
    stopTimer();
  }
}
