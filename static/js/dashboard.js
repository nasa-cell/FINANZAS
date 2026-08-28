/**
 * Lógica principal del Dashboard
 * Gestiona las interacciones, procesos y actualización de datos
 */

let timerInterval = null;
let elapsedSeconds = 0;

/**
 * Cambia de sección en el dashboard
 */
function cambiarSección(sección) {
    // Ocultar todas las secciones
    document.querySelectorAll('.section').forEach(s => {
        s.classList.remove('active');
    });

    // Mostrar la sección seleccionada
    const seccionElemento = document.getElementById(`${sección}-section`);
    if (seccionElemento) {
        seccionElemento.classList.add('active');
    }

    // Actualizar botones de navegación
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.classList.remove('active');
    });

    event.target.closest('.nav-btn')?.classList.add('active');

    // Cargar datos específicos de la sección
    if (sección === 'gráficos') {
        cargarGráficos();
    } else if (sección === 'métricas') {
        cargarMétricas();
    }
}

/**
 * Ejecuta un proceso (resultados, informes, modelos, etc.)
 */
async function ejecutarProceso(proceso) {
    const estado = document.getElementById('processStatus');
    const log = document.getElementById('processLog');
    const indicador = document.getElementById('processIndicator');
    const progressBar = document.getElementById('progressBar');
    const statEstado = document.getElementById('stat-estado');
    const statTiempo = document.getElementById('stat-tiempo');

    // Limpiar estado anterior
    log.innerHTML = '';
    elapsedSeconds = 0;

    // Actualizar indicador
    indicador.className = 'indicator processing';
    if (estado) estado.textContent = `⏳ Procesando ${proceso}...`;
    if (statEstado) statEstado.textContent = 'Procesando';

    // Mostrar progress bar
    if (progressBar) progressBar.style.display = 'block';

    // Iniciar timer
    iniciarTimer();

    try {
        // Agregar log inicial
        agregarLog(`Iniciando proceso: ${proceso}`, 'info');

        // Hacer la solicitud: el servidor arranca el proceso en segundo plano y responde
        // de inmediato con status "processing" (evita que hostings como Render corten la
        // conexión si el proceso real tarda más que su límite de tiempo por request).
        const response = await fetch(`/${proceso}`);
        let data = await response.json();

        if (data.status === 'processing') {
            agregarLog(data.mensaje || '⏳ Proceso en curso...', 'info');
            data = await esperarProceso(proceso);
        }

        // Detener timer
        detenerTimer();

        if (response.ok && data.status !== 'error') {
            indicador.className = 'indicator success';
            if (estado) estado.textContent = '✅ Proceso completado';
            if (statEstado) statEstado.textContent = 'Completado';

            agregarLog(`✅ ${proceso} generado exitosamente`, 'success');

            // Mostrar mensajes y rutas
            if (data.mensaje) {
                agregarLog(data.mensaje, 'success');
            }

            if (data.ruta) {
                agregarLog(`📁 Ruta: ${data.ruta}`, 'info');
            }

            // Manejar archivos según el proceso
            if (proceso === 'informes') {
                mostrarBotonVerPDF(data);
            }
            if (proceso === 'generar_reportes_pdf') {
                mostrarBotonVerReportesPDF(data);
            }

            // Listar archivos generados
            if (data.archivos && data.archivos.length > 0) {
                agregarLog(`📄 Archivos generados:`, 'success');
                data.archivos.forEach(archivo => {
                    agregarLog(`  • ${archivo}`, 'info');
                });
            }

            mostrarToast(`✅ ${proceso} completado exitosamente`, 'success');

            // Actualizar estadísticas
            actualizarEstadísticas(proceso);

            // Tras entrenar modelos, refrescar las métricas con los resultados más recientes
            if (proceso === 'modelos') {
                await cargarMétricas();
            }

            if (proceso === 'resultados') {
                await cargarGráficos();
            }
        } else {
            indicador.className = 'indicator error';
            if (estado) estado.textContent = '❌ Error en el proceso';
            if (statEstado) statEstado.textContent = 'Error';

            const detalle = data.detalle || 'Error desconocido';
            agregarLog(`❌ Error: ${detalle}`, 'error');
            mostrarToast(`Error: ${detalle}`, 'error');
        }
    } catch (error) {
        detenerTimer();
        indicador.className = 'indicator error';
        if (estado) estado.textContent = '❌ Error de conexión';
        if (statEstado) statEstado.textContent = 'Error';

        agregarLog(`❌ Error de conexión: ${error.message}`, 'error');
        mostrarToast('Error de conexión con el servidor', 'error');
    } finally {
        if (progressBar) progressBar.style.display = 'none';
    }
}

