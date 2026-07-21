(() => {
    const form = document.getElementById("form-disparador");
    const botao = document.getElementById("botao-iniciar");
    const painel = document.getElementById("painel-progresso");

    if (!form || !painel) {
        return;
    }

    const statusUrl = painel.dataset.statusUrl;
    const barra = document.getElementById("barra-progresso");
    const texto = document.getElementById("texto-progresso");
    const enviados = document.getElementById("total-enviados");
    const falhas = document.getElementById("total-falhas");
    const mensagem = document.getElementById("mensagem-disparador");

    let timer = null;

    function atualizarTela(estado) {
        const total = Number(estado.total || 0);
        const processados = Number(estado.processados || 0);

        barra.max = total > 0 ? total : 1;
        barra.value = processados;
        texto.textContent = `${processados} de ${total} processado(s)`;
        enviados.textContent = estado.enviados || 0;
        falhas.textContent = estado.falhas || 0;
        mensagem.textContent = estado.mensagem || "";

        const executando = estado.status === "executando";
        botao.disabled = executando;
        botao.textContent = executando ? "Disparo em andamento..." : "Iniciar disparo";

        if (!executando && timer) {
            clearInterval(timer);
            timer = null;
        }
    }

    async function consultarStatus() {
        try {
            const resposta = await fetch(statusUrl, {cache: "no-store"});
            const estado = await resposta.json();
            atualizarTela(estado);
        } catch (erro) {
            mensagem.textContent = `Não foi possível consultar o andamento: ${erro}`;
        }
    }

    function iniciarMonitoramento() {
        if (timer) {
            clearInterval(timer);
        }
        timer = setInterval(consultarStatus, 1500);
        consultarStatus();
    }

    form.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        if (!window.confirm("Confirma o início do disparo pelo WhatsApp Web?")) {
            return;
        }

        botao.disabled = true;
        botao.textContent = "Iniciando...";

        try {
            const resposta = await fetch(form.action, {
                method: "POST",
                body: new FormData(form),
            });

            const resultado = await resposta.json();

            if (!resposta.ok || !resultado.ok) {
                throw new Error(resultado.mensagem || "Não foi possível iniciar.");
            }

            mensagem.textContent = resultado.mensagem;
            iniciarMonitoramento();
        } catch (erro) {
            mensagem.textContent = String(erro.message || erro);
            botao.disabled = false;
            botao.textContent = "Iniciar disparo";
        }
    });

    consultarStatus().then(() => {
        if (botao.disabled && botao.textContent.includes("andamento")) {
            iniciarMonitoramento();
        }
    });
})();
