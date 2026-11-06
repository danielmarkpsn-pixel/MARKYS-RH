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
5. Para apontar para uma API hospedada em outro endereço, configure `VITE_API_URL` no ambiente do frontend.

Por padrão, as chamadas usam a mesma origem do frontend, permitindo configurar um proxy reverso para encaminhar `/api` ao backend.

Para gerar a versão de produção, execute `npm run build`. Os arquivos serão gerados em `frontend/dist`.

## Backend disponível

- Django + Django REST Framework.
- PostgreSQL configurável por `DATABASE_URL`.
- Autenticação JWT.
- Cadastro inicial de empresa e usuário proprietário.
- Plano Starter definido no servidor com limite de 100 colaboradores ativos.
- Cadastro e consulta de colaboradores por empresa.
- Unidades e departamentos vinculados à empresa.
- Migrações iniciais do banco.
- Testes automatizados de limite e isolamento multiempresa.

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

### Executar o backend localmente

1. Crie um ambiente virtual Python.
2. Instale as dependências: `pip install -r backend/requirements.txt`.
3. Configure as variáveis a partir de `backend/.env.example`.
4. Crie o banco PostgreSQL e configure `DATABASE_URL`.
5. Execute `python manage.py migrate` dentro da pasta `backend`.
6. Inicie com `python manage.py runserver`.

## Segurança e privacidade

- Isolamento de dados por empresa validado no servidor.
- Controle de acesso por usuário e perfil.
- Senhas armazenadas com hash seguro pelo Django.
- Nunca versionar credenciais, chaves, arquivos `.env` ou dados reais de colaboradores.
- Antes de produção, configurar HTTPS, segredo forte, política de backup, logs/auditoria, limitação de tentativas e controles LGPD.

## Próximos módulos

Departamentos e unidades com gestão completa, férias e afastamentos, ponto e frequência, remuneração e benefícios, documentos e contratos, treinamentos, avaliações, saúde ocupacional, desligamentos, relatórios e configurações.

Recursos de folha de pagamento e obrigações legais exigirão validação especializada e atualização normativa antes de uso oficial.

## Desenvolvimento

As alterações deste ciclo são feitas diretamente na branch `main`, conforme orientação do projeto. O CI valida o build do frontend e os testes do backend.