/**
 * Consulta por polling el avance de un proceso lanzado en segundo plano
 * (ver /api/estado_proceso/<nombre> en el servidor) hasta que termine o falle.
 */
async function esperarProceso(proceso) {
    while (true) {
        await new Promise(resolve => setTimeout(resolve, 3000));
        const response = await fetch(`/api/estado_proceso/${proceso}`);
        const data = await response.json();
        if (data.status !== 'processing') return data;
    }
}

/**
 * Agrega una línea al log de procesos
 */
function agregarLog(mensaje, tipo = 'info') {
    const log = document.getElementById('processLog');
    if (!log) return;

    const línea = document.createElement('div');
    línea.className = `log-line ${tipo}`;
    línea.textContent = `[${formatearDuracion(elapsedSeconds)}] ${mensaje}`;

    log.appendChild(línea);
    log.scrollTop = log.scrollHeight;
}

/**
 * Inicia el contador de tiempo
 */
function iniciarTimer() {
    elapsedSeconds = 0;
    if (timerInterval) clearInterval(timerInterval);

    timerInterval = setInterval(() => {
        elapsedSeconds += 1;
        const statTiempo = document.getElementById('stat-tiempo');
        if (statTiempo) {
            statTiempo.textContent = formatearDuracion(elapsedSeconds);
        }
    }, 1000);
}

/**
 * Detiene el contador de tiempo
 */
function detenerTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

/**
 * Muestra botón para ver PDF
 */
function mostrarBotonVerPDF(data) {
    const log = document.getElementById('processLog');
    if (!log || !data.existe) return;

    const button = document.createElement('button');
    button.className = 'btn-primary';
    button.style.marginTop = '10px';
    button.innerHTML = '📄 Ver Informe PDF';
    button.onclick = () => abrirPDF();

    log.appendChild(button);
}

/**
 * Abre el modal con el PDF. Comprueba primero que el informe exista para no
 * abrir el visor con un error crudo cuando todavía no se ha generado.
 */
async function abrirPDF() {
    const modal = document.getElementById('pdfModal');
    const viewer = document.getElementById('pdfViewer');
    if (!modal || !viewer) return;

    try {
        const check = await fetch('/ver_pdf', { method: 'HEAD' });
        if (!check.ok) {
            mostrarToast('⚠️ Todavía no se ha generado el informe. Usa "Generar Informe" primero.', 'warning');
            return;
        }
    } catch (e) {
        mostrarToast('⚠️ No se pudo comprobar el informe. Intenta generarlo de nuevo.', 'warning');
        return;
    }

    // El parámetro evita que el navegador muestre una versión cacheada
    // de un informe generado previamente.
    viewer.src = `/ver_pdf?t=${Date.now()}`;
    modal.classList.add('active');
}

/**
 * Cierra el modal del PDF
 */
function cerrarModal() {
    const modal = document.getElementById('pdfModal');
    if (modal) {
        modal.classList.remove('active');
        document.getElementById('pdfViewer').src = '';
    }
}

/**
 * Muestra botón para ver el PDF de Reportes Financieros (10-K)
 */
function mostrarBotonVerReportesPDF(data) {
    const log = document.getElementById('processLog');
    if (!log || !data.existe) return;

    const button = document.createElement('button');
    button.className = 'btn-primary';
    button.style.marginTop = '10px';
    button.innerHTML = '📄 Ver PDF de Reportes Financieros';
    button.onclick = () => abrirReportesPDF();

    log.appendChild(button);
}

/**
 * Abre el modal con el PDF de Reportes Financieros (10-K), reutilizando el mismo
 * modal/visor que el informe técnico principal.
 */
