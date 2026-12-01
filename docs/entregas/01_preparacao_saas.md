# 1. Início do desenvolvimento com preparação SaaS

## Contexto
O BeautySchedule atende salões de beleza no modelo SaaS: uma mesma aplicação e um mesmo banco para vários salões (tenants).
Cada tabela de negócio tem a coluna `salao_id` (banco e esquema compartilhados).

## O que já está preparado

| Requisito | Como o projeto atende | Onde ver |
|---|---|---|
| Vários salões no mesmo banco | Tabela `saloes` e coluna `salao_id` nas tabelas de negócio | [`02_create_tables.sql`](../../database/02_create_tables.sql) |
| Isolamento no banco | Chaves estrangeiras compostas em `agendamentos` (cliente, serviço e usuário) | [`02_create_tables.sql`](../../database/02_create_tables.sql) |
| Isolamento na aplicação | O salão é definido no servidor e as consultas filtram por ele | [`dependencies.py`](../../backend/app/dependencies.py), [`repositories/`](../../backend/app/repositories) |
| Campos não previstos na entrada | Schemas de entrada usam `extra="forbid"`, que rejeita, por exemplo, `salao_id` | [`schemas.py`](../../backend/app/schemas.py) |
| Configuração fora do código | Variáveis de ambiente e `.env.example` | [Item 3](03_variaveis_no_servico.md) |
| Separação em camadas | Interface, API e regras de negócio, banco de dados | [Arquitetura](../arquitetura_e_modelo_dados.md) |
| Implantação em Linux | Unidade systemd, script de preparação e configuração do Nginx | [`deploy/`](../../deploy) |
| Testes | Suíte Pytest com banco SQLite temporário | [`tests/`](../../backend/tests) |

## O que falta para operar como SaaS real

1. **Autenticação:** hoje o salão e o operador vêm de `DEFAULT_SALAO_ID` e `DEFAULT_USUARIO_ID`. Cada instância atende um salão por vez. O próximo passo é ter login e obter o salão a partir da sessão ou de um token.
2. **Permissões:** definir o que cada cargo pode fazer.
3. **Cadastro de novos salões:** hoje isso depende de inserir dados diretamente no banco.
4. **Planos e cobrança:** não fazem parte desta versão.

A estrutura de dados já considera vários salões. O acesso de vários salões pela mesma instância ainda depende da autenticação.
