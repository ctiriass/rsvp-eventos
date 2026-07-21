function adicionarParticipante() {
    const container = document.getElementById("participantes");
    const total = container.getElementsByClassName("participant").length;
    if (total >= window.LIMITE_PARTICIPANTES) {
        alert("Este convite permite informar até " + window.LIMITE_PARTICIPANTES + " participante(s).");
        return;
    }
    const bloco = document.createElement("div");
    bloco.className = "participant";
    bloco.innerHTML = `
        <label>Nome Completo</label><input type="text" name="nome[]" required>
        <label>Tipo</label><select name="tipo[]"><option value="Adulto">Adulto</option><option value="Crianca">Criança</option></select>
        <label>Idade (somente criança)</label><input type="number" name="idade[]" min="0">
    `;
    container.appendChild(bloco);
}