async function abrirReportesPDF() {
    const modal = document.getElementById('pdfModal');
    const viewer = document.getElementById('pdfViewer');
    if (!modal || !viewer) return;

    try {
        const check = await fetch('/ver_reportes_pdf', { method: 'HEAD' });
        if (!check.ok) {
            mostrarToast('⚠️ Todavía no se ha generado el PDF de reportes financieros. Usa "Generar PDF de Reportes Financieros" primero.', 'warning');
            return;
        }
    } catch (e) {
        mostrarToast('⚠️ No se pudo comprobar el PDF de reportes financieros.', 'warning');
        return;
    }

    viewer.src = `/ver_reportes_pdf?t=${Date.now()}`;
    modal.classList.add('active');
}

/**
 * Genera el PDF de Reportes Financieros a partir de los datos ya extraídos
 * (requiere haber ejecutado "Entrenar Modelos" al menos una vez antes).
 */
function generarReportesPDF() {
    ejecutarProceso('generar_reportes_pdf');
}

/**
 * Carga y muestra los gráficos generados
 */
async function cargarGráficos() {
    const grid = document.getElementById('gráficosGrid');
    if (!grid) return;

    grid.innerHTML = '<div class="loading-placeholder"><div class="spinner"></div><p>Cargando gráficos...</p></div>';

    try {
        const response = await fetch('/api/gráficos');
        const data = await response.json();

        const contador = document.getElementById('gráficosContador');

        if (response.ok && data.gráficos && data.gráficos.length > 0) {
            grid.innerHTML = '';

            if (contador) {
                contador.textContent = `${data.total ?? data.gráficos.length} gráficos disponibles`;
            }

            data.gráficos.forEach(gráfico => {
                const card = document.createElement('div');
                card.className = 'gráfico-card';
                card.innerHTML = `
                    <h3>${gráfico.nombre}</h3>
                    <img src="${gráfico.url}" alt="${gráfico.nombre}">
                    <p style="font-size: 0.875rem; color: var(--color-text-secondary); margin-top: 10px;">
                        ${gráfico.descripción || 'Gráfico del análisis financiero'}
                    </p>
                `;
                const imagen = card.querySelector('img');
                let intentos = 0;
                imagen.addEventListener('error', () => {
                    // Antes de rendirse, se reintenta un par de veces: si la imagen se pidió
                    // justo cuando el archivo todavía se estaba escribiendo en disco, un
                    // reintento breve suele resolverlo sin mostrar un error falso.
                    if (intentos < 2) {
                        intentos += 1;
                        setTimeout(() => {
                            const separador = imagen.src.includes('?') ? '&' : '?';
                            imagen.src = `${gráfico.url}${separador}retry=${intentos}-${Date.now()}`;
                        }, 600 * intentos);
                        return;
                    }
                    imagen.replaceWith(Object.assign(document.createElement('p'), {
                        textContent: '❌ Error al cargar imagen'
                    }));
                });
                grid.appendChild(card);
            });
        } else {
            if (contador) contador.textContent = '';
            grid.innerHTML = `
                <div class="loading-placeholder">
                    <p>📭 No hay gráficos disponibles</p>
                    <p style="font-size: 0.875rem;">Ejecuta el análisis para generar gráficos</p>
                </div>
            `;
        }
    } catch (error) {
        grid.innerHTML = `
            <div class="loading-placeholder">
                <p>❌ Error al cargar gráficos: ${error.message}</p>
            </div>
        `;
    }
}

/**
 * Carga las métricas del análisis
 */
