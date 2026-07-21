from typing import Any

import requests

from config import (
    SUPABASE_KEY,
    SUPABASE_URL,
    validar_configuracao,
)


validar_configuracao(
    "SUPABASE_URL",
    "SUPABASE_KEY",
)


def headers() -> dict[str, str]:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


def _url(
    tabela: str,
    query: str = "",
) -> str:
    return (
        f"{SUPABASE_URL}/rest/v1/"
        f"{tabela}{query}"
    )


def verificar_resposta(
    resposta: requests.Response,
) -> None:
    """
    Exibe no terminal a resposta do Supabase antes
    de lançar um erro HTTP.
    """

    if resposta.ok:
        return

    print("\nERRO DO SUPABASE")
    print("Método:", resposta.request.method)
    print("URL:", resposta.url)
    print("Status:", resposta.status_code)
    print("Resposta:", resposta.text)
    print()

    resposta.raise_for_status()


def converter_resposta(
    resposta: requests.Response,
) -> list[dict[str, Any]]:
    """
    Converte a resposta do Supabase em uma lista.

    Retorna uma lista vazia quando não houver conteúdo.
    """

    if not resposta.content:
        return []

    dados = resposta.json()

    if isinstance(dados, list):
        return dados

    if isinstance(dados, dict):
        return [dados]

    return []


def get(
    tabela: str,
    query: str = "",
) -> list[dict[str, Any]]:
    resposta = requests.get(
        _url(tabela, query),
        headers=headers(),
        timeout=30,
    )

    verificar_resposta(resposta)

    return converter_resposta(resposta)


def post(
    tabela: str,
    dados: Any,
) -> list[dict[str, Any]]:
    resposta = requests.post(
        _url(tabela),
        headers=headers(),
        json=dados,
        timeout=30,
    )

    verificar_resposta(resposta)

    return converter_resposta(resposta)


def patch(
    tabela: str,
    filtro: str,
    dados: Any,
) -> list[dict[str, Any]]:
    resposta = requests.patch(
        _url(tabela, filtro),
        headers=headers(),
        json=dados,
        timeout=30,
    )

    verificar_resposta(resposta)

    return converter_resposta(resposta)


def delete(
    tabela: str,
    filtro: str,
) -> None:
    resposta = requests.delete(
        _url(tabela, filtro),
        headers=headers(),
        timeout=30,
    )

    verificar_resposta(resposta)


def query_evento(
    continuacao: str = "",
) -> str:
    """
    Monta uma consulta limitada ao evento ativo.

    O import é feito dentro da função para evitar
    importação circular com services.eventos.
    """

    from services.eventos import (
        obter_evento_ativo_id,
    )

    evento_id = obter_evento_ativo_id()

    separador = "&" if continuacao else ""

    return (
        f"?evento_id=eq.{evento_id}"
        f"{separador}{continuacao}"
    )