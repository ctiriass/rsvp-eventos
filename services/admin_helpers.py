from functools import wraps
from typing import Any, Callable

from flask import render_template

from config import ADMIN_SECRET
from services.eventos import obter_evento_ativo_id
from supabase_client import get, query_evento


def segredo_valido(segredo: str) -> bool:
    return bool(ADMIN_SECRET) and segredo == ADMIN_SECRET


def proteger(func: Callable):
    @wraps(func)
    def wrapper(segredo: str, *args, **kwargs):
        if not segredo_valido(segredo):
            return (
                render_template(
                    "mensagem.html",
                    titulo="Acesso negado.",
                    paragrafos=[],
                ),
                403,
            )

        return func(segredo, *args, **kwargs)

    return wrapper


def exibir_mensagem(
    titulo: str,
    paragrafos: list[str] | None = None,
    status: int = 200,
):
    return (
        render_template(
            "mensagem.html",
            titulo=titulo,
            paragrafos=paragrafos or [],
        ),
        status,
    )


def converter_inteiro(
    valor: Any,
    padrao: int = 1,
    minimo: int | None = None,
) -> int:
    try:
        resultado = int(valor)
    except (TypeError, ValueError):
        resultado = padrao

    if minimo is not None:
        resultado = max(
            resultado,
            minimo,
        )

    return resultado


def buscar_convidado(
    convidado_id: int,
) -> dict[str, Any] | None:
    evento_id = obter_evento_ativo_id()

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


def buscar_dados_evento() -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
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

    return (
        convidados,
        confirmacoes,
        participantes,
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


def montar_linhas_dashboard(
    convidados: list[dict[str, Any]],
    confirmacoes: list[dict[str, Any]],
    participantes: list[dict[str, Any]],
) -> list[dict[str, Any]]:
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
            }
        )

    return linhas


def montar_resumo_dashboard(
    convidados: list[dict[str, Any]],
    participantes: list[dict[str, Any]],
) -> dict[str, int]:
    total_responderam = sum(
        1
        for convidado in convidados
        if bool(convidado.get("respondeu"))
    )

    total_adultos = sum(
        1
        for participante in participantes
        if str(
            participante.get("tipo")
            or ""
        ).strip().casefold() == "adulto"
    )

    total_criancas = sum(
        1
        for participante in participantes
        if str(
            participante.get("tipo")
            or ""
        ).strip().casefold()
        in {
            "crianca",
            "criança",
        }
    )

    return {
        "total_convidados": len(convidados),
        "total_responderam": total_responderam,
        "total_pendentes": (
            len(convidados)
            - total_responderam
        ),
        "total_participantes": len(
            participantes
        ),
        "total_adultos": total_adultos,
        "total_criancas": total_criancas,
    }