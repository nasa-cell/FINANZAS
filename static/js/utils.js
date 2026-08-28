/**
 * Utilidades para el dashboard
 * Funciones compartidas y helpers
 */

/**
 * Crea y muestra un toast notification
 */
function mostrarToast(mensaje, tipo = 'info', duracion = 5000) {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const iconos = {
        'success': '✅',
        'error': '❌',
        'warning': '⚠️',
        'info': 'ℹ️'
    };

    const toast = document.createElement('div');
    toast.className = `toast ${tipo}`;
    toast.innerHTML = `
        <span>${iconos[tipo] || iconos['info']}</span>
        <p>${mensaje}</p>
        <button class="toast-close" onclick="this.parentElement.remove()">&times;</button>
    `;

    container.appendChild(toast);

    if (duracion > 0) {
        setTimeout(() => {
            toast.style.animation = 'slideOut 200ms ease';
            setTimeout(() => toast.remove(), 200);
        }, duracion);
    }
}

/**
 * Formatea una duración en segundos a formato legible
 */
function formatearDuracion(segundos) {
    if (segundos < 60) {
        return `${Math.round(segundos)}s`;
    }
    const minutos = Math.floor(segundos / 60);
    const secs = Math.round(segundos % 60);
    return `${minutos}m ${secs}s`;
}

/**
 * Obtiene el nombre legible de un archivo
 */
function obtenerNombreArchivo(ruta) {
    return ruta.split('/').pop().split('\\').pop();
}

/**
 * Formatea una fecha al formato local
 */
function formatearFecha(fecha) {
    const opciones = {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return new Date(fecha).toLocaleDateString('es-ES', opciones);
}

/**
 * Hace scroll a un elemento
 */
function scrollA(id) {
    const elemento = document.getElementById(id);
    if (elemento) {
        elemento.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

/**
 * Descarga un archivo desde una URL
 */
function descargarArchivo(url, nombre) {
    const enlace = document.createElement('a');
    enlace.href = url;
    enlace.download = nombre || url.split('/').pop();
    enlace.click();
}

/**
 * Copia texto al portapapeles
 */
function copiarAlPortapapeles(texto) {
    navigator.clipboard.writeText(texto).then(() => {
        mostrarToast('✓ Copiado al portapapeles', 'success', 2000);
    }).catch(() => {
        mostrarToast('Error al copiar', 'error');
    });
}

/**
 * Valida una URL
 */
function esURLValida(url) {
    try {
        new URL(url);
        return true;
    } catch (e) {
        return false;
    }
}

/**
 * Obtiene parámetros de la URL
 */
function obtenerParametrosURL() {
    const params = {};
    const searchParams = new URLSearchParams(window.location.search);
    for (const [clave, valor] of searchParams) {
        params[clave] = valor;
    }
    return params;
}

/**
 * Formatea números con separadores de miles
 */
function formatearNumero(numero) {
    return Number(numero).toLocaleString('es-ES', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

/**
 * Valida formularios básicos
 */
function validarFormulario(formulario) {
    const errores = [];
    const campos = formulario.querySelectorAll('[required]');

    campos.forEach(campo => {
        if (!campo.value.trim()) {
            errores.push(`${campo.name || campo.id} es requerido`);
        }
    });

    return {
        valido: errores.length === 0,
        errores: errores
    };
}

/**
 * Realiza una petición fetch con manejo de errores
 */
async function obtenerJSON(url, opciones = {}) {
    try {
        const response = await fetch(url, opciones);

        if (!response.ok) {
            throw new Error(`HTTP Error: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error('Error en obtenerJSON:', error);
        throw error;
    }
}

/**
 * Debounce para funciones
 */
function debounce(func, espera) {
    let timeout;
    return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), espera);
    };
}

/**
 * Throttle para funciones
 */
function throttle(func, espera) {
    let ultimaEjecucion = 0;
    return function (...args) {
        const ahora = Date.now();
        if (ahora - ultimaEjecucion >= espera) {
            func.apply(this, args);
            ultimaEjecucion = ahora;
        }
    };
}

/**
 * Manejo de carga de imágenes con fallback
 */
function cargarImagen(src, altSrc = null) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => {
            if (altSrc) {
                img.src = altSrc;
                img.onerror = reject;
            } else {
                reject(new Error(`No se pudo cargar: ${src}`));
            }
        };
        img.src = src;
    });
}

/**
 * Logger personalizado
 */
const logger = {
    log: (mensaje, datos = null) => {
        console.log(`[LOG] ${mensaje}`, datos || '');
    },
    warn: (mensaje, datos = null) => {
        console.warn(`[WARN] ${mensaje}`, datos || '');
    },
    error: (mensaje, datos = null) => {
        console.error(`[ERROR] ${mensaje}`, datos || '');
    },
    info: (mensaje, datos = null) => {
        console.info(`[INFO] ${mensaje}`, datos || '');
    }
};

/**
 * Inicializa event listeners globales
 */
function inicializarEventos() {
    // Cerrar modales al hacer click fuera
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('modal')) {
            cerrarModal();
        }
    });

    // ESC para cerrar modal
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            cerrarModal();
        }
    });
}

/**
 * Verifica la conexión al servidor
 */
async function verificarConexion() {
    try {
        const response = await fetch('/health', { method: 'HEAD' });
        return response.ok;
    } catch (e) {
        return false;
    }
}

// Inicializar cuando el documento esté listo
document.addEventListener('DOMContentLoaded', inicializarEventos);