async function cargarMétricas() {
    try {
        const response = await fetch('/api/métricas');
        const data = await response.json();

        console.log('📊 Datos recibidos de /api/métricas:', data);

        if (response.ok) {
            // Cargar ML
            const mlElement = document.getElementById('métricasML');
            if (mlElement) {
                if (data.ml && Object.keys(data.ml).length > 0) {
                    mlElement.innerHTML = formatearMétricas(data.ml);
                } else {
                    mlElement.innerHTML = '<p style="color: var(--color-text-secondary);">📭 Sin datos disponibles</p>';
                }
            }
            
            // Cargar DL
            const dlElement = document.getElementById('métricasDL');
            if (dlElement) {
                if (data.dl && Object.keys(data.dl).length > 0) {
                    dlElement.innerHTML = formatearMétricas(data.dl);
                } else {
                    dlElement.innerHTML = '<p style="color: var(--color-text-secondary);">📭 Sin datos disponibles</p>';
                }
            }
            
            // Cargar NLP
            const nlpElement = document.getElementById('métricasNLP');
            if (nlpElement) {
                if (data.nlp && Object.keys(data.nlp).length > 0) {
                    nlpElement.innerHTML = formatearMétricas(data.nlp);
                } else {
                    nlpElement.innerHTML = '<p style="color: var(--color-text-secondary);">📭 Sin datos disponibles</p>';
                }
            }

            // Cargar Reportes Financieros (10-K de SEC EDGAR)
            const reportesElement = document.getElementById('métricasReportes');
            if (reportesElement) {
                if (data.reportes && Object.keys(data.reportes).length > 0) {
                    reportesElement.innerHTML = formatearReportesFinancieros(data.reportes);
                } else {
                    reportesElement.innerHTML = '<p style="color: var(--color-text-secondary);">📭 Sin datos disponibles</p>';
                }
            }

            // Cuenta cuántos de los tres modelos (Scikit-Learn, TensorFlow, PyTorch)
            // tienen métricas guardadas, para la tarjeta "Modelos Entrenados".
            const statModelos = document.getElementById('stat-modelos');
            if (statModelos) {
                const dlClaves = data.dl ? Object.keys(data.dl) : [];
                let modelosEntrenados = 0;
                if (data.ml && Object.keys(data.ml).length > 0) modelosEntrenados += 1;
                if (dlClaves.some(clave => clave.startsWith('tensorflow_'))) modelosEntrenados += 1;
                if (dlClaves.some(clave => clave.startsWith('pytorch_'))) modelosEntrenados += 1;
                statModelos.textContent = modelosEntrenados;
            }
        } else {
            console.error('❌ Error en respuesta:', data);
            document.getElementById('métricasML').innerHTML = '<p style="color: red;">❌ Error al cargar datos</p>';
            document.getElementById('métricasDL').innerHTML = '<p style="color: red;">❌ Error al cargar datos</p>';
            document.getElementById('métricasNLP').innerHTML = '<p style="color: red;">❌ Error al cargar datos</p>';
        }
    } catch (error) {
        console.error('❌ Error cargando métricas:', error);
        document.getElementById('métricasML').innerHTML = '<p style="color: red;">❌ Error: ' + error.message + '</p>';
        document.getElementById('métricasDL').innerHTML = '<p style="color: red;">❌ Error: ' + error.message + '</p>';
        document.getElementById('métricasNLP').innerHTML = '<p style="color: red;">❌ Error: ' + error.message + '</p>';
    }
}

/**
 * Botón "Actualizar Métricas": entrena los modelos (ML + DL + PyTorch + NLP)
 * y, al terminar, refresca las tarjetas de métricas con los resultados más recientes.
 */
async function actualizarMétricas() {
    const btn = document.getElementById('btnActualizarMétricas');

    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<span>⏳</span><span>Entrenando...</span>';
    }

    try {
        await ejecutarProceso('modelos');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<span>🔄</span><span>Actualizar Métricas</span>';
        }
    }
}

/**
 * Formatea las métricas para mostrar
 */
function formatearMétricas(métricas) {
    if (!métricas || typeof métricas !== 'object') {
        return '<p>Sin datos disponibles</p>';
    }

    let html = '';
    for (const [clave, valor] of Object.entries(métricas)) {
        const label = clave.replace(/_/g, ' ').toUpperCase();
        const valorFormateado = typeof valor === 'number' ? formatearNumero(valor) : valor;
        html += `
            <div class="métrica-row">
                <span class="métrica-label">${label}</span>
                <span class="métrica-valor">${valorFormateado}</span>
            </div>
        `;
    }
    return html || '<p>Sin datos disponibles</p>';
}

// Orden de lectura preferido para las categorías: Flask reordena las claves del JSON
// alfabéticamente, así que no se puede confiar en Object.values() para elegir la oración
// de resumen; "ingresos" es la categoría más informativa como primera línea.
const ORDEN_CATEGORÍAS_REPORTES = ['ingresos', 'riesgos', 'crecimiento', 'rentabilidad'];

/**
 * Formatea, por empresa, las oraciones relevantes extraídas de su 10-K más reciente
 */
