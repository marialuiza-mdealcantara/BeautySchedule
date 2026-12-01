# 5. Gerenciamento de sessão, autenticação e autorização

## Autenticação (quem é o usuário)
- Login por e-mail e senha em `POST /api/auth/login`.
- O banco guarda somente o hash da senha (`scrypt`, com salt por usuário).
- Não há senha padrão no repositório. Os hashes dos dados de exemplo não permitem login.
- A mensagem de erro não informa se o e-mail existe.
- A partir da 6ª tentativa sem sucesso em 15 minutos, para o mesmo e-mail e endereço de origem, a API responde `429`. Um login correto zera a contagem.
- Se o mesmo e-mail e a mesma senha servirem para mais de um salão, o login é recusado. Use e-mails ou senhas diferentes.

## Sessão
| Aspecto | Como funciona |
|---|---|
| Armazenamento | Tabela `sessoes`, compartilhada pelos processos do serviço. Guarda o SHA-256 do token |
| Cookie | `bs_session`, com `HttpOnly`, `SameSite=Strict` e `Secure` fora de desenvolvimento e testes |
| Inatividade | Expira após 30 minutos (`SESSION_IDLE_MINUTES`) |
| Duração máxima | 8 horas (`SESSION_MAX_MINUTES`) |
| Logout | `POST /api/auth/logout` apaga a sessão no servidor |
| Troca de senha | Encerra as sessões do usuário |
| Usuário ou salão desativado | A sessão deixa de ser aceita |
| CSRF | Operações de escrita com sessão exigem o cabeçalho `X-CSRF-Token` |

A interface obtém o token CSRF no login ou em `GET /api/auth/me`. Quando a API responde `401`, ela volta para a tela de login.

## Autorização (o que o usuário pode fazer)
Os perfis foram definidos nesta implementação. O campo `cargo` é apenas descritivo; o acesso é controlado por `perfil`.

| Ação | Gestor | Atendente |
|---|---|---|
| Clientes, agenda e agendamentos | Sim | Sim |
| Consultar serviços (com preço) | Sim | Sim |
| Cadastrar, editar, inativar e reativar serviços | Sim | Não |
| Relatórios, Dashboard e total de receita prevista do dia | Sim | Não |

O Atendente continua vendo o valor de cada serviço e agendamento.
A API verifica a permissão e responde `403`; esconder botões na interface é só um complemento.
O salão e o usuário vêm da sessão, nunca de dados enviados pelo navegador.

## Definir senhas
Os usuários precisam já existir no banco. Na pasta do projeto, com o ambiente virtual ativo:

```bash
python -m backend.app.gerenciar definir-senha --salao 1 --email camila@studiobelle.com.br
python -m backend.app.gerenciar definir-senha --salao 1 --email juliana@studiobelle.com.br
```

Nos dados de exemplo, Camila e Renata são Gestoras e Juliana é Atendente.
Para mudar um perfil, acrescente `--perfil GESTOR` ou `--perfil ATENDENTE` (o comando também redefine a senha).

## Fluxo da sessão

```mermaid
sequenceDiagram
    actor U as Usuário
    participant UI as Interface
    participant API as API FastAPI
    participant DB as Banco de dados
    U->>UI: E-mail e senha
    UI->>API: POST /api/auth/login
    API->>DB: Conta a tentativa e busca o usuário
    API->>API: Confere o hash da senha
    API->>DB: Cria a sessão
    API-->>UI: Cookie de sessão e token CSRF
    UI->>API: Requisição com cookie (e token CSRF na escrita)
    API->>DB: Valida a sessão, o usuário e o salão
    alt Sessão válida e perfil permitido
        API-->>UI: Resposta
    else Sessão ausente ou expirada
        API-->>UI: 401
    else Sem permissão ou CSRF inválido
        API-->>UI: 403
    end
    U->>UI: Sair
    UI->>API: POST /api/auth/logout
    API->>DB: Apaga a sessão
```

## Testes
- Automatizados: [`test_autenticacao.py`](../../backend/tests/test_autenticacao.py), executados com SQLite.
- Verificação manual durante o desenvolvimento: scripts SQL, login, permissões, bloqueio e logout em MySQL **8.0**. A versão 8.4 e uma VM não foram testadas.

## Limitações
- Não há tela para cadastrar usuários, trocar a própria senha ou recuperar senha.
- O bloqueio por tentativas considera o par e-mail e origem; não substitui um limite geral de requisições no Nginx.
- Em um servidor online é necessário HTTPS.
