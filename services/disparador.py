import io
import random
import time
import webbrowser
from pathlib import Path
from typing import Any, Callable

import pyautogui
import win32clipboard
from PIL import Image

from config import (
    BASE_DIR,
    CAMINHO_CONVITE,
    PAUSA_MAXIMA,
    PAUSA_MINIMA,
)
from services.whatsapp import limpar_telefone, montar_mensagem
from supabase_client import get, patch

AtualizarProgresso = Callable[..., None]

ESPERA_ABRIR_CONVERSA = 18
ESPERA_PREVIA_IMAGEM = 5
ESPERA_APOS_ENVIO = 6


def obter_caminho_convite(evento: dict[str, Any]) -> Path:
    imagem = str(evento.get("imagem_convite") or "").strip()

    if imagem:
        caminho = Path(imagem.replace("\\", "/"))
        if not caminho.is_absolute():
            caminho = BASE_DIR / caminho
    else:
        caminho = Path(CAMINHO_CONVITE)

    return caminho.resolve()


def validar_configuracao_disparo(caminho_convite: Path) -> None:
    if not caminho_convite.exists() or not caminho_convite.is_file():
        raise FileNotFoundError(
            f"Imagem do convite não encontrada: {caminho_convite}"
        )

    if PAUSA_MINIMA < 0 or PAUSA_MAXIMA < 0:
        raise ValueError("As pausas entre envios não podem ser negativas.")

    if PAUSA_MINIMA > PAUSA_MAXIMA:
        raise ValueError(
            "PAUSA_MINIMA não pode ser maior que PAUSA_MAXIMA."
        )


def buscar_pendentes(evento_id: int, limite: int) -> list[dict[str, Any]]:
    limite = max(int(limite), 1)

    return get(
        "convidados",
        (
            "?select=id,nome,telefone,codigo,whatsapp_enviado"
            f"&evento_id=eq.{evento_id}"
            "&whatsapp_enviado=eq.false"
            "&order=nome.asc"
            f"&limit={limite}"
        ),
    )


def contar_envios(evento_id: int) -> tuple[int, int]:
    convidados = get(
        "convidados",
        (
            "?select=whatsapp_enviado"
            f"&evento_id=eq.{evento_id}"
        ),
    )

    enviados = sum(bool(item.get("whatsapp_enviado")) for item in convidados)
    pendentes = len(convidados) - enviados
    return enviados, pendentes


def marcar_enviado(evento_id: int, convidado_id: int) -> None:
    patch(
        "convidados",
        (
            f"?id=eq.{convidado_id}"
            f"&evento_id=eq.{evento_id}"
        ),
        {"whatsapp_enviado": True},
    )


def fechar_aba_whatsapp() -> None:
    pyautogui.hotkey("ctrl", "w")
    time.sleep(1)


def copiar_imagem_para_area_transferencia(caminho: Path) -> None:
    with Image.open(caminho) as imagem:
        imagem_rgb = imagem.convert("RGB")
        buffer = io.BytesIO()
        imagem_rgb.save(buffer, format="BMP")
        dados = buffer.getvalue()[14:]

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dados)
    finally:
        win32clipboard.CloseClipboard()


def copiar_texto_para_area_transferencia(texto: str) -> None:
    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(
            win32clipboard.CF_UNICODETEXT,
            str(texto),
        )
    finally:
        win32clipboard.CloseClipboard()


def enviar_convite_whatsapp(
    telefone: str,
    caminho_convite: Path,
    mensagem: str,
) -> None:
    """
    Envia uma única mensagem contendo a imagem do convite e o texto como
    legenda. A imagem aparece primeiro e a legenda logo abaixo, no mesmo balão.
    """

    numero = telefone.lstrip("+")
    endereco = f"https://web.whatsapp.com/send?phone={numero}"

    webbrowser.open_new_tab(endereco)
    time.sleep(ESPERA_ABRIR_CONVERSA)

    # Cola a imagem e aguarda a tela de pré-visualização.
    copiar_imagem_para_area_transferencia(caminho_convite)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(ESPERA_PREVIA_IMAGEM)

    # Na pré-visualização, o foco fica no campo de legenda.
    copiar_texto_para_area_transferencia(mensagem)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(1)

    # Envia imagem e legenda juntas.
    pyautogui.press("enter")
    time.sleep(ESPERA_APOS_ENVIO)

    fechar_aba_whatsapp()


def executar_disparo(
    evento: dict[str, Any],
    quantidade: int,
    atualizar: AtualizarProgresso,
) -> None:
    evento_id = int(evento["id"])
    caminho_convite = obter_caminho_convite(evento)
    validar_configuracao_disparo(caminho_convite)

    convidados = buscar_pendentes(evento_id, quantidade)
    total = len(convidados)

    atualizar(
        status="executando",
        total=total,
        processados=0,
        enviados=0,
        falhas=0,
        atual="",
        mensagem=(
            "Nenhum convidado pendente de envio."
            if total == 0
            else "Disparo iniciado. Não use o mouse ou o teclado durante os envios."
        ),
    )

    if total == 0:
        atualizar(status="concluido")
        return

    enviados = 0
    falhas = 0

    for indice, convidado in enumerate(convidados, start=1):
        nome = str(convidado.get("nome") or "Convidado").strip()
        atualizar(atual=nome, mensagem=f"Preparando envio para {nome}...")

        try:
            telefone = limpar_telefone(str(convidado.get("telefone") or ""))
            codigo = str(convidado.get("codigo") or "").strip()
            convidado_id = convidado.get("id")

            if not codigo:
                raise ValueError("Convidado sem código RSVP.")

            if convidado_id is None:
                raise ValueError("Convidado sem identificador.")

            enviar_convite_whatsapp(
                telefone=telefone,
                caminho_convite=caminho_convite,
                mensagem=montar_mensagem(
                    nome=nome,
                    codigo=codigo,
                    evento=evento,
                ),
            )

            marcar_enviado(evento_id, int(convidado_id))
            enviados += 1
            mensagem = f"Convite enviado para {nome}."

        except Exception as erro:
            falhas += 1
            mensagem = (
                f"Falha ao enviar para {nome}: "
                f"{type(erro).__name__}: {erro}"
            )

            try:
                fechar_aba_whatsapp()
            except Exception:
                pass

        atualizar(
            processados=indice,
            enviados=enviados,
            falhas=falhas,
            atual=nome,
            mensagem=mensagem,
        )

        if indice < total:
            pausa = random.randint(PAUSA_MINIMA, PAUSA_MAXIMA)
            atualizar(
                mensagem=(
                    f"Aguardando {pausa} segundos antes do próximo envio..."
                )
            )
            time.sleep(pausa)

    atualizar(
        status="concluido",
        atual="",
        mensagem=(
            f"Lote concluído: {enviados} enviado(s) e {falhas} falha(s)."
        ),
    )
