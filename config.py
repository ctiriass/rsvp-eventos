import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

# Carrega especificamente o arquivo .env localizado na raiz do projeto.
# override=True faz o valor do arquivo prevalecer sobre variáveis antigas
# existentes no terminal ou no Windows.
ARQUIVO_ENV = BASE_DIR / ".env"

load_dotenv(
    dotenv_path=ARQUIVO_ENV,
    override=True,
)


UPLOADS_DIR = BASE_DIR / "uploads"
EXPORTACOES_DIR = BASE_DIR / "exportacoes"
PLANILHAS_DIR = BASE_DIR / "planilhas"


BASE_URL = os.getenv(
    "BASE_URL",
    "http://127.0.0.1:5000",
).rstrip("/")


ADMIN_SECRET = os.getenv(
    "ADMIN_SECRET",
    "",
).strip()


SUPABASE_URL = os.getenv(
    "SUPABASE_URL",
    "",
).rstrip("/")


SUPABASE_KEY = os.getenv(
    "SUPABASE_KEY",
    "",
).strip()


MAPS_LINK = os.getenv(
    "MAPS_LINK",
    "",
).strip()


EVENTO_ATIVO_ID = int(
    os.getenv(
        "EVENTO_ATIVO_ID",
        "1",
    )
)


EVENTO_NOME = os.getenv(
    "EVENTO_NOME",
    "Evento",
).strip()


CONVITE_ARQUIVO = os.getenv(
    "CONVITE_ARQUIVO",
    "convite.png",
).strip()


ARQUIVO_CONVIDADOS = Path(
    os.getenv(
        "ARQUIVO_CONVIDADOS",
        str(
            PLANILHAS_DIR
            / "convidados.xlsx"
        ),
    )
)


CAMINHO_CONVITE = Path(
    os.getenv(
        "CAMINHO_CONVITE",
        str(
            UPLOADS_DIR
            / CONVITE_ARQUIVO
        ),
    )
)


LIMITE_DE_ENVIO = int(
    os.getenv(
        "LIMITE_DE_ENVIO",
        "15",
    )
)


PAUSA_MINIMA = int(
    os.getenv(
        "PAUSA_MINIMA",
        "35",
    )
)


PAUSA_MAXIMA = int(
    os.getenv(
        "PAUSA_MAXIMA",
        "60",
    )
)


def validar_configuracao(
    *nomes: str,
) -> None:
    configuracoes = {
        "ADMIN_SECRET": ADMIN_SECRET,
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_KEY": SUPABASE_KEY,
    }

    ausentes = [
        nome
        for nome in nomes
        if not configuracoes.get(nome)
    ]

    if ausentes:
        raise RuntimeError(
            "Variáveis obrigatórias ausentes "
            "no arquivo .env: "
            + ", ".join(ausentes)
        )


def evento_ativo() -> int:
    """
    Retorna temporariamente o evento configurado
    no arquivo .env.
    """

    return EVENTO_ATIVO_ID


def criar_diretorios() -> None:
    """
    Garante que os diretórios utilizados
    pela aplicação existam.
    """

    diretorios = (
        UPLOADS_DIR,
        EXPORTACOES_DIR,
        PLANILHAS_DIR,
    )

    for diretorio in diretorios:
        diretorio.mkdir(
            parents=True,
            exist_ok=True,
        )