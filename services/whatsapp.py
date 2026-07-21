import re
from typing import Any

from config import BASE_URL
from services.eventos import buscar_evento_ativo


def limpar_telefone(
    telefone: str,
) -> str:
    """
    Remove caracteres não numéricos e garante
    o código do Brasil no início.
    """

    numeros = re.sub(
        r"\D",
        "",
        str(telefone),
    )

    if not numeros:
        raise ValueError(
            "Telefone vazio."
        )

    if numeros.startswith("55"):
        return f"+{numeros}"

    return f"+55{numeros}"


def obter_evento_ativo() -> dict[str, Any]:
    """
    Busca o evento ativo no banco de dados.
    """

    evento = buscar_evento_ativo()

    if not evento:
        raise RuntimeError(
            "Nenhum evento ativo foi encontrado."
        )

    return evento


def montar_link_rsvp(
    codigo: str,
) -> str:
    """
    Monta o endereço público de confirmação.
    """

    codigo = str(codigo or "").strip()

    if not codigo:
        raise ValueError(
            "Código RSVP não informado."
        )

    return f"{BASE_URL}/rsvp/{codigo}"


def montar_mensagem_padrao(
    nome: str,
    codigo: str,
    evento: dict[str, Any],
) -> str:
    """
    Monta a mensagem padrão quando o evento
    não possui mensagem personalizada.
    """

    evento_nome = str(
        evento.get("nome")
        or "nosso evento"
    ).strip()

    link = montar_link_rsvp(codigo)

    return f"""Olá, {nome}!

É com muita alegria que convidamos você para {evento_nome}.

Sua presença será muito especial para nós.

Para confirmar sua presença e informar os nomes dos participantes, acesse o link abaixo:

{link}

Os nomes informados serão encaminhados ao cerimonial para análise e validação.

Aguardamos você!
"""


def montar_mensagem_personalizada(
    nome: str,
    codigo: str,
    evento: dict[str, Any],
) -> str:
    """
    Substitui variáveis dentro da mensagem personalizada.

    Variáveis aceitas:
    {nome}
    {evento}
    {link}
    {data}
    {hora}
    {local}
    {maps_link}
    """

    modelo = str(
        evento.get("mensagem_convite")
        or ""
    ).strip()

    link = montar_link_rsvp(codigo)

    substituicoes = {
        "{nome}": nome,
        "{evento}": str(
            evento.get("nome") or ""
        ),
        "{link}": link,
        "{data}": str(
            evento.get("data_evento") or ""
        ),
        "{hora}": str(
            evento.get("hora_evento") or ""
        ),
        "{local}": str(
            evento.get("local") or ""
        ),
        "{maps_link}": str(
            evento.get("maps_link") or ""
        ),
    }

    for marcador, valor in substituicoes.items():
        modelo = modelo.replace(
            marcador,
            valor,
        )

    return modelo


def montar_mensagem(
    nome: str,
    codigo: str,
    evento: dict[str, Any] | None = None,
) -> str:
    """
    Monta a mensagem do convite.

    Caso o evento tenha uma mensagem personalizada,
    utiliza essa mensagem. Caso contrário, utiliza
    o modelo padrão.
    """

    nome = str(
        nome or "Convidado"
    ).strip()

    if evento is None:
        evento = obter_evento_ativo()

    mensagem_personalizada = str(
        evento.get("mensagem_convite")
        or ""
    ).strip()

    if mensagem_personalizada:
        return montar_mensagem_personalizada(
            nome=nome,
            codigo=codigo,
            evento=evento,
        )

    return montar_mensagem_padrao(
        nome=nome,
        codigo=codigo,
        evento=evento,
    )