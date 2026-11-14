# Ponto Digital — plano de evolução

## Decisão funcional confirmada

- A empresa terá um terminal compartilhado, autenticado pelo acesso da própria empresa.
- O colaborador informará sua matrícula; não haverá PIN individual.
- Após localizar o cadastro, o terminal mostrará as opções de marcação: entrada, início do intervalo, retorno do intervalo e saída.
- Para concluir cada marcação, o colaborador tirará uma fotografia pela câmera do dispositivo.
- A fotografia ficará vinculada à marcação como evidência visual, com armazenamento privado e acesso restrito.
- O horário oficial será gerado pelo servidor, não pelo relógio do dispositivo.
- O terminal será responsivo para computador, tablet e celular.
- O colaborador também poderá consultar seus próprios registros pelo celular e computador, em uma etapa separada.
- O RH continuará com acesso à gestão, conferência, ajustes autorizados e fechamento.

### Limite de segurança da identificação por matrícula

A matrícula identifica o cadastro, mas pode ser digitada por outra pessoa. A fotografia documenta visualmente o momento da marcação, mas não prova sozinha a identidade civil do titular. O sistema não fará reconhecimento facial automático nem exigirá PIN, conforme decisão funcional. A empresa deverá controlar fisicamente o acesso ao terminal e tratar as fotografias como dados pessoais, com finalidade, acesso, retenção e descarte definidos conforme a LGPD.

## Situação encontrada no código

O módulo já possui registros de entrada, início/fim de intervalo e saída; resumo diário; espelho individual mensal; banco de horas; ajustes administrativos; escalas fixas, personalizadas e 12x36; fechamento e conferência mensal.

A tela atual de “Ponto e frequência” é uma ferramenta administrativa. O lançamento usa a sessão do RH e recebe data/hora do navegador. Ainda não existe terminal compartilhado com captura de fotografia nem portal individual do colaborador. Portanto, o módulo não deve ser anunciado como ponto eletrônico completo ou como solução legalmente homologada.

## Fase 1 — integridade das marcações (iniciada)

- Validar a sequência cronológica dos eventos no servidor.
- Impedir entrada duplicada enquanto houver jornada aberta.
- Impedir início de intervalo sem jornada ativa.
- Impedir fim de intervalo sem início correspondente.
- Impedir saída sem jornada ativa ou durante intervalo.
- Manter o isolamento por empresa e o bloqueio de novas marcações após fechamento.
- Adicionar testes automatizados para sequências válidas e inválidas.

## Fase 2 — terminal compartilhado com fotografia (implementação inicial na main)

Implementado no código nesta etapa: identificação por matrícula na sessão autenticada da empresa; retorno do nome e das opções de eventos compatíveis com a sequência; envio multipart com foto obrigatória; validação do arquivo por conteúdo/formato/dimensões; horário gerado no servidor; gravação associada à empresa e ao colaborador; limite de 30 requisições por minuto; consulta da foto apenas por endpoint autenticado do RH, com auditoria e cabeçalhos sem cache. A interface React ganhou o modo quiosque isolado (sem menu administrativo), aberto pelo RH na tela de Ponto e frequência; encerrar o terminal finaliza a sessão da empresa. O RH também pode usar o botão “Ver foto” nas marcações do dia.

Atenção: em produção, o endpoint recusa gravar fotos enquanto o armazenamento privado S3-compatível não estiver configurado. Para Render, deve ser configurado um bucket privado no Cloudflare R2 (ou S3 compatível), com as variáveis de ambiente documentadas em `backend/config/settings.py`. O terminal ainda depende de migração do banco, configuração do bucket e validação do build/testes antes da liberação.

1. Criar modo terminal em tela própria, adaptável a computador, tablet e celular.
2. Exigir autenticação da empresa/terminal antes de permitir marcações.
3. Localizar o colaborador pela matrícula, sem PIN individual.
4. Exibir somente as opções de evento permitidas pela sequência atual da jornada.
5. Solicitar captura de fotografia pela câmera antes de concluir a marcação; permitir nova captura se a foto não ficar adequada.
6. Enviar a imagem diretamente ao backend por conexão segura, validar tipo e tamanho e armazená-la em serviço privado de objetos (por exemplo, R2 privado), nunca em pasta pública ou filesystem efêmero do servidor.
7. Associar a foto ao registro de ponto e guardar metadados mínimos: horário do servidor, colaborador, empresa, terminal e referência segura do arquivo.
8. Não expor URL pública da fotografia; disponibilizar visualização apenas a perfis autorizados, com trilha de auditoria.
9. Aplicar proteção contra tentativas automatizadas de descoberta de matrículas, mensagens que não revelem dados desnecessários e limites de requisição.
10. Mostrar confirmação clara após cada marcação e limpar automaticamente a matrícula e a imagem da tela.
11. Exigir autenticação administrativa para configurar, ativar ou revogar terminais.

A fotografia será evidência visual, não reconhecimento facial nem prova biométrica de identidade. Não haverá comparação automática de rostos.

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

## Fase 5 — privacidade, validação operacional e legal

- Definir finalidade, base legal, aviso de privacidade, perfis de acesso, prazo de retenção e descarte das fotografias com orientação especializada em LGPD.
- Registrar acessos e operações de visualização/download das imagens.
- Testar jornadas fixas, personalizadas, 12x36, turnos noturnos, virada de mês/ano, intervalos e marcações incompletas.
- Validar regras de banco de horas, tolerâncias, intervalos e horas extras com a política da empresa e assessoria trabalhista.
- Avaliar requisitos aplicáveis de registro eletrônico de ponto, comprovantes, integridade, retenção e documentação antes de qualquer uso como sistema oficial.
- Testar em ambiente de homologação antes de produção.

## Critérios mínimos para liberar o terminal

- Terminal autenticado e vinculado a uma única empresa.
- Matrícula validada dentro do tenant correto, sem PIN individual.
- Captura de fotografia obrigatória para concluir cada marcação.
- Imagens armazenadas privadamente, sem URL pública e com acesso auditável.
- Horário gerado no servidor.
- Rate limit e proteção contra enumeração de matrículas testados.
- Empresa, colaborador e terminal sempre validados no mesmo tenant.
- Auditoria, testes automatizados, build frontend e publicação de homologação confirmados.

## Observação sobre publicação

A Fase 1 foi gravada diretamente em `main`. A consulta anterior ao status do commit não retornou verificações nem execuções de workflow; isso não comprova aprovação dos testes ou publicação. Não foram alterados dados de empresas nem bancos de dados.

### Configuração necessária do armazenamento privado no Render/Cloudflare R2

Antes de liberar o POST do terminal em produção, configurar no ambiente do backend:

- `DOCUMENT_STORAGE_BACKEND=s3`
- `AWS_STORAGE_BUCKET_NAME`: nome de um bucket privado
- `AWS_S3_ENDPOINT_URL=https://<ACCOUNT_ID>.r2.cloudflarestorage.com`
- `AWS_S3_REGION_NAME=auto`
- `AWS_ACCESS_KEY_ID` e `AWS_SECRET_ACCESS_KEY`: credenciais de API com acesso somente ao bucket necessário

Não habilitar acesso público ao bucket nem colocar credenciais no repositório ou no frontend. O backend gera URLs assinadas apenas quando aplicável; a consulta das fotos deste módulo passa pelo endpoint autenticado e auditado. Sem essa configuração, o endpoint de gravação em produção retorna HTTP 503 para evitar perda de evidências em disco efêmero do Render.
