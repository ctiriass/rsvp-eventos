from flask import (
    Blueprint,
    render_template,
    request,
)

from services.admin_helpers import (
    buscar_dados_evento,
    exibir_mensagem,
    montar_linhas_dashboard,
    montar_resumo_dashboard,
    proteger,
)
from services.eventos import buscar_evento_ativo


admin_bp = Blueprint(
    "admin",
    __name__,
)


@admin_bp.route(
    "/admin/<segredo>"
)
@proteger
def admin(
    segredo: str,
):
    evento = buscar_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            paragrafos=[
                "Acesse a administração de eventos e ative um evento."
            ],
            status=404,
        )

    (
        convidados,
        confirmacoes,
        participantes,
    ) = buscar_dados_evento()

    linhas = montar_linhas_dashboard(
        convidados=convidados,
        confirmacoes=confirmacoes,
        participantes=participantes,
    )

    resumo = montar_resumo_dashboard(
        convidados=convidados,
        participantes=participantes,
    )

    evento_nome = str(
        evento.get("nome")
        or "Evento"
    )

    importados = request.args.get("importados", type=int)
    acao_importacao = request.args.get("acao", "")

    return render_template(
        "admin_dashboard.html",
        segredo=segredo,
        evento_nome=evento_nome,
        evento=evento,
        resumo=resumo,
        convidados=linhas,
        importados=importados,
        acao_importacao=acao_importacao,
    )