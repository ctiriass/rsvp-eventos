import re
import unicodedata
from pathlib import Path
from typing import Any

import pandas as pd
from flask import (
    Blueprint,
    send_file,
)
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

from config import EXPORTACOES_DIR
from services.admin_helpers import (
    exibir_mensagem,
    proteger,
)
from services.eventos import buscar_evento_ativo
from supabase_client import get


admin_exportacao_bp = Blueprint(
    "admin_exportacao",
    __name__,
)


def buscar_dados_evento(
    evento_id: int,
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """
    Busca convidados, confirmações e participantes
    pertencentes ao evento informado.
    """

    convidados = get(
        "convidados",
        (
            f"?evento_id=eq.{evento_id}"
            "&select=*"
            "&order=nome.asc"
        ),
    )

    confirmacoes = get(
        "confirmacoes",
        (
            f"?evento_id=eq.{evento_id}"
            "&select=*"
        ),
    )

    participantes = get(
        "participantes",
        (
            f"?evento_id=eq.{evento_id}"
            "&select=*"
        ),
    )

    return (
        convidados,
        confirmacoes,
        participantes,
    )


def normalizar_nome_arquivo(
    valor: Any,
    padrao: str = "evento",
) -> str:
    """
    Converte o nome do evento em um texto seguro
    para utilização no nome do arquivo.
    """

    texto = str(valor or "").strip()

    if not texto:
        return padrao

    texto = unicodedata.normalize(
        "NFKD",
        texto,
    )

    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    texto = texto.lower()

    texto = re.sub(
        r"[^a-z0-9]+",
        "_",
        texto,
    )

    texto = texto.strip("_")

    return texto or padrao


def ajustar_planilha_excel(
    caminho: Path,
) -> None:
    """
    Formata os cabeçalhos, filtros e larguras
    das colunas do arquivo Excel.
    """

    workbook = load_workbook(caminho)

    for planilha in workbook.worksheets:
        if planilha.max_row < 1:
            continue

        planilha.freeze_panes = "A2"
        planilha.auto_filter.ref = planilha.dimensions

        for celula in planilha[1]:
            celula.font = Font(
                bold=True,
            )

            celula.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

        for coluna in planilha.columns:
            valores = [
                len(str(celula.value))
                for celula in coluna
                if celula.value is not None
            ]

            maior_tamanho = max(
                valores,
                default=0,
            )

            letra_coluna = (
                coluna[0].column_letter
            )

            largura = min(
                maior_tamanho + 3,
                60,
            )

            planilha.column_dimensions[
                letra_coluna
            ].width = largura

        for linha in planilha.iter_rows(
            min_row=2,
        ):
            for celula in linha:
                celula.alignment = Alignment(
                    vertical="top",
                )

    workbook.save(caminho)


def montar_dados_exportacao(
    convidados: list[dict[str, Any]],
    confirmacoes: list[dict[str, Any]],
    participantes: list[dict[str, Any]],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    """
    Monta a lista completa da portaria e uma lista
    separada contendo somente as crianças.
    """

    convidados_por_id = {
        convidado["id"]: convidado
        for convidado in convidados
        if convidado.get("id") is not None
    }

    confirmacoes_por_id = {
        confirmacao["id"]: confirmacao
        for confirmacao in confirmacoes
        if confirmacao.get("id") is not None
    }

    lista_completa: list[
        dict[str, Any]
    ] = []

    criancas: list[
        dict[str, Any]
    ] = []

    for participante in participantes:
        confirmacao = confirmacoes_por_id.get(
            participante.get(
                "confirmacao_id"
            ),
            {},
        )

        convidado = convidados_por_id.get(
            confirmacao.get(
                "convidado_id"
            ),
            {},
        )

        idade = participante.get("idade")

        linha = {
            "Nome": participante.get(
                "nome",
                "",
            ),
            "Tipo": participante.get(
                "tipo",
                "",
            ),
            "Idade": (
                idade
                if idade is not None
                else ""
            ),
            "Convidado de origem": convidado.get(
                "nome",
                "",
            ),
            "Data da confirmação": confirmacao.get(
                "data_confirmacao",
                "",
            ),
        }

        lista_completa.append(linha)

        tipo = str(
            participante.get("tipo")
            or ""
        ).strip()

        if tipo.casefold() in {
            "crianca",
            "criança",
        }:
            criancas.append(
                {
                    "Nome": linha["Nome"],
                    "Idade": linha["Idade"],
                    "Convidado de origem": linha[
                        "Convidado de origem"
                    ],
                }
            )

    lista_completa.sort(
        key=lambda registro: str(
            registro.get(
                "Nome",
                "",
            )
        ).casefold()
    )

    criancas.sort(
        key=lambda registro: str(
            registro.get(
                "Nome",
                "",
            )
        ).casefold()
    )

    return (
        lista_completa,
        criancas,
    )


@admin_exportacao_bp.route(
    "/admin/<segredo>/exportar"
)
@proteger
def exportar_excel(
    segredo: str,
):
    evento = buscar_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            paragrafos=[
                "Ative um evento antes de gerar a exportação."
            ],
            status=404,
        )

    evento_id = evento.get("id")

    if evento_id is None:
        return exibir_mensagem(
            titulo="Não foi possível identificar o evento ativo.",
            status=500,
        )

    evento_id = int(evento_id)

    (
        convidados,
        confirmacoes,
        participantes,
    ) = buscar_dados_evento(
        evento_id=evento_id,
    )

    (
        lista_completa,
        criancas,
    ) = montar_dados_exportacao(
        convidados=convidados,
        confirmacoes=confirmacoes,
        participantes=participantes,
    )

    EXPORTACOES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    nome_evento = normalizar_nome_arquivo(
        evento.get("nome"),
        padrao=f"evento_{evento_id}",
    )

    nome_arquivo = (
        f"lista_portaria_{nome_evento}.xlsx"
    )

    caminho = (
        EXPORTACOES_DIR
        / nome_arquivo
    )

    colunas_lista = [
        "Nome",
        "Tipo",
        "Idade",
        "Convidado de origem",
        "Data da confirmação",
    ]

    colunas_criancas = [
        "Nome",
        "Idade",
        "Convidado de origem",
    ]

    with pd.ExcelWriter(
        caminho,
        engine="openpyxl",
    ) as writer:
        pd.DataFrame(
            lista_completa,
            columns=colunas_lista,
        ).to_excel(
            writer,
            sheet_name="Lista Portaria",
            index=False,
        )

        pd.DataFrame(
            criancas,
            columns=colunas_criancas,
        ).to_excel(
            writer,
            sheet_name="Crianças",
            index=False,
        )

    ajustar_planilha_excel(caminho)

    return send_file(
        caminho,
        as_attachment=True,
        download_name=nome_arquivo,
    )