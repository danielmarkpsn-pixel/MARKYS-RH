# MARKYS RH

Sistema de gestão de Recursos Humanos em modelo SaaS, multiempresa e acessível pela internet.

## Objetivo

Oferecer uma plataforma profissional de RH para múltiplas empresas, com isolamento rigoroso dos dados de cada organização.

## Plano inicial

- Plano Starter: até 100 colaboradores ativos por empresa.
- Idioma: português do Brasil.
- Interface planejada: moderna, responsiva e acessível pelo navegador.
- Administração da plataforma separada da administração de cada empresa cliente.

## Backend disponível nesta etapa

- Django + Django REST Framework.
- PostgreSQL configurável por `DATABASE_URL`.
- Autenticação JWT.
- Cadastro inicial de empresa e usuário proprietário.
- Plano Starter definido no servidor com limite de 100 colaboradores ativos.
- Cadastro e consulta de colaboradores por empresa.
- Unidades e departamentos vinculados à empresa.
- Migrações iniciais do banco.
- Testes automatizados de limite e isolamento multiempresa.
- Workflow de CI com PostgreSQL para validar o backend.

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
| GET | `/api/health/` | Verificar aplicação e banco |

O limite é aplicado a colaboradores ativos e também é verificado quando um cadastro inativo é reativado. A contagem e a criação são protegidas por transação e bloqueio da empresa no PostgreSQL.

### Executar localmente

1. Crie um ambiente virtual Python.
2. Instale as dependências: `pip install -r backend/requirements.txt`.
3. Configure `backend/.env.example` no ambiente, definindo as variáveis necessárias.
4. Crie o banco PostgreSQL e configure `DATABASE_URL`.
5. Execute `python manage.py migrate` dentro da pasta `backend`.
6. Inicie com `python manage.py runserver`.

## Segurança e privacidade

- Isolamento de dados por empresa validado no servidor.
- Controle de acesso por usuário e perfil.
- Senhas armazenadas com hash seguro pelo Django.
- Nunca versionar credenciais, chaves, arquivos `.env` ou dados reais de colaboradores.
- Antes de produção, configurar HTTPS, segredo forte, política de backup, logs/auditoria, limitação de tentativas e controles LGPD.

## Módulos previstos

Painel, empresas e unidades, colaboradores, departamentos e cargos, férias e afastamentos, ponto e frequência, remuneração e benefícios, documentos e contratos, treinamentos, avaliações, saúde ocupacional, desligamentos, relatórios e configurações.

## Arquitetura planejada

- Frontend: React + TypeScript (ainda não implementado).
- Backend: Python + Django REST Framework.
- Banco de dados: PostgreSQL.
- Cache e tarefas assíncronas: Redis (etapa futura).
- Empacotamento e desenvolvimento: Docker (etapa futura).

Recursos de folha de pagamento e obrigações legais exigirão validação especializada e atualização normativa antes de uso oficial.

## Desenvolvimento

O trabalho é desenvolvido em branches de funcionalidade e só será integrado à `main` após validação.
