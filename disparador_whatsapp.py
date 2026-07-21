import random
import time
from pathlib import Path
from typing import Any

import pywhatkit

from config import (
    CAMINHO_CONVITE,
    LIMITE_DE_ENVIO,
    PAUSA_MAXIMA,
    PAUSA_MINIMA,
)
from services.eventos import buscar_evento_ativo
from services.whatsapp import (
    limpar_telefone,
    montar_mensagem,
)
from supabase_client import get, patch


def carregar_evento_ativo() -> dict[str, Any]:
    """
    Busca o evento atualmente marcado como ativo no banco.
    """

    evento = buscar_evento_ativo()

    if not evento:
        raise RuntimeError(
            "Nenhum evento ativo foi encontrado. "
            "Ative um evento no painel administrativo."
        )

    return evento


def obter_caminho_convite(
    evento: dict[str, Any],
) -> Path:
    """
    Define a imagem do convite do evento.

    Durante a transição, utiliza primeiro o campo imagem_convite
    do banco. Caso ele esteja vazio, utiliza CAMINHO_CONVITE do .env.
    """

    imagem_evento = str(
        evento.get("imagem_convite") or ""
    ).strip()

    if imagem_evento:
        caminho = Path(imagem_evento)

        if not caminho.is_absolute():
            caminho = Path.cwd() / caminho

        return caminho

    return Path(CAMINHO_CONVITE)


def validar_disparador(
    caminho_convite: Path,
) -> None:
    """
    Valida as configurações necessárias antes dos envios.
    """

    if not caminho_convite.exists():
        raise FileNotFoundError(
            "Imagem do convite não encontrada: "
            f"{caminho_convite}"
        )

    if PAUSA_MINIMA > PAUSA_MAXIMA:
        raise ValueError(
            "PAUSA_MINIMA não pode ser maior "
            "que PAUSA_MAXIMA."
        )

    if LIMITE_DE_ENVIO <= 0:
        raise ValueError(
            "LIMITE_DE_ENVIO deve ser maior que zero."
        )


def buscar_convidados(
    evento_id: int,
) -> list[dict[str, Any]]:
    """
    Busca convidados pendentes de envio do evento ativo.
    """

    return get(
        "convidados",
        (
            "?select=id,nome,telefone,codigo"
            f"&evento_id=eq.{evento_id}"
            "&whatsapp_enviado=eq.false"
            "&order=nome.asc"
            f"&limit={LIMITE_DE_ENVIO}"
        ),
    )


def marcar_como_enviado(
    convidado_id: int,
    evento_id: int,
) -> None:
    """
    Marca o convite como enviado no Supabase.
    """

    patch(
        "convidados",
        (
            f"?id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
        ),
        {
            "whatsapp_enviado": True,
        },
    )


def enviar_convite(
    convidado: dict[str, Any],
    evento_id: int,
    caminho_convite: Path,
) -> bool:
    """
    Envia um convite individual.

    Retorna True quando o envio e a atualização no banco
    forem concluídos.
    """

    nome = str(
        convidado.get("nome") or ""
    ).strip()

    telefone = limpar_telefone(
        convidado.get("telefone", "")
    )

    codigo = str(
        convidado.get("codigo") or ""
    ).strip()

    if not codigo:
        raise ValueError(
            "O convidado não possui código RSVP."
        )

    convidado_id = convidado.get("id")

    if convidado_id is None:
        raise ValueError(
            "O convidado não possui identificador."
        )

    pywhatkit.sendwhats_image(
        receiver=telefone,
        img_path=str(caminho_convite),
        caption=montar_mensagem(
            nome=nome,
            codigo=codigo,
            evento=evento,
        ),
        wait_time=25,
        tab_close=True,
        close_time=5,
    )

    marcar_como_enviado(
        convidado_id=int(convidado_id),
        evento_id=evento_id,
    )

    return True


def aguardar_proximo_envio() -> None:
    """
    Aplica uma pausa aleatória entre os envios.
    """

    pausa = random.randint(
        PAUSA_MINIMA,
        PAUSA_MAXIMA,
    )

    print(
        f"Aguardando {pausa} segundos..."
    )

    time.sleep(pausa)


def enviar_convites() -> None:
    """
    Executa um lote de disparos para o evento ativo.
    """

    try:
        evento = carregar_evento_ativo()

        evento_id = int(evento["id"])
        evento_nome = str(
            evento.get("nome")
            or f"Evento {evento_id}"
        )

        caminho_convite = obter_caminho_convite(
            evento
        )

        validar_disparador(
            caminho_convite
        )

        convidados = buscar_convidados(
            evento_id
        )

    except (
        FileNotFoundError,
        RuntimeError,
        ValueError,
    ) as erro:
        print(f"Erro ao iniciar disparador: {erro}")
        return

    print(
        f"Evento ativo: {evento_id} - "
        f"{evento_nome}"
    )
    print(
        f"Imagem do convite: {caminho_convite}"
    )
    print(
        "Total de convidados neste lote: "
        f"{len(convidados)}"
    )

    if not convidados:
        print(
            "Nenhum convidado pendente de envio."
        )
        return

    total_enviados = 0
    total_erros = 0

    for indice, convidado in enumerate(
        convidados,
        start=1,
    ):
        nome = str(
            convidado.get("nome")
            or "Convidado sem nome"
        )

        print("----------------------------------------")
        print(
            f"[{indice}/{len(convidados)}] "
            f"Preparando envio para: {nome}"
        )

        try:
            enviar_convite(
                convidado=convidado,
                evento=evento,
                evento_id=evento_id,
                caminho_convite=caminho_convite,
            )

            total_enviados += 1

            print(
                "Enviado e marcado no Supabase: "
                f"{nome}"
            )

        except Exception as erro:
            total_erros += 1

            print(
                f"Erro ao enviar para {nome}: "
                f"{erro}"
            )
            print(
                "Este convidado NÃO foi marcado "
                "como enviado."
            )

        if indice < len(convidados):
            aguardar_proximo_envio()

    print("----------------------------------------")
    print("Lote concluído!")
    print(f"Enviados com sucesso: {total_enviados}")
    print(f"Falhas: {total_erros}")


if __name__ == "__main__":
    enviar_convites()