# 4. Desenho do fluxo de dados

## Visão geral (contexto)

```mermaid
flowchart LR
    C["Cliente do salão"] -- "pedido por telefone, WhatsApp ou presencial" --> E["Equipe do salão"]
    E -- "clientes, serviços, agendamentos e filtros" --> S(("BeautySchedule"))
    S -- "agenda, histórico, relatórios e mensagens" --> E
```

O contato com o cliente acontece fora do sistema. Não há integração com o WhatsApp.

## Processos e armazenamentos (nível 1)

```mermaid
flowchart LR
    E["Equipe do salão"]
    P1("1. Gerenciar clientes")
    P2("2. Gerenciar serviços")
    P3("3. Gerenciar agendamentos e agenda")
    P4("4. Gerar relatórios (Gestor)")
    P0("0. Autenticar e controlar o acesso")
    D5[("Usuários")]
    D6[("Sessões")]
    D7[("Tentativas de login")]
    D1[("Clientes")]
    D2[("Serviços")]
    D3[("Agendamentos")]
    D4[("Horários de funcionamento")]

    E -- "e-mail e senha" --> P0
    P0 -- "sessão ou erro" --> E
    D5 -- "credenciais e perfil" --> P0
    P0 <-- "dados da sessão" --> D6
    P0 <-- "contagem" --> D7
    E <--> P1
    E <--> P2
    E <--> P3
    E <--> P4
    P1 <--> D1
    D3 -- "histórico do cliente" --> P1
    P2 <--> D2
    P3 <--> D3
    D1 --> P3
    D2 --> P3
    D4 --> P3
    D1 --> P4
    D2 --> P4
    D3 --> P4
```

Os processos 1 a 4 exigem uma sessão validada pelo processo 0. Veja o [fluxo da sessão](05_autenticacao_autorizacao.md).
As tabelas `saloes` e `usuarios` fornecem os dados do salão e do operador exibidos na interface.

## Caminho entre as camadas

```mermaid
flowchart LR
    UI["Navegador (HTML e JavaScript)"] <-- "HTTP e JSON" --> R["Rotas FastAPI e validação"]
    R <--> SV["Regras de negócio"]
    SV <--> RP["Repositórios (SQL)"]
    RP <--> DB[("MySQL ou SQLite")]
```

Algumas rotas, como as do salão, consultam o repositório diretamente.
O Nginx é opcional e fica entre o navegador e a API.

## Exemplo: criar um agendamento

```mermaid
sequenceDiagram
    actor E as Equipe
    participant UI as Interface
    participant API as API FastAPI
    participant S as Serviço de agendamento
    participant DB as Banco de dados
    E->>UI: Informa cliente, serviço, data e hora
    UI->>API: POST /api/agendamentos
    API->>API: Valida sessão, CSRF e entrada, e obtém o salão da sessão
    API->>S: Envia os dados validados
    S->>DB: Consulta cliente e serviço do salão
    DB-->>S: Dados, duração e preço
    S->>S: Calcula o horário final
    S->>DB: Consulta expediente e conflitos
    DB-->>S: Resultado
    alt Todas as regras atendidas
        S->>DB: Grava o agendamento
        S-->>API: Agendamento criado
        API-->>UI: 201 Created
    else Alguma regra não atendida
        S-->>API: Erro de domínio
        API-->>UI: Mensagem de erro
    end
```

O diagrama resume o fluxo: o serviço para na primeira regra que falhar. O acesso ao banco passa pelos repositórios.
A consulta de conflito e a gravação são etapas separadas: veja o [item 2](02_problemas_recorrentes_nuvem.md).
