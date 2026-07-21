# RSVP Eventos — Projeto Web

Aplicação Flask destinada ao Render. Esta versão contém painel administrativo,
gestão de eventos, importação, exportação e páginas públicas de RSVP.

O envio pelo WhatsApp foi separado para o projeto `rsvp-eventos-disparador`.
O botão **Disparar WhatsApp** do painel apenas orienta a abrir o aplicativo local.

## Variáveis obrigatórias

- `BASE_URL`: URL pública do serviço no Render, sem barra final.
- `ADMIN_SECRET`: segredo usado nas rotas administrativas.
- `SUPABASE_URL`: endereço do projeto Supabase.
- `SUPABASE_KEY`: chave usada pela API REST.

## Execução local

```bat
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py
```

## Render

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

> A pasta `uploads` do Render é efêmera. Para uso permanente das imagens,
> configure um Persistent Disk ou, em uma etapa futura, mova os arquivos para
> um armazenamento como Supabase Storage.
