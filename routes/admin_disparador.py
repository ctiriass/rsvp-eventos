from copy import deepcopy
from threading import Lock, Thread
from typing import Any

from flask import Blueprint, jsonify, render_template, request

from config import BASE_URL, LIMITE_DE_ENVIO, PAUSA_MAXIMA, PAUSA_MINIMA
from services.admin_helpers import exibir_mensagem, proteger
from services.disparador import contar_envios, executar_disparo
from services.eventos import buscar_evento_ativo


admin_disparador_bp = Blueprint(
    "admin_disparador",
    __name__,
)

_estado_lock = Lock()
_estado: dict[str, Any] = {
    "status": "ocioso",
    "total": 0,
    "processados": 0,
    "enviados": 0,
    "falhas": 0,
    "atual": "",
    "mensagem": "Aguardando início do disparo.",
}


def atualizar_estado(**valores: Any) -> None:
    with _estado_lock:
        _estado.update(valores)


def ler_estado() -> dict[str, Any]:
    with _estado_lock:
        return deepcopy(_estado)


def executar_em_segundo_plano(
    evento: dict[str, Any],
    quantidade: int,
) -> None:
    try:
        executar_disparo(
            evento=evento,
            quantidade=quantidade,
            atualizar=atualizar_estado,
        )
    except Exception as erro:
        atualizar_estado(
            status="erro",
            atual="",
            mensagem=f"Não foi possível executar o disparo: {erro}",
        )


@admin_disparador_bp.route(
    "/admin/<segredo>/disparador",
    methods=["GET"],
)
@proteger
def disparador(segredo: str):
    evento = buscar_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            paragrafos=["Ative um evento antes de disparar os convites."],
            status=404,
        )

    evento_id = int(evento["id"])
    enviados, pendentes = contar_envios(evento_id)

    return render_template(
        "admin_disparador.html",
        segredo=segredo,
        evento=evento,
        evento_nome=str(evento.get("nome") or "Evento"),
        enviados=enviados,
        pendentes=pendentes,
        limite_padrao=min(max(LIMITE_DE_ENVIO, 1), max(pendentes, 1)),
        pausa_minima=PAUSA_MINIMA,
        pausa_maxima=PAUSA_MAXIMA,
        base_url=BASE_URL,
        base_url_local=(
            "127.0.0.1" in BASE_URL
            or "localhost" in BASE_URL.lower()
        ),
        estado=ler_estado(),
    )


@admin_disparador_bp.route(
    "/admin/<segredo>/disparador/iniciar",
    methods=["POST"],
)
@proteger
def iniciar_disparador(segredo: str):
    estado = ler_estado()

    if estado.get("status") == "executando":
        return jsonify(
            ok=False,
            mensagem="Já existe um disparo em andamento.",
        ), 409

    evento = buscar_evento_ativo()

    if not evento:
        return jsonify(
            ok=False,
            mensagem="Nenhum evento ativo foi encontrado.",
        ), 404

    try:
        quantidade = int(request.form.get("quantidade") or LIMITE_DE_ENVIO)
    except (TypeError, ValueError):
        quantidade = LIMITE_DE_ENVIO

    quantidade = max(1, min(quantidade, 100))

    atualizar_estado(
        status="executando",
        total=0,
        processados=0,
        enviados=0,
        falhas=0,
        atual="",
        mensagem="Preparando o lote de envios...",
    )

    Thread(
        target=executar_em_segundo_plano,
        args=(evento, quantidade),
        daemon=True,
    ).start()

    return jsonify(
        ok=True,
        mensagem="Disparo iniciado.",
    )


@admin_disparador_bp.route(
    "/admin/<segredo>/disparador/status",
    methods=["GET"],
)
@proteger
def status_disparador(segredo: str):
    return jsonify(ler_estado())
