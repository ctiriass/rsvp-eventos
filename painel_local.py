import tkinter as tk
from tkinter import filedialog, messagebox
import sqlite3
import pandas as pd
import random
import string
import re
import time
import subprocess
import pywhatkit

BASE_URL = "https://amelia90.onrender.com"
BANCO = "banco/amelia90.db"
CONVITE = r"C:\Projetos\amelia90\uploads\convite.png"


def conectar():
    return sqlite3.connect(BANCO)


def gerar_codigo():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


def limpar_telefone(telefone):
    numeros = re.sub(r"\D", "", str(telefone))
    if numeros.startswith("55"):
        return "+" + numeros
    return "+55" + numeros


def preparar_coluna_whatsapp():
    con = conectar()
    cur = con.cursor()

    cur.execute("PRAGMA table_info(convidados)")
    colunas = [c[1] for c in cur.fetchall()]

    if "whatsapp_enviado" not in colunas:
        cur.execute("ALTER TABLE convidados ADD COLUMN whatsapp_enviado INTEGER DEFAULT 0")

    con.commit()
    con.close()


def importar_planilha():
    arquivo = filedialog.askopenfilename(
        title="Selecione a planilha de convidados",
        filetypes=[("Planilhas Excel", "*.xlsx")]
    )

    if not arquivo:
        return

    try:
        df = pd.read_excel(arquivo)

        con = conectar()
        cur = con.cursor()

        cur.execute("DELETE FROM participantes")
        cur.execute("DELETE FROM confirmacoes")
        cur.execute("DELETE FROM convidados")

        try:
            cur.execute("DELETE FROM sqlite_sequence WHERE name='participantes'")
            cur.execute("DELETE FROM sqlite_sequence WHERE name='confirmacoes'")
            cur.execute("DELETE FROM sqlite_sequence WHERE name='convidados'")
        except:
            pass

        for _, linha in df.iterrows():
            nome = str(linha["CONTATO"]).strip()
            telefone = str(linha["TELEFONE"]).strip()

            try:
                limite = int(linha["LIMITE"])
            except:
                limite = 1

            if not nome or nome.lower() == "nan":
                continue

            codigo = gerar_codigo()

            cur.execute("""
                INSERT INTO convidados
                (codigo, nome, telefone, limite, respondeu)
                VALUES (?, ?, ?, ?, 0)
            """, (codigo, nome, telefone, limite))

        con.commit()
        con.close()

        messagebox.showinfo(
            "Sucesso",
            "Planilha importada com sucesso!\n\nAgora clique em:\nPublicar banco no GitHub/Render"
        )

    except Exception as e:
        messagebox.showerror("Erro", str(e))


def montar_mensagem(nome, codigo):
    link = f"{BASE_URL}/rsvp/{codigo}"

    return f"""Olá, {nome}!

É com muita alegria que convidamos você para a comemoração dos 90 anos da Dona Amélia.

Sua presença será muito especial para nós.

Para confirmar sua presença e informar os nomes dos participantes, acesse o link abaixo:

{link}

Os nomes informados serão encaminhados ao cerimonial para análise e validação.

Aguardamos você!"""


def gerar_planilha_disparo():
    try:
        con = conectar()
        cur = con.cursor()

        cur.execute("""
            SELECT nome, telefone, codigo, limite
            FROM convidados
            ORDER BY nome
        """)

        dados = cur.fetchall()
        con.close()

        linhas = []

        for nome, telefone, codigo, limite in dados:
            link = f"{BASE_URL}/rsvp/{codigo}"

            linhas.append({
                "Nome": nome,
                "Telefone": telefone,
                "Código": codigo,
                "Limite": limite,
                "Link RSVP": link,
                "Mensagem WhatsApp": montar_mensagem(nome, codigo)
            })

        df = pd.DataFrame(linhas)
        caminho = "exportacoes/disparo_whatsapp.xlsx"
        df.to_excel(caminho, index=False)

        messagebox.showinfo("Sucesso", f"Planilha gerada:\n{caminho}")

    except Exception as e:
        messagebox.showerror("Erro", str(e))


