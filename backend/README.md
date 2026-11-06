# API MARKYS RH

## Requisitos

- Python 3.12+
- Docker e Docker Compose

## Executar localmente

1. Na raiz do repositório, copie `.env.example` para `.env` e altere as credenciais locais.
2. Inicie os serviços: `docker compose up -d postgres redis`.
3. Crie e ative um ambiente virtual Python.
4. Instale as dependências: `pip install -r backend/requirements.txt`.
5. Execute as migrações: `python backend/manage.py migrate`.
6. Crie um administrador local: `python backend/manage.py createsuperuser`.
7. Inicie a API: `python backend/manage.py runserver`.

Verificação: `GET /api/health/`.

## Contexto multiempresa

O endpoint `GET /api/company/context/` exige usuário autenticado e o cabeçalho `X-Company-ID`. O servidor confirma um vínculo ativo entre usuário e empresa antes de responder. O cabeçalho apenas seleciona o contexto; ele nunca concede acesso por si só.

Toda nova view que manipule dados de clientes deve aplicar a permissão `HasActiveCompanyMembership` e filtrar os querysets por `request.company`. Não retornar querysets globais e não confiar em IDs enviados pelo navegador.

## Atenção

A autenticação está inicialmente baseada em sessão do Django REST Framework. Antes da publicação, configurar HTTPS, domínio, cookies seguros, CSRF, CORS restrito, gestão de segredos e testes completos de autorização.
