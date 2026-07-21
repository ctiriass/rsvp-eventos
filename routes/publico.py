from pathlib import Path
from typing import Any
from urllib.parse import quote

from flask import (
    Blueprint,
    render_template,
    request,
    send_from_directory,
)

from config import UPLOADS_DIR
from services.eventos import (
    buscar_evento_ativo,
    obter_evento_ativo_id,
)
from supabase_client import (
    get,
    patch,
    post,
)


publico_bp = Blueprint(
    "publico",
    __name__,
)


def exibir_mensagem(
    titulo: str,
    paragrafos: list[str] | None = None,
    status: int = 200,
):
    return (
        render_template(
            "mensagem.html",
            titulo=titulo,
            paragrafos=paragrafos or [],
        ),
        status,
    )


def obter_evento_ativo() -> dict[str, Any] | None:
    """
    Retorna o evento atualmente marcado como ativo
    na tabela de eventos.
    """

    return buscar_evento_ativo()


def buscar_convidado(
    codigo: str,
    evento_id: int,
) -> dict[str, Any] | None:
    """
    Busca um convidado pelo código, limitado ao
    evento ativo.
    """

    codigo_seguro = quote(
        codigo.strip(),
        safe="",
    )

    convidados = get(
        "convidados",
        (
            f"?codigo=eq.{codigo_seguro}"
            f"&evento_id=eq.{evento_id}"
            "&select=*"
            "&limit=1"
        ),
    )

    return convidados[0] if convidados else None


def normalizar_convite_arquivo(
    valor: Any,
) -> str:
    """
    Retorna apenas o nome ou caminho relativo do
    arquivo dentro da pasta de uploads.

    Exemplos:
        uploads/convite.png -> convite.png
        convite.png -> convite.png
    """

    texto = str(valor or "").strip()

    if not texto:
        return ""

    texto = texto.replace("\\", "/")

    if texto.startswith("uploads/"):
        texto = texto[len("uploads/"):]

    return texto.lstrip("/")


def obter_participantes_formulario() -> list[dict[str, Any]]:
    nomes = request.form.getlist("nome[]")
    tipos = request.form.getlist("tipo[]")
    idades = request.form.getlist("idade[]")

    quantidade = max(
        len(nomes),
        len(tipos),
        len(idades),
    )

    participantes: list[dict[str, Any]] = []

    for indice in range(quantidade):
        nome = (
            nomes[indice].strip()
            if indice < len(nomes)
            else ""
        )

        tipo = (
            tipos[indice].strip()
            if indice < len(tipos)
            else ""
        )

        idade_texto = (
            idades[indice].strip()
            if indice < len(idades)
            else ""
        )

        if not nome:
            continue

        if tipo not in {
            "Adulto",
            "Crianca",
        }:
            raise ValueError(
                f"Tipo de participante inválido para {nome}."
            )

        idade = None

        if tipo == "Crianca":
            if not idade_texto:
                raise ValueError(
                    f"Informe a idade da criança {nome}."
                )

            try:
                idade = int(idade_texto)
            except ValueError as erro:
                raise ValueError(
                    f"A idade informada para {nome} não é válida."
                ) from erro

            if idade < 0 or idade > 17:
                raise ValueError(
                    f"A idade informada para {nome} deve "
                    "estar entre 0 e 17 anos."
                )

        participantes.append(
            {
                "nome": nome,
                "tipo": tipo,
                "idade": idade,
            }
        )

    return participantes


@publico_bp.route("/")
def home():
    evento = obter_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento disponível.",
            paragrafos=[
                "No momento, não há um evento ativo."
            ],
            status=404,
        )

    return render_template(
        "home.html",
        evento_nome=str(
            evento.get("nome")
            or "Evento"
        ),
        evento=evento,
    )


@publico_bp.route(
    "/uploads/<path:nome_arquivo>"
)
def uploads(
    nome_arquivo: str,
):
    return send_from_directory(
        UPLOADS_DIR,
        nome_arquivo,
    )


@publico_bp.route(
    "/rsvp/<codigo>"
)
def rsvp(
    codigo: str,
):
    evento = obter_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            status=404,
        )

    evento_id = evento.get("id")

    if evento_id is None:
        return exibir_mensagem(
            titulo="Não foi possível identificar o evento.",
            status=500,
        )

    convidado = buscar_convidado(
        codigo=codigo,
        evento_id=int(evento_id),
    )

    if not convidado:
        return exibir_mensagem(
            titulo="Convite não encontrado.",
            paragrafos=[
                "Verifique se o endereço do convite está correto."
            ],
            status=404,
        )

    convite_arquivo = normalizar_convite_arquivo(
        evento.get("imagem_convite")
    )

    return render_template(
        "rsvp.html",
        codigo=codigo,
        nome=convidado.get("nome", ""),
        evento_nome=str(
            evento.get("nome")
            or "Evento"
        ),
        convite_arquivo=convite_arquivo,
        maps_link=str(
            evento.get("maps_link")
            or ""
        ),
        evento=evento,
    )


