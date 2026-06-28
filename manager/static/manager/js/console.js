let consoleWs = null;
let consoleInitialized = false;

function initConsole() {
    if (consoleInitialized) return;
    consoleInitialized = true;

    const output = document.getElementById('consoleOutput');
    const input = document.getElementById('consoleInput');
    const sendBtn = document.getElementById('consoleSendBtn');

    if (!output) return;

    const protocol = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
    const wsUrl = `${protocol}${window.location.host}/ws/console/`;

    try {
        consoleWs = new WebSocket(wsUrl);

        consoleWs.onopen = function() {
            output.innerHTML = '';
            input.disabled = false;
            sendBtn.disabled = false;
            input.focus();
        };

        consoleWs.onmessage = function(e) {
            try {
                const data = JSON.parse(e.data);
                appendLog(data);
            } catch {
                appendLog({ content: e.data, level: 'INFO', timestamp: '' });
            }
        };

        consoleWs.onclose = function() {
            input.disabled = true;
            sendBtn.disabled = true;
            if (!output.querySelector('.text-secondary')) {
                output.innerHTML = `
                    <div class="text-secondary text-center py-5">
                        <i class="bi bi-plug display-4 d-block mb-2"></i>
                        Desconectado de la consola. <a href="#" onclick="location.reload()" class="text-success">Recargar</a>
                    </div>
                `;
            }
        };

        consoleWs.onerror = function() {
            output.innerHTML = `
                <div class="text-danger text-center py-5">
                    <i class="bi bi-exclamation-triangle display-4 d-block mb-2"></i>
                    Error al conectar con la consola
                </div>
            `;
        };
    } catch (e) {
        output.innerHTML = `
            <div class="text-danger text-center py-5">
                <i class="bi bi-exclamation-triangle display-4 d-block mb-2"></i>
                Error: ${e.message}
            </div>
        `;
    }

    sendBtn.addEventListener('click', sendConsoleCommand);
    input.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') sendConsoleCommand();
    });
}

function sendConsoleCommand() {
    const input = document.getElementById('consoleInput');
    const cmd = input.value.trim();
    if (!cmd) return;

    appendLog({ content: `> ${cmd}`, level: 'CHAT', timestamp: new Date().toISOString().slice(11, 19) });
    input.value = '';

    apiFetch(API.command, {
        method: 'POST',
        body: JSON.stringify({ command: cmd }),
    }).then(result => {
        if (result.output) {
            appendLog({ content: result.output, level: 'INFO', timestamp: '' });
        }
        if (result.error) {
            appendLog({ content: result.error, level: 'ERROR', timestamp: '' });
        }
    });
}

function appendLog(data) {
    const output = document.getElementById('consoleOutput');
    if (!output) return;

    const level = (data.level || 'INFO').toLowerCase();
    const ts = data.timestamp ? data.timestamp.slice(11, 19) + ' ' : '';
    const text = data.content || '';

    const line = document.createElement('div');
    line.className = `log-line log-${level}`;
    line.textContent = ts + text;
    output.appendChild(line);

    const autoScroll = document.getElementById('autoScroll');
    if (autoScroll && autoScroll.checked) {
        output.scrollTop = output.scrollHeight;
    }
}

async function fetchInitialLogs() {
    try {
        const logs = await apiFetch(API.logs + '?tail=30');
        const output = document.getElementById('consoleOutput');
        if (!output) return;

        if (logs.length === 0) {
            output.innerHTML = `
                <div class="text-secondary text-center py-5">
                    <i class="bi bi-terminal display-4 d-block mb-2"></i>
                    Esperando logs... Inicia el servidor para ver la consola
                </div>
            `;
            return;
        }

        output.innerHTML = '';
        logs.forEach(log => appendLog(log));
    } catch (e) {
        // WebSocket will handle it
    }
}

document.addEventListener('DOMContentLoaded', function() {
    setTimeout(fetchInitialLogs, 500);
});
