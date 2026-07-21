# Changelog

## v2.0.0-alpha1 — Sprint 03A

- `app.py` reduzido à criação e inicialização da aplicação.
- Rotas públicas e administrativas separadas em Blueprints.
- Configuração centralizada em `config.py`.
- Acesso REST ao Supabase centralizado em `supabase_client.py`.
- HTML removido dos arquivos Python e transferido para `templates/`.
- CSS e JavaScript transferidos para `static/`.
- Importador e disparador passaram a reutilizar configuração e cliente Supabase.
- Removida da entrega a antiga estrutura SQLite.
- `requirements.txt` convertido de UTF-16 para UTF-8.
- Acrescentadas dependências ausentes: `python-dotenv` e `pywhatkit`.
- Runtime alterado de Python 3.14 para Python 3.13, versão mais segura para compatibilidade do ecossistema atual.
- Mantidas as URLs e funções existentes do RSVP e do painel.