@publico_bp.route(
    "/rsvp/<codigo>/confirmar",
    methods=["GET", "POST"],
)
def confirmar(
    codigo: str,
):
    evento = obter_evento_ativo()

    if not evento:
        return exibir_mensagem(
            titulo="Nenhum evento ativo foi encontrado.",
            status=404,
        )

    evento_id_bruto = evento.get("id")

    if evento_id_bruto is None:
        return exibir_mensagem(
            titulo="Não foi possível identificar o evento.",
            status=500,
        )

    evento_id = int(evento_id_bruto)

    convidado = buscar_convidado(
        codigo=codigo,
        evento_id=evento_id,
    )

    if not convidado:
        return exibir_mensagem(
            titulo="Convite não encontrado.",
            status=404,
        )

    convidado_id_bruto = convidado.get("id")

    if convidado_id_bruto is None:
        return exibir_mensagem(
            titulo="Não foi possível identificar o convite.",
            status=500,
        )

    convidado_id = int(
        convidado_id_bruto
    )

    try:
        limite = int(
            convidado.get("limite")
            or 1
        )
    except (TypeError, ValueError):
        limite = 1

    limite = max(
        limite,
        1,
    )

    if bool(
        convidado.get("respondeu")
    ):
        return exibir_mensagem(
            titulo="Confirmação já registrada",
            paragrafos=[
                (
                    "Sua solicitação já foi registrada "
                    "anteriormente."
                ),
                (
                    "Caso necessite de alguma alteração, "
                    "entre em contato diretamente com a "
                    "organização do evento."
                ),
            ],
        )

    if request.method == "GET":
        return render_template(
            "confirmar.html",
            nome_convidado=convidado.get(
                "nome",
                "",
            ),
            limite=limite,
            evento_nome=str(
                evento.get("nome")
                or "Evento"
            ),
            evento=evento,
        )

    observacoes = request.form.get(
        "observacoes",
        "",
    ).strip()

    try:
        participantes_formulario = (
            obter_participantes_formulario()
        )
    except ValueError as erro:
        return exibir_mensagem(
            titulo="Verifique os participantes",
            paragrafos=[
                str(erro),
                (
                    "Volte e ajuste o formulário "
                    "antes de enviar."
                ),
            ],
            status=400,
        )

    if not participantes_formulario:
        return exibir_mensagem(
            titulo="Nenhum participante informado",
            paragrafos=[
                "Informe pelo menos um participante.",
                (
                    "Volte e preencha o formulário "
                    "antes de enviar."
                ),
            ],
            status=400,
        )

    if len(
        participantes_formulario
    ) > limite:
        return exibir_mensagem(
            titulo="Limite excedido",
            paragrafos=[
                (
                    "Este convite permite informar até "
                    f"{limite} participante(s)."
                ),
                (
                    "Volte e ajuste a lista "
                    "antes de enviar."
                ),
            ],
            status=400,
        )

    confirmacoes = post(
        "confirmacoes",
        {
            "evento_id": evento_id,
            "convidado_id": convidado_id,
            "observacoes": observacoes,
        },
    )

    if not confirmacoes:
        raise RuntimeError(
            "O Supabase não retornou "
            "a confirmação criada."
        )

    confirmacao_id_bruto = confirmacoes[
        0
    ].get("id")

    if confirmacao_id_bruto is None:
        raise RuntimeError(
            "A confirmação foi criada sem identificação."
        )

    confirmacao_id = int(
        confirmacao_id_bruto
    )

    participantes_banco = [
        {
            "evento_id": evento_id,
            "confirmacao_id": confirmacao_id,
            "nome": participante["nome"],
            "tipo": participante["tipo"],
            "idade": participante["idade"],
        }
        for participante
        in participantes_formulario
    ]

    post(
        "participantes",
        participantes_banco,
    )

    patch(
        "convidados",
        (
            f"?id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
        ),
        {
            "respondeu": True,
        },
    )

    evento_nome = str(
        evento.get("nome")
        or "nosso evento"
    )

    return exibir_mensagem(
        titulo="Solicitação recebida com sucesso!",
        paragrafos=[
            (
                "Agradecemos seu interesse em "
                f"participar de {evento_nome}."
            ),
            (
                "Os nomes informados foram encaminhados "
                "à organização do evento."
            ),
            (
                "Após a validação, entraremos em contato "
                "para informar os nomes efetivamente "
                "confirmados."
            ),
        ],
    )