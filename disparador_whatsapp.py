import re
import time
import random
import requests
import pywhatkit

BASE_URL = "https://amelia90.onrender.com"
CAMINHO_CONVITE = r"C:\Projetos\amelia90\uploads\convite.png"

SUPABASE_URL = "https://oqfokoxdnwvfbkvzeqew.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9xZm9rb3hkbnd2ZmJrdnplcWV3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODA2MDc5NDEsImV4cCI6MjA5NjE4Mzk0MX0.JuC0RPkYZlUJM7itCVOAQCV_-XFv2v2ZkOVqeMe3Q-c"

LIMITE_DE_ENVIO = 15


def headers():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json"
    }


def limpar_telefone(telefone):
    numeros = re.sub(r"\D", "", str(telefone))

    if numeros.startswith("55"):
        return "+" + numeros

    return "+55" + numeros


def buscar_convidados():
    url = (
        f"{SUPABASE_URL}/rest/v1/convidados"
        f"?select=id,nome,telefone,codigo"
        f"&whatsapp_enviado=eq.false"
        f"&order=nome.asc"
        f"&limit={LIMITE_DE_ENVIO}"
    )

    resposta = requests.get(
        url,
        headers=headers()
    )

    resposta.raise_for_status()

    return resposta.json()


def marcar_como_enviado(convidado_id):
    url = (
        f"{SUPABASE_URL}/rest/v1/convidados"
        f"?id=eq.{convidado_id}"
    )

    dados = {
        "whatsapp_enviado": True
    }

    resposta = requests.patch(
        url,
        json=dados,
        headers=headers()
    )

    resposta.raise_for_status()


def montar_mensagem(nome, codigo):
    link = f"{BASE_URL}/rsvp/{codigo}"

    return f"""Olá, {nome}!

É com muita alegria que convidamos você para a comemoração dos 90 anos da Dona Amélia.

Sua presença será muito especial para nós.

Para confirmar sua presença e informar os nomes dos participantes, acesse o link abaixo:

{link}

Os nomes informados serão encaminhados ao cerimonial para análise e validação.

Aguardamos você!
"""


def enviar_convites():
    convidados = buscar_convidados()

    print(f"Total de convidados neste lote: {len(convidados)}")

    if not convidados:
        print("Nenhum convidado pendente de envio.")
        return

    for convidado in convidados:

        convidado_id = convidado["id"]
        nome = convidado["nome"]
        telefone = convidado["telefone"]
        codigo = convidado["codigo"]

        telefone_formatado = limpar_telefone(telefone)
        mensagem = montar_mensagem(nome, codigo)

        print("----------------------------------------")
        print(f"Enviando para: {nome}")
        print(f"Telefone: {telefone_formatado}")
        print(f"Link: {BASE_URL}/rsvp/{codigo}")

        try:

            pywhatkit.sendwhats_image(
                receiver=telefone_formatado,
                img_path=CAMINHO_CONVITE,
                caption=mensagem,
                wait_time=25,
                tab_close=True,
                close_time=5
            )

            marcar_como_enviado(convidado_id)

            print(f"Enviado e marcado no Supabase: {nome}")

        except Exception as erro:

            print(f"Erro ao enviar para {nome}: {erro}")
            print("Este convidado NÃO foi marcado como enviado.")

        pausa = random.randint(35, 60)

        print(f"Aguardando {pausa} segundos...")
        time.sleep(pausa)

    print("Lote concluído!")


if __name__ == "__main__":
    enviar_convites()