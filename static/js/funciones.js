function validarCaracterEnNro(e){
    // Permitidos: backspace, delete, tab, escape, enter
    if ([46, 8, 9, 27, 13].includes(e.keyCode) ||
        // Ctrl+A, Ctrl+C, Ctrl+V, Ctrl+X
        (e.ctrlKey && [65, 67, 86, 88].includes(e.keyCode)) ||
        // Flechas
        (e.keyCode >= 35 && e.keyCode <= 39)) {
        return;
    }

    // Si no es un número (tecla 0-9), prevenimos el evento
    if ((e.shiftKey || (e.keyCode < 48 || e.keyCode > 57)) &&
        (e.keyCode < 96 || e.keyCode > 105)) {
        e.preventDefault();
    }
};

function validarLongitudNro(e, maxLength){ 
    let valor = e.target.value;

    // Elimina todo lo que no sea dígito
    valor = valor.replace(/\D/g, '');

    // Limita a 7 dígitos
    if (valor.length > maxLength) {
        valor = valor.slice(0, maxLength);
    }

    e.target.value = valor;
};

// Función global de eliminación vía AJAX
if (typeof window.eliminarEntidad !== "function") {
    window.eliminarEntidad = async function(url, mensajeExito = "Registro eliminado exitosamente.") {
        try {
            const response = await fetch(url, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            if (response.ok) {
                $('.modal').modal('hide');
                location.reload();
            } else {
                const errorData = await response.json();
                alert(errorData.error || errorData.detail || "No se puede eliminar el registro porque posee datos vinculados.");
            }
        } catch (err) {
            console.error("Error al eliminar entidad:", err);
            alert("Ocurrió un error de conexión al intentar eliminar el registro. Intente nuevamente.");
        }
    };
}

// Conversión automática a MAYÚSCULAS al teclear en todos los campos de ingreso de datos
document.addEventListener('input', function (e) {
    const el = e.target;
    if (!el || (el.tagName !== 'INPUT' && el.tagName !== 'TEXTAREA')) return;

    const tipo = (el.getAttribute('type') || 'text').toLowerCase();
    const tiposIgnorados = ['password', 'number', 'file', 'hidden', 'checkbox', 'radio', 'date', 'time', 'datetime-local'];
    if (tiposIgnorados.includes(tipo)) return;

    // Excluir campos de contraseña aunque tengan el "ojito" activado (type="text")
    const idNombre = ((el.id || '') + ' ' + (el.name || '')).toLowerCase();
    if (idNombre.includes('clave') || idNombre.includes('pass') || el.classList.contains('no-uppercase')) return;

    const valorOriginal = el.value;
    const valorMayus = valorOriginal.toUpperCase();
    if (valorOriginal !== valorMayus) {
        let start = null, end = null;
        try {
            start = el.selectionStart;
            end = el.selectionEnd;
        } catch (_) {}
        el.value = valorMayus;
        if (start !== null && end !== null) {
            try {
                el.setSelectionRange(start, end);
            } catch (_) {}
        }
    }
});

// Tooltips automáticos al pasar el mouse sobre botones de acción en tablas
document.addEventListener('DOMContentLoaded', function () {
    if (window.jQuery && typeof window.jQuery.fn.tooltip === 'function') {
        const $botones = window.jQuery('table td .btn[title], table td button[title], table td a[title]');
        $botones.tooltip({
            trigger: 'hover',
            placement: 'top',
            container: 'body',
            boundary: 'window',
            animation: true,
            delay: { show: 250, hide: 150 }
        });
        $botones.on('click', function () {
            window.jQuery(this).tooltip('hide');
        });
    }
});
