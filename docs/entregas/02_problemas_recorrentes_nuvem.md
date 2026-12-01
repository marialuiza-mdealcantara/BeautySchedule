# 2. Problemas recorrentes em nuvem

Problemas comuns em aplicações em nuvem e a situação de cada um no BeautySchedule, conforme o código e os arquivos de implantação do repositório.
Configurações feitas diretamente em um servidor não aparecem aqui.

| Problema | Impacto | Situação no projeto | Como tratar |
|---|---|---|---|
| Concorrência | Dois atendimentos no mesmo horário | O conflito é verificado antes da gravação, sem trava (ver abaixo) | Verificar e gravar na mesma transação, com trava |
| Acesso indevido | Exposição e alteração de dados de clientes | Há login, sessão e perfis ([detalhes](05_autenticacao_autorizacao.md)) | Usar senhas fortes e HTTPS; acrescentar um limite geral de requisições |
| Vazamento entre tenants | Um salão vê dados de outro | Há filtro por `salao_id` e chaves compostas | Manter o filtro em novas consultas e testar o isolamento |
| Tráfego sem criptografia | Dados podem ser interceptados | O arquivo do Nginx configura apenas a porta 80 (HTTP) | Configurar HTTPS com certificado |
| Porta da aplicação exposta | Acesso direto, sem passar pelo Nginx | O padrão `APP_HOST=0.0.0.0` escuta em todas as interfaces | Com Nginx, usar `APP_HOST=127.0.0.1` e restringir o firewall |
| Segredos expostos | Acesso indevido ao banco | A senha vem do ambiente, o `.gitignore` e o script de preparação tratam o `.env` à parte | Usar senha forte, permissão `600` e nunca versionar o `.env` |
| Configuração errada | Produção usando o banco local | Sem `DB_ENGINE`, o padrão é `sqlite` | Definir `DB_ENGINE=mysql` e conferir em `/api/health` |
| Falha do processo | Sistema fora do ar | systemd com `Restart=on-failure` | Monitorar e alertar |
| Falha não detectada | API parece saudável com o banco parado | `/api/health` não consulta o banco | Incluir uma consulta simples na verificação |
| Perda de dados | Perda de clientes e agenda | Não há rotina de backup no repositório | Agendar backup (ex.: `mysqldump`) e testar a restauração |
| Ponto único de falha | A queda da VM derruba o sistema | A implantação descrita usa uma VM Ubuntu | Banco gerenciado, mais de uma instância e balanceador |
| Escala | Lentidão com muitos acessos | 2 processos; uma conexão nova por requisição que usa o banco | Medir a carga e avaliar um conjunto de conexões (pool) |
| Observabilidade | Dificuldade para investigar erros | Saída enviada ao `journal` | Registrar erros com detalhes no servidor e criar métricas |
| Versões diferentes | Ambiente novo se comporta de outro modo | `requirements.txt` usa faixas de versão | Fixar as versões testadas |

## Caso verificado: agendamento duplicado

A criação de um agendamento tem duas etapas separadas: consultar conflitos e inserir.

**Teste feito:** com SQLite temporário, duas execuções simultâneas do serviço de agendamento pediram o mesmo horário.
Uma barreira no código de teste fez as duas esperarem depois da consulta de conflito.
**Resultado:** os dois agendamentos foram criados.

O teste força a pior ordem de execução. Ele mostra que a falha é possível, não com que frequência ocorre.
Não foi testado com MySQL. O reagendamento segue a mesma sequência de verificar e depois gravar, mas não foi testado.

**Correção sugerida (ainda não implementada):** no MySQL, abrir uma transação, travar uma linha comum às requisições concorrentes
(por exemplo, a do salão, com `SELECT ... FOR UPDATE`), consultar o conflito, inserir e só então confirmar.
Uma trava apenas na memória do Python não basta, porque o serviço usa 2 processos.
