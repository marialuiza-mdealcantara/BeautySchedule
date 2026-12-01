# 3. Operação com variáveis no serviço

As configurações ficam fora do código. Assim, o mesmo código roda em ambientes diferentes.

## Fluxo da configuração
1. O systemd aplica os padrões `Environment=` da unidade [`beautyschedule.service`](../../deploy/beautyschedule.service).
2. Em seguida, `EnvironmentFile=/opt/beautyschedule/.env` carrega o `.env`, que tem prioridade sobre esses padrões.
3. O systemd substitui `${APP_HOST}` e `${APP_PORT}` no comando que inicia o Uvicorn.
4. A aplicação lê as demais variáveis em [`config.py`](../../backend/app/config.py).

Na execução manual com `uvicorn`, `APP_HOST` e `APP_PORT` do `.env` **não** mudam o endereço nem a porta: use `--host` e `--port`.

## Variáveis

| Variável | Padrão no código | Função |
|---|---|---|
| `APP_ENV` | `development` | Nome do ambiente, exibido em `/api/health` |
| `APP_HOST` | `0.0.0.0` | Endereço em que o serviço systemd escuta |
| `APP_PORT` | `8000` | Porta usada pelo serviço systemd |
| `APP_DEBUG` | `true` | É lida, mas não altera o comportamento atual |
| `CORS_ORIGINS` | `http://127.0.0.1:8000,http://localhost:8000` | Origens liberadas no CORS, separadas por vírgula |
| `DB_ENGINE` | `sqlite` | `mysql` usa MySQL; use `sqlite` para o banco local |
| `DB_HOST` | `127.0.0.1` | Servidor MySQL |
| `DB_PORT` | `3306` | Porta do MySQL |
| `DB_NAME` | `beauty_schedule` | Nome do banco MySQL |
| `DB_USER` | `beauty_user` | Usuário do MySQL |
| `DB_PASSWORD` | vazio | Senha do MySQL (segredo) |
| `SQLITE_PATH` | `backend/beauty_schedule_local.db`, na pasta do projeto | Arquivo do SQLite |
| `SESSION_IDLE_MINUTES` | `30` | Minutos de inatividade até a sessão expirar |
| `SESSION_MAX_MINUTES` | `480` | Duração máxima da sessão, em minutos |
| `SESSION_COOKIE_SECURE` | Automático | `true` exige HTTPS. Sem valor: `false` em `development` e `testing`, `true` nos demais ambientes |

## Operação na VM

```bash
sudo nano /opt/beautyschedule/.env             # alterar valores
sudo systemctl restart beautyschedule          # aplicar
sudo systemctl status beautyschedule           # conferir o serviço
journalctl -u beautyschedule -n 50 --no-pager  # ver os registros
curl http://127.0.0.1:8000/api/health          # ajuste a porta se tiver mudado
```

Quem já instalou a versão anterior deve primeiro seguir a [atualização de instalação existente](../implantacao_ubuntu_e_xml.md) (banco e senhas). Para gerar e copiar a unidade nova:

```bash
# na pasta do repositório atualizado
bash deploy/setup_ubuntu.sh
sudo cp /opt/beautyschedule/deploy/beautyschedule.service.rendered /etc/systemd/system/beautyschedule.service
sudo systemctl daemon-reload
sudo systemctl restart beautyschedule
```

## Exemplos
- **Encurtar a sessão:** `SESSION_IDLE_MINUTES=10`, depois reiniciar.
- **Usar com Nginx:** `APP_HOST=127.0.0.1`.
- **Mudar a porta:** alterar `APP_PORT` e também o `proxy_pass` em [`nginx-beautyschedule.conf`](../../deploy/nginx-beautyschedule.conf), se usar Nginx.
  O arquivo XML de proposta continua com a porta 8000.

## Cuidados
Não envie o `.env` ao GitHub. Proteja o arquivo com `chmod 600` e troque a senha de exemplo.
