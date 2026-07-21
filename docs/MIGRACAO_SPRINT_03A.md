# Migração — Sprint 03A

## Antes de começar

Faça uma cópia completa da pasta atual. Não apague seu `.env`.

## Método recomendado

1. Feche o Flask, o painel local e qualquer terminal do projeto.
2. Renomeie a pasta atual para `rsvp-eventos-backup`.
3. Extraia esta entrega como a nova pasta `rsvp-eventos`.
4. Copie **somente o arquivo `.env`** da pasta antiga para a raiz da nova.
5. Crie novamente o ambiente virtual e instale as dependências.

## APAGAR da estrutura antiga

Estes itens não fazem parte da nova versão:

- `venv/` — deve ser recriado; nunca deve ser transportado ou enviado ao GitHub.
- `PyWhatKit_DB.txt` — arquivo temporário gerado pelo PyWhatKit.
- `amelia90` — arquivo vazio/sem função identificada.
- `models.py` — código antigo de banco SQLite, substituído pelo Supabase.
- `painel_local.py` — painel antigo baseado em SQLite e caminhos fixos do computador.
- `gerar_planilha_disparo.py` — código antigo baseado em SQLite.
- `LEIA-ME-SPRINT-2.txt` — substituído pela documentação desta Sprint.

## SUBSTITUIR

- `app.py`
- `importador.py`
- `disparador_whatsapp.py`
- `requirements.txt`
- `.gitignore`
- `.env.example`
- `Procfile`
- `render.yaml`
- `runtime.txt`

## CRIAR

- `config.py`
- `supabase_client.py`
- `routes/`
- `services/`
- `templates/`
- `static/`
- `docs/`

## MANTER

- `.env` real, sem compartilhá-lo.
- `uploads/convite.png`.
- `planilhas/convidados.xlsx`.
- histórico Git da pasta original, caso prefira aplicar esta entrega sobre o repositório atual.

## Comandos no Windows

```bat
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
py app.py
```

## URLs para teste

- Página inicial: `http://127.0.0.1:5000`
- Painel: `http://127.0.0.1:5000/admin/VALOR_DO_ADMIN_SECRET`
- RSVP: abra um link real exibido em “Ver links dos convidados”.
