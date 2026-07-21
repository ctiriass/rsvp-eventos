# Checklist de testes

- [ ] `py app.py` inicia sem erro.
- [ ] A página inicial abre.
- [ ] O painel abre usando o valor real de `ADMIN_SECRET`.
- [ ] O painel mostra os convidados do evento ativo.
- [ ] “Ver links dos convidados” abre corretamente.
- [ ] Um link RSVP real mostra o convite.
- [ ] O formulário permite adicionar participantes até o limite.
- [ ] Uma confirmação de teste é gravada no Supabase.
- [ ] A confirmação aparece no painel.
- [ ] Alterar limite funciona.
- [ ] Limpar confirmação funciona.
- [ ] Exportar Excel baixa o arquivo.
- [ ] `py importador.py` abre as duas opções.
- [ ] O disparador encontra os convidados pendentes antes de qualquer envio real.
- [ ] Após os testes, commit na branch `develop`.
