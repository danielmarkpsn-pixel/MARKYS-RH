# MARKYS RH

Sistema de gestão de Recursos Humanos em modelo SaaS, multiempresa e acessível pela internet.

## Objetivo

Oferecer uma plataforma profissional de RH para múltiplas empresas, com isolamento rigoroso dos dados de cada organização.

## Plano inicial

- Plano Starter: até 100 colaboradores ativos por empresa.
- Idioma: português do Brasil.
- Interface web responsiva.
- Administração da plataforma separada da administração de cada empresa cliente.

## Estrutura atual

- `frontend/`: aplicação web React + TypeScript + Vite.
- `backend/`: API Django REST Framework.
- `.github/workflows/`: validações automatizadas do frontend e backend.
- `render.yaml`: configuração do backend de teste no Render.

## Frontend web

A interface inicial já contempla:

- Login por e-mail e senha com autenticação JWT.
- Cadastro de empresa e usuário proprietário.
- Painel inicial com indicadores da empresa e uso do plano Starter.
- Listagem e pesquisa de colaboradores.
- Cadastro de colaboradores integrado à API.
- Layout responsivo para desktop e dispositivos móveis.

### Executar o frontend

1. Instale Node.js 20 ou superior.
2. Entre na pasta `frontend`.
3. Execute `npm install`.
4. Execute `npm run dev`.
5. Para apontar para uma API hospedada em outro endereço, configure `VITE_API_URL`.

O frontend usa a variável `VITE_API_URL` como endereço-base da API. Nos builds de teste do GitHub Actions, o valor vem da variável de repositório `MARKYS_RH_TEST_API_URL`. Depois que o serviço de teste for criado no Render, configure essa variável com a URL pública do backend, sem barra no final.

## Backend

- Django + Django REST Framework.
- PostgreSQL configurável por `DATABASE_URL`.
- Driver PostgreSQL psycopg 3 com pacote binário para servidor Python convencional.
- Autenticação JWT.
- Cadastro inicial de empresa e usuário proprietário.
- Plano Starter definido no servidor com limite de 100 colaboradores ativos.
- Cadastro e consulta de colaboradores por empresa.
- Unidades e departamentos vinculados à empresa.
- Módulos de férias, afastamentos, frequência, documentos, admissões, desligamentos, treinamentos, auditoria e notificações.
- Migrações do banco e testes automatizados de limite e isolamento multiempresa.

### Rotas principais

| Método | Rota | Finalidade |
|---|---|---|
| POST | `/api/auth/register-company/` | Cadastrar empresa e proprietário |
| POST | `/api/auth/token/` | Obter tokens JWT |
| POST | `/api/auth/token/refresh/` | Renovar token |
| GET | `/api/me/companies/` | Listar empresas do usuário |
| GET/POST | `/api/companies/{id}/employees/` | Consultar/cadastrar colaboradores |
| GET/POST | `/api/companies/{id}/units/` | Consultar/cadastrar unidades |
| GET/POST | `/api/companies/{id}/departments/` | Consultar/cadastrar departamentos |
| GET | `/api/health/` | Verificar aplicação e conexão com banco |
| GET | `/api/companies/{id}/employees/?search=&active=&department=&unit=` | Listar colaboradores com filtros opcionais |
| GET | `/api/companies/{id}/employees/export/` | Exportar colaboradores em CSV (RH/administrador/proprietário; registrada na auditoria) |
| POST | `/api/companies/{id}/employees/import/` | Importar colaboradores por CSV: sem `confirm=true` só valida (pré-visualização); com `confirm=true` grava tudo ou nada, respeitando o limite do plano |
| GET | `/api/companies/{id}/employees/import/template/` | Baixar o modelo de planilha de importação |
| GET | `/api/companies/{id}/indicators/` | Indicadores de RH: headcount por departamento/unidade, admissões, desligamentos e turnover (12 meses) |
| GET/PATCH | `/api/companies/{id}/departments/{pk}/` | Consultar, renomear ou inativar departamento |
| GET/PATCH | `/api/companies/{id}/units/{pk}/` | Consultar, renomear ou inativar unidade |

O limite é aplicado a colaboradores ativos e também é verificado quando um cadastro inativo é reativado. A contagem e a criação são protegidas por transação e bloqueio da empresa no PostgreSQL.

### Executar o backend localmente

1. Crie um ambiente virtual Python.
2. Instale as dependências: `pip install -r backend/requirements.txt`.
3. Configure as variáveis a partir de `backend/.env.example`.
4. Crie o banco PostgreSQL e configure `DATABASE_URL`.
5. Execute `python manage.py migrate` dentro da pasta `backend`.
6. Inicie com `python manage.py runserver`.

## Hospedagem de teste

A arquitetura de teste mantém o frontend na Cloudflare e executa a API Django em um serviço Python convencional no Render. O PostgreSQL permanece no Neon.

O arquivo `render.yaml` cria somente o serviço `markys-rh-api-test`, no plano gratuito para validação inicial. A variável `DATABASE_URL` deve ser preenchida no Render com a conexão do Neon de teste. O script `backend/render_build.sh` bloqueia a execução das migrações se o banco não for exatamente `markys_rh_test` em um host Neon.

Após o primeiro deploy, configure a variável de repositório do GitHub `MARKYS_RH_TEST_API_URL` com a URL do serviço Render. O frontend passará a enviar as chamadas diretamente à API Django. O CORS do backend está preparado para a origem de teste atual da Cloudflare.

**Atenção:** este serviço é exclusivo para testes. Não configure nele a URL do banco de produção. O armazenamento local de documentos no plano de teste é temporário; antes de produção, configure armazenamento persistente S3 compatível (por exemplo, Cloudflare R2) ou outra solução persistente.

O plano gratuito do Render pode suspender o serviço após inatividade. A hospedagem de produção deverá usar um plano adequado à disponibilidade esperada.

## Segurança e privacidade

- Isolamento de dados por empresa validado no servidor.
- Controle de acesso por usuário e perfil. O perfil básico `employee` não acessa listas e relatórios da empresa (afastamentos, ponto, dados dos colegas).
- CPF do colaborador validado pelos dígitos verificadores, único por empresa e exibido mascarado (`***.456.789-**`) para perfis fora de RH/administrador/proprietário (LGPD). CPF/CNPJ de empresas também é validado no provisionamento.
- Limite de tentativas no login (`LOGIN_THROTTLE_RATE`, padrão 10/minuto). Em produção, informe `DJANGO_NUM_PROXIES` (ex.: `1` no Render) para que o IP real do cliente seja usado.
- A aplicação não inicia com `DJANGO_DEBUG=false` sem `DJANGO_SECRET_KEY`.
- Uploads de documentos conferem a assinatura real do arquivo (PDF/JPG/PNG), não apenas o tipo informado pelo cliente.
- Exportações CSV neutralizam fórmulas de planilha (`=`, `+`, `-`, `@`) para evitar injeção de fórmulas.
- Senhas armazenadas com hash seguro pelo Django.
- Nunca versionar credenciais, chaves, arquivos `.env` ou dados reais de colaboradores.
- Antes de produção, configurar HTTPS, segredo forte, política de backup, logs/auditoria, limitação de tentativas e controles LGPD.

## Próximos módulos

Continuar a revisão e evolução dos módulos de RH, incluindo folha de pagamento e obrigações legais, com validação especializada e atualização normativa antes de uso oficial.

## Desenvolvimento

As alterações deste ciclo são feitas diretamente na branch `main`, conforme orientação do projeto. O CI valida o build do frontend e os testes do backend.
