from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from config import UPLOADS_DIR
from services.admin_helpers import exibir_mensagem, proteger
from services.eventos import (
    ativar_evento,
    atualizar_evento,
    buscar_evento_por_id,
    buscar_eventos,
    criar_evento,
)

admin_eventos_bp = Blueprint("admin_eventos", __name__)

EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".webp"}


def limpar_texto(nome_campo: str) -> str:
    return request.form.get(nome_campo, "").strip()


def salvar_imagem_evento(
    arquivo: FileStorage | None,
    evento_id: int,
) -> str | None:
    if arquivo is None or not arquivo.filename:
        return None

    nome_seguro = secure_filename(arquivo.filename)
    extensao = Path(nome_seguro).suffix.lower()

    if extensao not in EXTENSOES_IMAGEM:
        raise ValueError(
            "A imagem deve estar em PNG, JPG, JPEG ou WEBP."
        )

    pasta = UPLOADS_DIR / "eventos" / str(evento_id)
    pasta.mkdir(parents=True, exist_ok=True)

    nome_final = f"convite-{uuid4().hex[:10]}{extensao}"
    caminho = pasta / nome_final
    arquivo.save(caminho)

    return caminho.relative_to(UPLOADS_DIR.parent).as_posix()


def dados_formulario(imagem_convite: str = "") -> dict:
    return {
        "nome": limpar_texto("nome"),
        "descricao": limpar_texto("descricao"),
        "data_evento": (
            limpar_texto("data_evento")
            or limpar_texto("data")
            or None
        ),
        "hora_evento": limpar_texto("hora_evento") or None,
        "local": limpar_texto("local"),
        "maps_link": limpar_texto("maps_link"),
        "imagem_convite": imagem_convite,
        "mensagem_convite": limpar_texto("mensagem_convite"),
    }


@admin_eventos_bp.route("/admin/<segredo>/eventos")
@proteger
def listar_eventos(segredo: str):
    return render_template(
        "admin_eventos.html",
        segredo=segredo,
        eventos=buscar_eventos(),
    )


@admin_eventos_bp.route(
    "/admin/<segredo>/eventos/novo",
    methods=["GET", "POST"],
)
@proteger
def novo_evento(segredo: str):
    if request.method == "POST":
        nome = limpar_texto("nome")

        if not nome:
            return exibir_mensagem(
                titulo="O nome do evento é obrigatório.",
                status=400,
            )

        try:
            dados = dados_formulario()
            evento = criar_evento(
                nome=dados["nome"],
                descricao=dados["descricao"],
                data_evento=dados["data_evento"],
                hora_evento=dados["hora_evento"],
                local=dados["local"],
                maps_link=dados["maps_link"],
                imagem_convite="",
                mensagem_convite=dados["mensagem_convite"],
                ativar=False,
            )

            imagem = salvar_imagem_evento(
                request.files.get("imagem_arquivo"),
                int(evento["id"]),
            )
            if imagem:
                atualizar_evento(int(evento["id"]), {"imagem_convite": imagem})

        except (ValueError, RuntimeError) as erro:
            return exibir_mensagem(
                titulo="Não foi possível criar o evento.",
                paragrafos=[str(erro)],
                status=400,
            )

        return redirect(
            url_for("admin_eventos.listar_eventos", segredo=segredo)
        )

    return render_template(
        "admin_evento_form.html",
        segredo=segredo,
        evento=None,
    )


@admin_eventos_bp.route(
    "/admin/<segredo>/eventos/<int:evento_id>/editar",
    methods=["GET", "POST"],
)
@proteger
def editar_evento(segredo: str, evento_id: int):
    evento = buscar_evento_por_id(evento_id)

    if evento is None:
        return exibir_mensagem(
            titulo="Evento não encontrado.",
            status=404,
        )

    if request.method == "POST":
        nome = limpar_texto("nome")

        if not nome:
            return exibir_mensagem(
                titulo="O nome do evento é obrigatório.",
                status=400,
            )

        try:
            imagem_atual = str(evento.get("imagem_convite") or "")
            nova_imagem = salvar_imagem_evento(
                request.files.get("imagem_arquivo"),
                evento_id,
            )
            dados = dados_formulario(nova_imagem or imagem_atual)
            atualizar_evento(evento_id=evento_id, dados=dados)

        except ValueError as erro:
            return exibir_mensagem(
                titulo=str(erro),
                status=400,
            )

        return redirect(
            url_for("admin_eventos.listar_eventos", segredo=segredo)
        )

    return render_template(
        "admin_evento_form.html",
        segredo=segredo,
        evento=evento,
    )


@admin_eventos_bp.route(
    "/admin/<segredo>/eventos/<int:evento_id>/ativar",
    methods=["POST"],
)
@proteger
def ativar_evento_admin(segredo: str, evento_id: int):
    try:
        ativar_evento(evento_id)
    except ValueError as erro:
        return exibir_mensagem(titulo=str(erro), status=404)
    except RuntimeError as erro:
        return exibir_mensagem(
            titulo="Não foi possível ativar o evento.",
            paragrafos=[str(erro)],
            status=500,
        )

    return redirect(
        url_for("admin_eventos.listar_eventos", segredo=segredo)
    )
