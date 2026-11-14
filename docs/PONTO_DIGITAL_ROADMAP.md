# Ponto Digital — plano de evolução

## Decisão funcional

- A empresa terá um terminal compartilhado para marcação de ponto.
- O colaborador também poderá consultar seus próprios registros pelo celular e computador.
- O RH continuará com acesso à gestão, conferência, ajustes autorizados e fechamento.
- A marcação do colaborador não deve depender de o RH escolher seu nome e registrar por ele.

## Situação encontrada no código

O módulo já possui registros de entrada, início/fim de intervalo e saída; resumo diário; espelho individual mensal; banco de horas; ajustes administrativos; escalas fixas, personalizadas e 12x36; fechamento e conferência mensal.

A tela atual de “Ponto e frequência” é uma ferramenta administrativa. O lançamento usa a sessão do RH e recebe data/hora do navegador. Ainda não existe autenticação individual vinculada ao cadastro do colaborador nem terminal público/compartilhado com credencial individual. Portanto, o módulo não deve ser anunciado como ponto eletrônico completo ou como solução legalmente homologada.

## Fase 1 — integridade das marcações (iniciada)

- Validar a sequência cronológica dos eventos no servidor.
- Impedir entrada duplicada enquanto houver jornada aberta.
- Impedir início de intervalo sem jornada ativa.
- Impedir fim de intervalo sem início correspondente.
- Impedir saída sem jornada ativa ou durante intervalo.
- Manter o isolamento por empresa e o bloqueio de novas marcações após fechamento.
- Adicionar testes automatizados para sequências válidas e inválidas.

## Fase 2 — terminal compartilhado

1. Criar modo terminal em tela própria, adaptável a computador, tablet e celular.
2. Identificar o colaborador por matrícula/QR e validar um PIN individual.
3. Guardar somente hash do PIN; nunca armazenar ou exibir PIN em texto puro.
4. Aplicar limite de tentativas, bloqueio temporário e proteção contra enumeração de colaboradores.
5. Gerar o horário da marcação no servidor; guardar também o dispositivo/terminal e o usuário responsável pela administração do terminal.
6. Mostrar confirmação clara após cada marcação e limpar automaticamente a identificação da tela.
7. Exigir autenticação administrativa para configurar, ativar ou revogar terminais.

O terminal não deve permitir que qualquer pessoa selecione outro colaborador e marque o ponto sem uma credencial individual.

## Fase 3 — acesso individual do colaborador

- Criar vínculo explícito e único entre uma conta de usuário e o cadastro de colaborador.
- Criar convite/ativação de conta com fluxo seguro de redefinição de senha.
- Permitir consulta somente ao próprio espelho, marcações e saldo.
- Disponibilizar acesso responsivo por celular e computador.
- Não permitir ao colaborador consultar dados de colegas ou executar ações administrativas.

## Fase 4 — solicitações e governança

- Solicitação de correção pelo colaborador com motivo e evidência opcional.
- Aprovação ou rejeição pelo RH, sem sobrescrever a marcação original.
- Trilha de auditoria com autor, data/hora do servidor, motivo e valores anterior/novo.
- Fechamento por competência, bloqueio de alterações silenciosas e reabertura somente com justificativa e auditoria.
- Exportação do espelho individual e relatórios gerenciais.

## Fase 5 — validação operacional e legal

- Testar jornadas fixas, personalizadas, 12x36, turnos noturnos, virada de mês/ano, intervalos e marcações incompletas.
- Validar regras de banco de horas, tolerâncias, intervalos e horas extras com a política da empresa e assessoria trabalhista.
- Avaliar requisitos aplicáveis de registro eletrônico de ponto, comprovantes, integridade, retenção e documentação antes de qualquer uso como sistema oficial.
- Testar em ambiente de homologação antes de produção.

## Critérios mínimos para liberar o terminal

- PIN armazenado com hash e nunca retornado pela API.
- Rate limit e bloqueio temporário testados.
- Horário gerado no servidor.
- Uma credencial não consegue marcar por outro colaborador.
- Empresa, colaborador e terminal sempre validados no mesmo tenant.
- Auditoria e testes automatizados aprovados.
- Build frontend, testes backend e publicação de homologação confirmados.

## Observação sobre publicação

Os commits da Fase 1 foram gravados diretamente em `main`. A consulta ao status do commit não retornou verificações nem execuções de workflow; isso não comprova aprovação dos testes ou publicação. Não foram alterados dados de empresas nem bancos de dados.
