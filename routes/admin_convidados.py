from typing import Any

from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    url_for,
)

from config import BASE_URL
from services.admin_helpers import (
    converter_inteiro,
    exibir_mensagem,
    proteger,
)
from services.eventos import (
    buscar_evento_ativo,
    obter_evento_ativo_id,
)
from supabase_client import (
    delete,
    get,
    patch,
    query_evento,
)


admin_convidados_bp = Blueprint(
    "admin_convidados",
    __name__,
)


def buscar_convidado(
    convidado_id: int,
    evento_id: int,
) -> dict[str, Any] | None:
    """
    Busca um convidado pertencente ao evento ativo.
    """

    convidados = get(
        "convidados",
        (
            f"?id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
            "&select=*"
            "&limit=1"
        ),
    )

    return convidados[0] if convidados else None


def buscar_confirmacao(
    convidado_id: int,
    evento_id: int,
) -> dict[str, Any] | None:
    """
    Busca a confirmação mais recente do convidado.
    """

    confirmacoes = get(
        "confirmacoes",
        (
            f"?convidado_id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
            "&select=*"
            "&order=id.desc"
            "&limit=1"
        ),
    )

    return confirmacoes[0] if confirmacoes else None


def buscar_participantes(
    confirmacao_id: int,
    evento_id: int,
) -> list[dict[str, Any]]:
    """
    Busca os participantes vinculados a uma confirmação.
    """

    return get(
        "participantes",
        (
            f"?confirmacao_id=eq.{confirmacao_id}"
            f"&evento_id=eq.{evento_id}"
            "&select=*"
            "&order=id.asc"
        ),
    )


def montar_confirmacoes_por_convidado(
    confirmacoes: list[dict[str, Any]],
) -> dict[int, list[int]]:
    resultado: dict[int, list[int]] = {}

    for confirmacao in confirmacoes:
        convidado_id = confirmacao.get(
            "convidado_id"
        )
        confirmacao_id = confirmacao.get(
            "id"
        )

        if (
            convidado_id is None
            or confirmacao_id is None
        ):
            continue

        resultado.setdefault(
            int(convidado_id),
            [],
        ).append(
            int(confirmacao_id)
        )

    return resultado


def montar_participantes_por_confirmacao(
    participantes: list[dict[str, Any]],
) -> dict[int, list[dict[str, Any]]]:
    resultado: dict[
        int,
        list[dict[str, Any]],
    ] = {}

    for participante in participantes:
        confirmacao_id = participante.get(
            "confirmacao_id"
        )

        if confirmacao_id is None:
            continue

        resultado.setdefault(
            int(confirmacao_id),
            [],
        ).append(participante)

    return resultado


