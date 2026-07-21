from flask import Blueprint

from services.admin_helpers import exibir_mensagem, proteger


admin_disparador_bp = Blueprint(
    "admin_disparador",
    __name__,
)


@admin_disparador_bp.route(
    "/admin/<segredo>/disparador",
    methods=["GET"],
)
@proteger
def disparador(segredo: str):
    return exibir_mensagem(
        titulo="Disparador disponível no aplicativo local",
        paragrafos=[
            (
                "O envio pelo WhatsApp é executado no computador Windows, "
                "pois depende do WhatsApp Web, da área de transferência, "
                "do teclado e do mouse."
            ),
            (
                "Abra o aplicativo Disparador RSVP no computador autorizado. "
                "Ele acessará o mesmo Supabase, buscará o evento ativo e "
                "montará os links usando a URL pública do Render."
            ),
            (
                "O painel, as confirmações, a importação e a exportação "
                "continuam funcionando normalmente neste site."
            ),
        ],
    )
