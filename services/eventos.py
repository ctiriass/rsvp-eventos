from typing import Any

from config import EVENTO_ATIVO_ID
from supabase_client import get, patch, post


def buscar_eventos() -> list[dict[str, Any]]:
    """
    Retorna todos os eventos cadastrados, ordenados do mais recente
    para o mais antigo.
    """

    return get(
        "eventos",
        "?select=*&order=id.desc",
    )


def buscar_evento_por_id(
    evento_id: int,
) -> dict[str, Any] | None:
    """
    Retorna um evento específico pelo seu identificador.
    """

    registros = get(
        "eventos",
        f"?id=eq.{evento_id}&select=*&limit=1",
    )

    if not registros:
        return None

    return registros[0]


def buscar_evento_ativo() -> dict[str, Any] | None:
    """
    Retorna o evento marcado como ativo no banco de dados.

    Durante a migração, caso nenhum evento esteja marcado como ativo,
    tenta localizar o evento definido por EVENTO_ATIVO_ID no arquivo .env.
    """

    registros = get(
        "eventos",
        "?ativo=eq.true&select=*&limit=1",
    )

    if registros:
        return registros[0]

    return buscar_evento_por_id(EVENTO_ATIVO_ID)


def obter_evento_ativo_id() -> int:
    """
    Retorna o identificador do evento ativo.

    Lança erro quando nenhum evento puder ser localizado.
    """

    evento = buscar_evento_ativo()

    if not evento:
        raise RuntimeError(
            "Nenhum evento ativo foi encontrado. "
            "Cadastre ou ative um evento no painel administrativo."
        )

    return int(evento["id"])


def criar_evento(
    nome: str,
    descricao: str = "",
    data_evento: str | None = None,
    hora_evento: str | None = None,
    local: str = "",
    maps_link: str = "",
    imagem_convite: str = "",
    mensagem_convite: str = "",
    ativar: bool = False,
) -> dict[str, Any]:
    """
    Cria um novo evento.

    Quando ativar=True, os demais eventos são desativados antes
    da criação do novo registro.
    """

    nome = nome.strip()

    if not nome:
        raise ValueError(
            "O nome do evento é obrigatório."
        )

    if ativar:
        desativar_todos_eventos()

    dados = {
        "nome": nome,
        "descricao": descricao.strip(),
        "data_evento": data_evento or None,
        "hora_evento": hora_evento or None,
        "local": local.strip(),
        "maps_link": maps_link.strip(),
        "imagem_convite": imagem_convite.strip(),
        "mensagem_convite": mensagem_convite.strip(),
        "ativo": ativar,
    }

    registros = post(
        "eventos",
        dados,
    )

    if isinstance(registros, list) and registros:
        return registros[0]

    if isinstance(registros, dict):
        return registros

    raise RuntimeError(
        "O evento foi enviado ao banco, mas nenhuma resposta foi retornada."
    )


def atualizar_evento(
    evento_id: int,
    dados: dict[str, Any],
) -> dict[str, Any] | None:
    """
    Atualiza os dados de um evento existente.
    """

    permitidos = {
        "nome",
        "descricao",
        "data_evento",
        "hora_evento",
        "local",
        "maps_link",
        "imagem_convite",
        "mensagem_convite",
    }

    atualizacao = {
        chave: valor.strip() if isinstance(valor, str) else valor
        for chave, valor in dados.items()
        if chave in permitidos
    }

    if "nome" in atualizacao and not atualizacao["nome"]:
        raise ValueError(
            "O nome do evento é obrigatório."
        )

    if not atualizacao:
        return buscar_evento_por_id(evento_id)

    resposta = patch(
        "eventos",
        f"?id=eq.{evento_id}",
        atualizacao,
    )

    if isinstance(resposta, list) and resposta:
        return resposta[0]

    if isinstance(resposta, dict):
        return resposta

    return buscar_evento_por_id(evento_id)


def desativar_todos_eventos() -> None:
    """
    Remove a marcação de ativo de todos os eventos.
    """

    patch(
        "eventos",
        "?ativo=eq.true",
        {
            "ativo": False,
        },
    )


def ativar_evento(
    evento_id: int,
) -> dict[str, Any]:
    """
    Define um único evento como ativo.
    """

    evento = buscar_evento_por_id(evento_id)

    if not evento:
        raise ValueError(
            "Evento não encontrado."
        )

    desativar_todos_eventos()

    resposta = patch(
        "eventos",
        f"?id=eq.{evento_id}",
        {
            "ativo": True,
        },
    )

    if isinstance(resposta, list) and resposta:
        return resposta[0]

    if isinstance(resposta, dict):
        return resposta

    evento_atualizado = buscar_evento_por_id(evento_id)

    if not evento_atualizado:
        raise RuntimeError(
            "Não foi possível ativar o evento."
        )

    return evento_atualizado