function formatearReportesFinancieros(reportes) {
    let html = '';

    for (const [ticker, datos] of Object.entries(reportes)) {
        if (datos.error) {
            html += `
                <div class="métrica-row">
                    <span class="métrica-label">${ticker}</span>
                    <span class="métrica-valor" style="color: var(--color-error, #ef4444);">${datos.error}</span>
                </div>
            `;
            continue;
        }

        // Cada oración puede venir como string simple (recién generada por el pipeline, solo
        // en inglés) o como objeto {original, traduccion} (traducidas manualmente). Se soportan
        // ambos formatos para que una nueva ejecución del pipeline no rompa esta vista.
        const textoPrincipal = o => (typeof o === 'string' ? o : (o.traduccion || o.original));
        const textoOriginal = o => (typeof o === 'string' ? null : o.original);

        const categorias = datos.oraciones_relevantes || {};
        const categoriasOrdenadas = ORDEN_CATEGORÍAS_REPORTES.filter(c => c in categorias);
        const primeraOración = categoriasOrdenadas
            .flatMap(c => categorias[c])
            .map(textoPrincipal)
            .find(o => o) || 'Sin oraciones relevantes encontradas.';

        html += `
            <details style="margin-bottom: 10px;">
                <summary style="cursor: pointer; font-weight: 600;">${ticker} — ${primeraOración.slice(0, 90)}${primeraOración.length > 90 ? '…' : ''}</summary>
                <div style="padding: 8px 0 8px 16px; font-size: 0.85rem; color: var(--color-text-secondary);">
                    ${categoriasOrdenadas.map(categoria => [categoria, categorias[categoria]]).map(([categoria, oraciones]) => `
                        <p style="margin: 6px 0 2px; font-weight: 600; text-transform: capitalize;">${categoria}</p>
                        ${(oraciones.length ? oraciones : ['Sin coincidencias.']).map(o => `
                            <p style="margin: 2px 0;">• ${textoPrincipal(o)}</p>
                            ${textoOriginal(o) ? `<p style="margin: 0 0 6px 14px; font-style: italic; opacity: 0.75;">"${textoOriginal(o)}"</p>` : ''}
                        `).join('')}
                    `).join('')}
                    <p style="margin-top: 8px;"><a href="${datos.url_filing}" target="_blank" rel="noopener">Ver 10-K original en SEC EDGAR ↗</a></p>
                </div>
            </details>
        `;
    }

    return html || '<p>Sin datos disponibles</p>';
}

/**
 * Actualiza las estadísticas después de un proceso
 */
function actualizarEstadísticas(proceso) {
    const statEstado = document.getElementById('stat-estado-desc');
    if (statEstado) {
        const fecha = formatearFecha(new Date());
        statEstado.textContent = `Último: ${proceso} - ${fecha}`;
    }
}

/**
 * Verifica el estado del servidor periódicamente
 */
async function verificarEstadoServidor() {
    try {
        const response = await fetch('/health');
        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');

        if (response.ok) {
            if (statusDot) statusDot.classList.remove('disconnected');
            if (statusText) statusText.textContent = 'Conectado';
        } else {
            if (statusDot) statusDot.classList.add('disconnected');
            if (statusText) statusText.textContent = 'Desconectado';
        }
    } catch (e) {
        const statusDot = document.getElementById('statusDot');
        const statusText = document.getElementById('statusText');
        if (statusDot) statusDot.classList.add('disconnected');
        if (statusText) statusText.textContent = 'Desconectado';
    }
}

/**
 * Inicializa el dashboard
 */
function inicializarDashboard() {
    // Verificar conexión inicial
    verificarEstadoServidor();

    // Verificar estado cada 10 segundos
    setInterval(verificarEstadoServidor, 10000);

    // Cargar datos iniciales
    cargarGráficos();
    cargarMétricas();

    // Log de inicialización
    logger.log('Dashboard iniciado correctamente');
}

/**
 * Event listeners del documento
 */
document.addEventListener('DOMContentLoaded', () => {
    inicializarDashboard();

    // Manejar clicks en botones del sidebar (elegancia adicional)
    document.querySelectorAll('.nav-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
        });
    });
});

// Auto-refresh cada 30 segundos si está en sección de gráficos
setInterval(() => {
    if (document.getElementById('gráficos-section')?.classList.contains('active')) {
        cargarGráficos();
    }
}, 30000);
