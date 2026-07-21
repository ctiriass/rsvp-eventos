import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
ARQUIVO_ENV = BASE_DIR / ".env"

# Em desenvolvimento local, lê o .env. No Render, as variáveis configuradas
# no painel continuam disponíveis normalmente.
load_dotenv(dotenv_path=ARQUIVO_ENV, override=False)

UPLOADS_DIR = BASE_DIR / "uploads"
EXPORTACOES_DIR = BASE_DIR / "exportacoes"
PLANILHAS_DIR = BASE_DIR / "planilhas"

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000").rstrip("/")
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "").strip()
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "").strip().strip('"').strip("'")

# Mantida apenas para os utilitários locais de importação por arquivo.
ARQUIVO_CONVIDADOS = Path(
    os.getenv("ARQUIVO_CONVIDADOS", str(PLANILHAS_DIR / "convidados.xlsx"))
)


def validar_configuracao(*nomes: str) -> None:
    configuracoes = {
        "ADMIN_SECRET": ADMIN_SECRET,
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_KEY": SUPABASE_KEY,
        "BASE_URL": BASE_URL,
    }
    ausentes = [nome for nome in nomes if not configuracoes.get(nome)]
    if ausentes:
        raise RuntimeError(
            "Variáveis obrigatórias ausentes: " + ", ".join(ausentes)
        )


def criar_diretorios() -> None:
    for diretorio in (UPLOADS_DIR, EXPORTACOES_DIR, PLANILHAS_DIR):
        diretorio.mkdir(parents=True, exist_ok=True)
