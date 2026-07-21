import re
import secrets
import string
from pathlib import Path
from typing import Any

import pandas as pd

from config import ARQUIVO_CONVIDADOS
from services.eventos import obter_evento_ativo_id
from supabase_client import delete, get, post

CARACTERES_CODIGO = string.ascii_uppercase + string.digits
TAMANHO_CODIGO = 6
TAMANHO_LOTE = 500

COLUNAS_OBRIGATORIAS = {
    "CONTATO",
    "TELEFONE",
    "LIMITE",
}


def gerar_codigo() -> str:
    return "".join(
        secrets.choice(CARACTERES_CODIGO)
        for _ in range(TAMANHO_CODIGO)
    )


def gerar_codigo_unico(
    codigos_existentes: set[str],
    tentativas: int = 100,
) -> str:
    for _ in range(tentativas):
        codigo = gerar_codigo()

        if codigo in codigos_existentes:
            continue

        codigos_existentes.add(codigo)
        return codigo

    raise RuntimeError(
        f"Não foi possível gerar um código único após {tentativas} tentativas."
    )


def texto_valido(valor: Any) -> str:
    if pd.isna(valor):
        return ""

    return str(valor).strip()


def normalizar_telefone(valor: Any) -> str:
    if pd.isna(valor):
        return ""

    if isinstance(valor, float) and valor.is_integer():
        texto = str(int(valor))
    else:
        texto = str(valor).strip()

    if texto.lower() == "nan":
        return ""

    texto = re.sub(r"\.0$", "", texto)
    return re.sub(r"\D", "", texto)


def normalizar_limite(valor: Any) -> int:
    if pd.isna(valor):
        return 1

    try:
        limite = int(float(valor))
    except (TypeError, ValueError):
        return 1

    return max(limite, 1)


def validar_colunas(tabela: pd.DataFrame) -> None:
    colunas = {
        str(coluna).strip().upper()
        for coluna in tabela.columns
    }

    ausentes = COLUNAS_OBRIGATORIAS - colunas

    if ausentes:
        raise ValueError(
            "A planilha não possui as colunas obrigatórias: "
            + ", ".join(sorted(ausentes))
        )


def carregar_planilha(
    arquivo: str | Path = ARQUIVO_CONVIDADOS,
) -> pd.DataFrame:
    caminho = Path(arquivo)

    if not caminho.exists():
        raise FileNotFoundError(
            f"Planilha não encontrada: {caminho}"
        )

    if not caminho.is_file():
        raise ValueError(
            f"O caminho informado não é um arquivo: {caminho}"
        )

    tabela = pd.read_excel(
        caminho,
        dtype=object,
    )

    tabela.columns = [
        str(coluna).strip().upper()
        for coluna in tabela.columns
    ]

    validar_colunas(tabela)

    return tabela


def buscar_codigos_existentes() -> set[str]:
    registros = get(
        "convidados",
        "?select=codigo",
    )

    return {
        str(registro["codigo"]).strip()
        for registro in registros
        if registro.get("codigo")
    }


def obter_evento_id_atual() -> int:
    evento_id = obter_evento_ativo_id()

    if evento_id is None:
        raise RuntimeError(
            "Nenhum evento ativo foi encontrado."
        )

    return int(evento_id)


def preparar_convidados(
    arquivo: str | Path = ARQUIVO_CONVIDADOS,
) -> list[dict[str, Any]]:
    tabela = carregar_planilha(arquivo)
    evento_id = obter_evento_id_atual()
    codigos_existentes = buscar_codigos_existentes()

    convidados: list[dict[str, Any]] = []

    for _, linha in tabela.iterrows():
        nome = texto_valido(linha.get("CONTATO"))

        if not nome:
            continue

        telefone = normalizar_telefone(
            linha.get("TELEFONE")
        )

        limite = normalizar_limite(
            linha.get("LIMITE")
        )

        convidados.append(
            {
                "evento_id": evento_id,
                "codigo": gerar_codigo_unico(
                    codigos_existentes
                ),
                "nome": nome,
                "telefone": telefone,
                "limite": limite,
                "respondeu": False,
                "whatsapp_enviado": False,
            }
        )

    if not convidados:
        raise ValueError(
            "A planilha não possui convidados válidos para importação."
        )

    return convidados


def limpar_evento_atual() -> None:
    evento_id = obter_evento_id_atual()

    delete(
        "participantes",
        f"?evento_id=eq.{evento_id}",
    )

    delete(
        "confirmacoes",
        f"?evento_id=eq.{evento_id}",
    )

    delete(
        "convidados",
        f"?evento_id=eq.{evento_id}",
    )


def inserir_em_lotes(
    tabela: str,
    registros: list[dict[str, Any]],
    tamanho_lote: int = TAMANHO_LOTE,
) -> None:
    if tamanho_lote < 1:
        raise ValueError(
            "O tamanho do lote deve ser maior que zero."
        )

    for inicio in range(0, len(registros), tamanho_lote):
        lote = registros[
            inicio:inicio + tamanho_lote
        ]

        post(
            tabela,
            lote,
        )


def importar_substituindo_evento(
    arquivo: str | Path = ARQUIVO_CONVIDADOS,
) -> int:
    convidados = preparar_convidados(arquivo)

    limpar_evento_atual()

    inserir_em_lotes(
        "convidados",
        convidados,
    )

    return len(convidados)


def adicionar_nova_lista(
    arquivo: str | Path = ARQUIVO_CONVIDADOS,
) -> int:
    convidados = preparar_convidados(arquivo)

    inserir_em_lotes(
        "convidados",
        convidados,
    )

    return len(convidados)