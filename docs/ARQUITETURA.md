# Arquitetura inicial — MARKYS RH

## Princípios

1. Multi-tenant desde a primeira entidade de negócio: cada registro pertencente a um cliente deve carregar uma referência obrigatória à empresa (`tenant`).
2. Isolamento imposto no backend em todas as consultas, alterações, exclusões, tarefas e exportações. A interface nunca é a fronteira de segurança.
3. Administração da plataforma e administração do cliente são áreas distintas, com papéis e permissões próprios.
4. Dados pessoais e documentos devem seguir minimização, finalidade, controle de acesso, retenção e rastreabilidade compatíveis com a LGPD.
5. Auditoria para operações sensíveis, especialmente acesso/alteração de dados pessoais, permissões, documentos e configurações.

## Componentes propostos

- Web: React + TypeScript.
- API: Django + Django REST Framework.
- Persistência: PostgreSQL.
- Cache e processamento assíncrono: Redis, com fila de tarefas quando necessário.
- Execução local e implantação: Docker.

## Modelo de tenant

- `Company` representa a organização cliente.
- `CompanyUnit` representa filiais/unidades pertencentes a uma organização.
- Usuários podem ter vínculos explícitos com uma ou mais empresas, conforme o modelo de acesso aprovado.
- Entidades de negócio devem ser consultadas sempre dentro do tenant autenticado.
- Identificadores enviados pelo navegador não autorizam acesso: o servidor deriva e valida o escopo a partir da sessão/token e das permissões.
- Testes automatizados devem provar que um usuário de uma empresa não consegue ler, alterar, excluir ou inferir registros de outra.

## Áreas administrativas

### Plataforma MARKYS
Gestão de empresas, planos, assinaturas, limites, status de contas, suporte e indicadores comerciais.

### Empresa cliente
Gestão de unidades, usuários, permissões e rotinas de Recursos Humanos da própria organização.

## Plano Starter

Limite inicial: até 100 colaboradores ativos por empresa. Colaboradores inativos/desligados deixam de consumir o limite ativo, mas seus registros históricos devem ser preservados conforme política de retenção e obrigações aplicáveis.

## Segurança mínima antes de produção

- Hash de senha com algoritmo apropriado e parâmetros atualizados.
- Autenticação segura, recuperação de conta e proteção contra abuso.
- Autorização por papel/permissão e escopo de tenant no servidor.
- HTTPS, gestão de segredos fora do Git e rotação de credenciais.
- Logs sem exposição desnecessária de dados pessoais.
- Backup testado e plano de restauração.
- Testes de isolamento entre tenants e revisão de segurança.
- Política de privacidade, retenção e atendimento aos direitos dos titulares.

## Observações de conformidade

O módulo de remuneração pode começar como gestão interna de informações. Cálculos oficiais de folha, encargos, eSocial e demais obrigações dependem de regras legais vigentes, validação por especialistas e testes específicos antes de serem apresentados como conformes.
