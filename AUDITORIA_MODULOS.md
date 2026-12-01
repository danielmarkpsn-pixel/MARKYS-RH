# Auditoria técnica dos módulos — MARKYS RH

Data da revisão: 12/11/2026  
Escopo: branch \`main\`, frontend React/Vite e API Django/DRF. Revisão estática do código e dos testes existentes; não equivale a homologação funcional ou jurídica.

## Correções aplicadas nesta etapa

- Frontend: implementada renovação automática do access token usando o refresh token, com repetição da requisição após renovação bem-sucedida.
- Frontend: erros estruturados da API passam a ser convertidos em mensagens legíveis, evitando a apresentação de \`[object Object]\`.
- Frontend: sessão armazenada inválida é tratada sem quebrar a inicialização da aplicação.
- Frontend: quando a renovação falha, a sessão local é encerrada de forma consistente.
- Segurança: removida a opção pública de cadastro de empresa da tela de login.
- Segurança: endpoint \`/api/auth/register-company/\` exige usuário autenticado com \`is_staff=True\`; proprietário de uma empresa cliente não pode provisionar outras empresas.
- Colaboradores: tabela recebeu layout compacto, colunas proporcionais e quebra de texto para reduzir a rolagem horizontal.

## Pré-requisito operacional de administração

O endpoint de provisionamento agora exige uma conta administrativa da plataforma (\`is_staff=True\`). O cadastro normal de empresa não promove automaticamente o primeiro usuário a administrador da plataforma. Antes de provisionar novos clientes, deve ser criado e protegido um superusuário Django no serviço de teste, por procedimento administrativo seguro do Render. Não promover automaticamente o proprietário da empresa cliente.

## Situação por módulo

| Módulo | O que já existe no código | O que falta / risco identificado |
|---|---|---|
| Autenticação | Login JWT e endpoint de refresh; correção de renovação automática aplicada no frontend. | Testar expiração real, refresh inválido, logout em múltiplas abas e recuperação de senha. Não há evidência de MFA. |
| Empresas e planos | Empresas, vínculos e plano Starter com limite de 100 colaboradores ativos por empresa. | Tela/fluxo administrativo de provisionamento de clientes ainda precisa ser disponibilizada ao administrador da plataforma. Faltam cobrança, assinatura, upgrade/downgrade e suspensão automatizada. |
| Isolamento multiempresa | Consultas e gravações vinculadas à associação do usuário e à empresa; testes existentes para isolamento e limite. | Ampliar testes negativos para todos os endpoints, documentos, relatórios, notificações e operações de detalhe. |
| Colaboradores | Cadastro, edição, inativação, vínculo com unidade/departamento/escala e limite de ativos por empresa. | Revisar campos cadastrais obrigatórios, histórico completo, importação em lote, exportação, paginação e permissões por perfil. Tabela compactada; validar em diferentes resoluções. |
| Departamentos | Listagem, criação, renomeação e inativação (bloqueada se houver colaboradores ativos vinculados); nomes duplicados retornam erro 400. | Interface para editar, inativar e reativar; não há exclusão definitiva (por desenho, para preservar histórico). |
| Unidades | Listagem, criação, renomeação e inativação (bloqueada se houver colaboradores ativos vinculados); nomes duplicados retornam erro 400. | Interface para editar, inativar e reativar; não há exclusão definitiva (por desenho, para preservar histórico). |
| Férias e afastamentos | Registros de férias/afastamentos, períodos aquisitivos configuráveis, saldo usado/reservado/disponível, prevenção de sobreposição e vínculo do gozo ao período. | Não foi encontrada validação de carência de 12 meses na aprovação, nem fluxo auditável de exceção fora da carência. Data final ainda é informada manualmente no cadastro do gozo. Implementar regra legal e aprovação excepcional com justificativa, responsável e data, após validação jurídica. |
| Ponto e frequência | Lançamentos de eventos, resumo diário/mensal, fechamento, conferência e ajustes de banco de horas. | O lançamento é feito por usuário de RH; não existe ainda fluxo completo de autoatendimento do colaborador para bater ponto. Faltam política de marcação, trilha antifraude, tratamento de offline, dispositivos, geolocalização opcional e validação normativa do modelo adotado. |
| Escalas e jornadas | Escala fixa, dias personalizados, 12x36 e histórico de atribuições. | Validar cálculos em virada de dia, feriados, jornadas parciais, alterações retroativas e exceções coletivas. |
| Admissões | Pré-cadastro, checklist de documentos, anexos, histórico e finalização que cria o colaborador. | Faltam assinatura contratual integrada, coleta segura de dados, modelos documentais, integrações oficiais e trilha de consentimento/privacidade. |
| Desligamentos | Processo, aprovação, checklists, documentos, histórico, relatório e hash de integridade da versão assinada. | O hash e o registro de usuário não equivalem, por si só, a assinatura eletrônica qualificada ou garantia de validade jurídica. Cálculos rescisórios e prazos precisam de validação especializada. |
| Treinamentos | Registros, requisitos por departamento/cargo, validade e matriz de conformidade. | Falta portal/LMS, agenda, presença, avaliação e emissão/validação integrada de certificados. |
| Documentos | Arquivos associados a colaborador/admissão/desligamento/treinamento, download autenticado e metadados. | O ambiente Render de teste usa armazenamento local por padrão; arquivos podem não persistir em reinicializações/redeploy. Antes de produção, configurar armazenamento privado persistente (ex.: R2/S3), política de retenção, limites de upload e verificação de arquivos. |
| Notificações | Notificações internas por empresa, leitura e atualização de pendências. | Não há canal externo confirmado (e-mail, SMS, WhatsApp ou push), preferências por usuário nem política de escalonamento. |
| Relatórios | Resumos de frequência/banco de horas e relatório de férias/afastamentos; exportação CSV em parte do módulo. | Ampliar filtros, exportações, indicadores e conferência dos cálculos com casos reais anonimizados. |
| Auditoria | Eventos com ator, empresa, ação, data, IP e metadados em operações instrumentadas. | Revisar cobertura: nem toda alteração administrativa/financeira tem necessariamente evento correspondente. Definir retenção, acesso e exportação. |
| Configurações e ajuda | Há controles visuais no menu lateral. | Os itens Configurações e Ajuda/Suporte ainda não constituem módulos completos; implementar preferências, usuários/perfis, segurança e central de ajuda. |
| Folha, benefícios e recrutamento | Não foram identificados módulos funcionais completos no conjunto de modelos, rotas e telas revisados. | São módulos futuros. Folha e obrigações legais exigem regras atualizadas, integração e homologação especializada antes de uso oficial. |
| Avaliação de desempenho e saúde ocupacional | Não foram identificados fluxos completos dedicados. | Planejar módulos separados, com controle rigoroso de acesso a dados sensíveis e requisitos legais aplicáveis. |

## Testes existentes identificados

O backend possui classes de testes para limite/isolamento multiempresa, cadastro de empresa, férias/afastamentos, períodos aquisitivos, ponto, banco de horas, escalas, conferência, auditoria, notificações, documentos, admissões, desligamentos e treinamentos.

Os testes de cadastro público foram substituídos por testes que exigem administração da plataforma. A execução dos workflows após os commits desta etapa ainda deve ser confirmada no GitHub Actions.

## Ordem recomendada para continuidade

1. Configurar a conta de administrador da plataforma no ambiente de teste e validar o provisionamento restrito.
2. Confirmar o build do frontend e a suíte Django no GitHub Actions.
3. Testar renovação JWT com access expirado, atualização de página e navegação entre módulos.
4. Completar CRUD de departamentos e unidades.
5. Implementar férias com cálculo automático de data final, regra de carência e exceção auditável, após validação da regra CLT.
6. Projetar o ponto digital do colaborador e validar as regras de jornada.
7. Corrigir persistência de documentos e completar permissões, relatórios e módulos ainda ausentes.

**Aviso:** esta auditoria é uma leitura técnica do repositório. Não representa certificação de conformidade trabalhista, segurança independente, pentest ou homologação de produção.

## Melhorias aplicadas em 01/12/2026

Revisão estática; os testes novos foram escritos mas **não foram executados** no ambiente em que as alterações foram feitas (sem Django instalado). Confirme a execução no GitHub Actions antes de publicar.

- Correção de bug: `TimeBankAdjustment.__str__` usava `this` (inexistente em Python) e gerava `NameError` ao exibir ajustes de banco de horas, por exemplo no admin.
- LGPD/segurança: perfil `employee` não lê mais dados da empresa; CPF mascarado para perfis sem acesso a dados pessoais; exportação CSV auditada; fórmulas de planilha neutralizadas (backend e exportações do frontend).
- Autenticação: limite de tentativas no login e recusa de iniciar em produção com segredo padrão; HSTS configurável.
- Cadastro: CPF do colaborador (validado, único por empresa, transferido da admissão); validação de CPF/CNPJ por dígitos verificadores no provisionamento de empresas e nas admissões.
- Estrutura: edição e inativação de departamentos e unidades com validação de vínculos; nomes de escalas, departamentos e unidades duplicados passam a retornar erro 400 em vez de erro de banco.
- Colaboradores: filtros `search`, `active`, `department` e `unit` e exportação CSV.
- Importação de colaboradores por CSV (até 500 linhas/1 MB; colunas Matrícula e Nome obrigatórias; aceita `;` ou `,`, UTF-8 ou Latin-1, datas dd/mm/aaaa): pré-visualização, validação linha a linha (CPF, duplicidades na planilha e no banco, departamento/unidade cadastrados, limite do plano) e gravação atômica.
- Indicadores de RH na tela inicial (RH/admin/proprietário): admissões e desligamentos dos últimos 12 meses, turnover estimado (desligamentos ÷ headcount médio, com o headcount inicial estimado a partir de admissões e desligamentos), tempo médio de casa e ativos por departamento. Modelo de planilha para download na importação.
- Importação cria departamentos/unidades ausentes (`create_missing`), listando-os na confirmação; nomes de cadastros inativos são recusados com mensagem clara. Tela de edição, inativação e reativação de departamentos e unidades.
- Correção: matrícula duplicada retornava erro 500; agora retorna 400 com mensagem.
- Documentos: conferência da assinatura do arquivo (PDF/JPG/PNG).

### Ainda pendente (próximas prioridades de mercado)

1. Cadastro de funções/cargos e vínculo de gestor por departamento.
2. Exclusão lógica de colaboradores e histórico de movimentações (transferência de departamento).
3. Regras de férias da CLT (carência, fracionamento) após validação jurídica.
4. Cobrança/assinatura, recuperação de senha, MFA e cobertura de auditoria completa.
5. Armazenamento persistente (R2/S3) em produção e canal externo de notificações (e-mail).

