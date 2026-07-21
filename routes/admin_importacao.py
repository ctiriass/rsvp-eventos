from pathlib import Path
from tempfile import TemporaryDirectory

from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.utils import secure_filename

from services.admin_helpers import exibir_mensagem, proteger
from services.convidados import (
    adicionar_nova_lista,
    importar_substituindo_evento,
)
from services.eventos import buscar_evento_ativo


admin_importacao_bp = Blueprint(
    "admin_importacao",
    __name__,
)

EXTENSOES_PERMITIDAS = {".xlsx"}


def validar_arquivo_excel(nome_arquivo: str) -> str:
    nome_seguro = secure_filename(nome_arquivo or "")

    if not nome_seguro:
        raise ValueError("Selecione uma planilha para importar.")

    extensao = Path(nome_seguro).suffix.lower()

    if extensao not in EXTENSOES_PERMITIDAS:
        raise ValueError(
            "O arquivo deve estar no formato Excel .xlsx."
        )

    return nome_seguro


@admin_importacao_bp.route(
    "/admin/<segredo>/importar-convidados",
    methods=["GET", "POST"],
)
@proteger
def importar_convidados(
    segredo: str,
):
    evento = buscar_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            paragrafos=[
                "Ative um evento antes de importar convidados."
            ],
            status=404,
        )

    if request.method == "GET":
        return render_template(
            "admin_importacao.html",
            segredo=segredo,
            evento=evento,
            evento_nome=str(
                evento.get("nome")
                or "Evento"
            ),
        )

    arquivo = request.files.get("arquivo")
    modo = str(
        request.form.get("modo")
        or ""
    ).strip().lower()

    try:
        if arquivo is None:
            raise ValueError(
                "Selecione uma planilha para importar."
            )

        nome_seguro = validar_arquivo_excel(
            arquivo.filename or ""
        )

        if modo not in {"substituir", "adicionar"}:
            raise ValueError(
                "Escolha se deseja substituir ou adicionar a lista."
            )

        with TemporaryDirectory(
            prefix="rsvp_importacao_"
        ) as pasta_temporaria:
            caminho = (
                Path(pasta_temporaria)
                / nome_seguro
            )
            arquivo.save(caminho)

            if modo == "substituir":
                total = importar_substituindo_evento(
                    caminho
                )
                acao = "substituída"
            else:
                total = adicionar_nova_lista(
                    caminho
                )
                acao = "adicionada"

    except (
        FileNotFoundError,
        ValueError,
        RuntimeError,
    ) as erro:
        return render_template(
            "admin_importacao.html",
            segredo=segredo,
            evento=evento,
            evento_nome=str(
                evento.get("nome")
                or "Evento"
            ),
            erro=str(erro),
            modo_selecionado=modo,
        ), 400
    except Exception as erro:
        return render_template(
            "admin_importacao.html",
            segredo=segredo,
            evento=evento,
            evento_nome=str(
                evento.get("nome")
                or "Evento"
            ),
            erro=(
                "Não foi possível concluir a importação. "
                f"Detalhes: {erro}"
            ),
            modo_selecionado=modo,
        ), 500

    return redirect(
        url_for(
            "admin.admin",
            segredo=segredo,
            importados=total,
            acao=acao,
        )
    )