def montar_dashboard(
    convidados: list[dict[str, Any]],
    confirmacoes: list[dict[str, Any]],
    participantes: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Monta as informações exibidas na lista administrativa
    de convidados.
    """

    confirmacoes_por_convidado = (
        montar_confirmacoes_por_convidado(
            confirmacoes
        )
    )

    participantes_por_confirmacao = (
        montar_participantes_por_confirmacao(
            participantes
        )
    )

    linhas: list[dict[str, Any]] = []

    for convidado in convidados:
        convidado_id = convidado.get("id")

        limite = converter_inteiro(
            convidado.get("limite"),
            padrao=1,
            minimo=1,
        )

        ids_confirmacoes = (
            confirmacoes_por_convidado.get(
                int(convidado_id),
                [],
            )
            if convidado_id is not None
            else []
        )

        total = sum(
            len(
                participantes_por_confirmacao.get(
                    confirmacao_id,
                    [],
                )
            )
            for confirmacao_id in ids_confirmacoes
        )

        respondeu = bool(
            convidado.get("respondeu")
        )

        if not respondeu:
            status = "Pendente"
        elif total >= limite:
            status = "Completo"
        else:
            status = "Parcial"

        codigo = str(
            convidado.get("codigo")
            or ""
        ).strip()

        linhas.append(
            {
                **convidado,
                "limite": limite,
                "total": total,
                "restantes": max(
                    limite - total,
                    0,
                ),
                "status": status,
                "link": (
                    f"{BASE_URL}/rsvp/{codigo}"
                    if codigo
                    else ""
                ),
            }
        )

    return linhas


@admin_convidados_bp.route(
    "/admin/convidados"
)
def convidados_publico():
    return exibir_mensagem(
        titulo="Acesso restrito.",
        status=403,
    )


@admin_convidados_bp.route(
    "/admin/<segredo>/convidados"
)
@proteger
def listar_convidados(
    segredo: str,
):
    evento = buscar_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            paragrafos=[
                "Ative um evento no painel administrativo."
            ],
            status=404,
        )

    convidados = get(
        "convidados",
        query_evento(
            "select=*&order=nome.asc"
        ),
    )

    confirmacoes = get(
        "confirmacoes",
        query_evento("select=*"),
    )

    participantes = get(
        "participantes",
        query_evento("select=*"),
    )

    linhas = montar_dashboard(
        convidados,
        confirmacoes,
        participantes,
    )

    return render_template(
        "admin_convidados.html",
        segredo=segredo,
        evento_nome=str(
            evento.get("nome")
            or "Evento"
        ),
        convidados=linhas,
    )


@admin_convidados_bp.route(
    "/admin/<segredo>/convidado/"
    "<int:convidado_id>"
)
@proteger
def detalhes_convidado(
    segredo: str,
    convidado_id: int,
):
    evento_id = obter_evento_ativo_id()

    convidado = buscar_convidado(
        convidado_id=convidado_id,
        evento_id=evento_id,
    )

    if not convidado:
        return exibir_mensagem(
            titulo="Convidado não encontrado.",
            status=404,
        )

    confirmacao = buscar_confirmacao(
        convidado_id=convidado_id,
        evento_id=evento_id,
    )

    participantes: list[
        dict[str, Any]
    ] = []

    if confirmacao:
        confirmacao_id = confirmacao.get("id")

        if confirmacao_id is not None:
            participantes = buscar_participantes(
                confirmacao_id=int(
                    confirmacao_id
                ),
                evento_id=evento_id,
            )

    limite = converter_inteiro(
        convidado.get("limite"),
        padrao=1,
        minimo=1,
    )

    return render_template(
        "admin_detalhes.html",
        segredo=segredo,
        convidado=convidado,
        confirmacao=confirmacao,
        participantes=participantes,
        limite=limite,
        restantes=max(
            limite - len(participantes),
            0,
        ),
    )


@admin_convidados_bp.route(
    "/admin/<segredo>/convidado/"
    "<int:convidado_id>/limite",
    methods=["GET", "POST"],
)
@proteger
def alterar_limite(
    segredo: str,
    convidado_id: int,
):
    evento_id = obter_evento_ativo_id()

    convidado = buscar_convidado(
        convidado_id=convidado_id,
        evento_id=evento_id,
    )

    if not convidado:
        return exibir_mensagem(
            titulo="Convidado não encontrado.",
            status=404,
        )

    if request.method == "POST":
        novo_limite = converter_inteiro(
            request.form.get("limite"),
            padrao=1,
            minimo=1,
        )

        patch(
            "convidados",
            (
                f"?id=eq.{convidado_id}"
                f"&evento_id=eq.{evento_id}"
            ),
            {
                "limite": novo_limite,
            },
        )

        return redirect(
            url_for(
                "admin.admin",
                segredo=segredo,
            )
        )

    return render_template(
        "admin_limite.html",
        segredo=segredo,
        convidado=convidado,
    )


@admin_convidados_bp.route(
    "/admin/<segredo>/convidado/"
    "<int:convidado_id>/resetar",
    methods=["POST"],
)
@proteger
def resetar_convidado(
    segredo: str,
    convidado_id: int,
):
    evento_id = obter_evento_ativo_id()

    convidado = buscar_convidado(
        convidado_id=convidado_id,
        evento_id=evento_id,
    )

    if not convidado:
        return exibir_mensagem(
            titulo="Convidado não encontrado.",
            status=404,
        )

    confirmacoes = get(
        "confirmacoes",
        (
            f"?convidado_id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
            "&select=id"
        ),
    )

    for confirmacao in confirmacoes:
        confirmacao_id = confirmacao.get("id")

        if confirmacao_id is None:
            continue

        delete(
            "participantes",
            (
                f"?confirmacao_id=eq."
                f"{confirmacao_id}"
                f"&evento_id=eq.{evento_id}"
            ),
        )

    delete(
        "confirmacoes",
        (
            f"?convidado_id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
        ),
    )

    patch(
        "convidados",
        (
            f"?id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
        ),
        {
            "respondeu": False,
        },
    )

    return redirect(
        url_for(
            "admin.admin",
            segredo=segredo,
        )
    )