def publicar_banco():
    confirmar = messagebox.askyesno(
        "Publicar banco",
        "Deseja enviar o banco atualizado para o GitHub?\n\nDepois será necessário fazer Manual Deploy no Render."
    )

    if not confirmar:
        return

    try:
        comandos = [
            ["git", "add", "banco/amelia90.db"],
            ["git", "commit", "-m", "Atualiza banco de convidados"],
            ["git", "push"]
        ]

        resultado_final = ""

        for comando in comandos:
            resultado = subprocess.run(
                comando,
                capture_output=True,
                text=True,
                shell=True
            )

            resultado_final += f"\n> {' '.join(comando)}\n"
            resultado_final += resultado.stdout
            resultado_final += resultado.stderr

        messagebox.showinfo(
            "Concluído",
            "Banco enviado ao GitHub.\n\nAgora vá ao Render e clique em:\nManual Deploy → Deploy latest commit"
        )

    except Exception as e:
        messagebox.showerror("Erro ao publicar", str(e))


def enviar_lote():
    preparar_coluna_whatsapp()

    try:
        limite_lote = int(entrada_lote.get())
    except:
        limite_lote = 1

    if limite_lote < 1:
        limite_lote = 1

    confirmar = messagebox.askyesno(
        "Confirmar envio",
        f"Deseja enviar agora {limite_lote} convite(s) pelo WhatsApp?"
    )

    if not confirmar:
        return

    con = conectar()
    cur = con.cursor()

    cur.execute("""
        SELECT id, nome, telefone, codigo
        FROM convidados
        WHERE whatsapp_enviado = 0 OR whatsapp_enviado IS NULL
        ORDER BY nome
        LIMIT ?
    """, (limite_lote,))

    convidados = cur.fetchall()
    con.close()

    if not convidados:
        messagebox.showinfo("Aviso", "Não há convidados pendentes de envio.")
        return

    for convidado_id, nome, telefone, codigo in convidados:
        telefone_formatado = limpar_telefone(telefone)
        mensagem = montar_mensagem(nome, codigo)

        try:
            pywhatkit.sendwhats_image(
                receiver=telefone_formatado,
                img_path=CONVITE,
                caption=mensagem,
                wait_time=25,
                tab_close=True,
                close_time=5
            )

            con = conectar()
            cur = con.cursor()
            cur.execute("""
                UPDATE convidados
                SET whatsapp_enviado = 1
                WHERE id = ?
            """, (convidado_id,))
            con.commit()
            con.close()

            time.sleep(random.randint(35, 60))

        except Exception as e:
            messagebox.showerror("Erro no envio", f"Erro ao enviar para {nome}:\n{e}")
            return

    messagebox.showinfo("Concluído", "Lote enviado com sucesso!")


def resetar_envios():
    confirmar = messagebox.askyesno(
        "Resetar envios",
        "Deseja marcar todos os convidados como NÃO enviados?"
    )

    if not confirmar:
        return

    preparar_coluna_whatsapp()

    con = conectar()
    cur = con.cursor()
    cur.execute("UPDATE convidados SET whatsapp_enviado = 0")
    con.commit()
    con.close()

    messagebox.showinfo("Sucesso", "Status de envio resetado.")


janela = tk.Tk()
janela.title("Painel Local - RSVP Amélia 90")
janela.geometry("500x430")

titulo = tk.Label(
    janela,
    text="Painel Local - 90 Anos da Amélia",
    font=("Arial", 16, "bold")
)
titulo.pack(pady=15)

btn_importar = tk.Button(
    janela,
    text="1. Importar planilha de convidados",
    width=45,
    height=2,
    command=importar_planilha
)
btn_importar.pack(pady=5)

btn_publicar = tk.Button(
    janela,
    text="2. Publicar banco no GitHub/Render",
    width=45,
    height=2,
    command=publicar_banco
)
btn_publicar.pack(pady=5)

btn_planilha = tk.Button(
    janela,
    text="3. Gerar planilha de disparo",
    width=45,
    height=2,
    command=gerar_planilha_disparo
)
btn_planilha.pack(pady=5)

frame_lote = tk.Frame(janela)
frame_lote.pack(pady=10)

tk.Label(frame_lote, text="Quantidade por lote:").pack(side=tk.LEFT)

entrada_lote = tk.Entry(frame_lote, width=5)
entrada_lote.insert(0, "1")
entrada_lote.pack(side=tk.LEFT, padx=5)

btn_enviar = tk.Button(
    janela,
    text="4. Enviar lote pelo WhatsApp",
    width=45,
    height=2,
    command=enviar_lote
)
btn_enviar.pack(pady=5)

btn_resetar = tk.Button(
    janela,
    text="Resetar status de envio WhatsApp",
    width=45,
    height=2,
    command=resetar_envios
)
btn_resetar.pack(pady=5)

info = tk.Label(
    janela,
    text="Fluxo ideal: importar → publicar → deploy no Render → disparar WhatsApp.",
    fg="gray"
)
info.pack(pady=10)

janela.mainloop()