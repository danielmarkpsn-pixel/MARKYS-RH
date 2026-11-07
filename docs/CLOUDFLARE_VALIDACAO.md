# Validação de hospedagem do MARKYS RH na Cloudflare

## Objetivo e segurança

Esta configuração é uma prova de compatibilidade isolada. Ela não substitui a hospedagem atual, não altera o fluxo convencional do Django e não autoriza apontar o Worker para o banco de produção.

A aplicação continuará usando Django, Django REST Framework e PostgreSQL. Não vamos migrar o ORM para D1: os backends Django documentados para D1/Durable Objects não oferecem transações, e o MARKYS RH depende de operações transacionais para regras como limite de funcionários, movimentações e integridade multiempresa.

## Componentes em avaliação

- React + Vite: arquivos estáticos em Cloudflare Workers Static Assets.
- Django: Python Workers com adaptador WSGI oficial.
- PostgreSQL: Hyperdrive ligado exclusivamente a um banco de TESTE.
- Segredos: Cloudflare Worker Secrets, nunca variáveis versionadas.
- Documentos: etapa separada para avaliar R2 privado e compatibilidade de django-storages/boto3. O armazenamento local não é considerado persistente em Workers e não pode ser usado em produção.
- Agendamentos: etapa posterior com Cron Triggers ou Workflow, depois de validar a execução segura e idempotente do serviço de notificações.

## Dependências e possível bloqueio

Python Workers executa Python via Pyodide/WebAssembly. A Cloudflare suporta Django/WSGI e lista psycopg como driver testado com Hyperdrive, mas a compatibilidade de todas as dependências e de cada caminho do ORM precisa ser verificada no build e em testes reais. A dependência django-storages/boto3 foi deliberadamente deixada fora deste primeiro pacote; será validada junto com R2.

## Preparação da conta Cloudflare

1. Criar um PostgreSQL de TESTE separado do banco de produção.
2. Criar um Hyperdrive apontando para esse banco de teste.
3. Substituir o ID de exemplo em wrangler.toml.
4. Configurar DJANGO_SECRET_KEY como Worker Secret.
5. Configurar DJANGO_ALLOWED_HOSTS como variável com o hostname exato do Worker de teste.
6. Não cadastrar dados reais de funcionários nesta etapa.

Exemplo de criação do Hyperdrive (executar localmente, sem compartilhar a senha no chat ou no Git):

~~~bash
npx wrangler hyperdrive create markys-rh-test --connection-string="postgres://USUARIO:SENHA@HOST:5432/BANCO_TESTE"
~~~

Configurar o segredo:

~~~bash
uv run pywrangler secret put DJANGO_SECRET_KEY
~~~

A variável não secreta DJANGO_ALLOWED_HOSTS deve conter o hostname exato de teste, por exemplo nome-do-worker.workers.dev.

## Execução local

Requisitos: Node.js, uv e uma instância PostgreSQL de teste acessível localmente.

1. Gerar os arquivos do React:

~~~bash
cd frontend
npm install
npm run build
~~~

2. Na configuração local do Hyperdrive, adicionar localConnectionString apontando para o PostgreSQL local de teste. Não usar credenciais de produção.
3. Em .dev.vars, definir DJANGO_SECRET_KEY e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1. Esse arquivo é local e não deve ser versionado.
4. Instalar e iniciar o Worker:

~~~bash
uv sync --all-groups
uv run pywrangler dev
~~~

5. Aplicar as migrações no banco de teste com o ambiente Python do backend, usando exclusivamente o DATABASE_URL de teste: entrar em backend e executar python manage.py migrate.
6. Verificar /api/health/; a resposta esperada é status=ok e database=ok.

## Critérios de aprovação

- Build do pacote Python Worker e do frontend sem incompatibilidades.
- Inicialização do Django/WSGI no runtime Cloudflare.
- Conexão PostgreSQL via Hyperdrive e migrações.
- Login JWT, renovação de token e cadastro.
- Isolamento multiempresa e permissões.
- Transações e concorrência, especialmente o limite de 100 colaboradores ativos.
- Férias, afastamentos, treinamentos, documentos e desligamentos.
- Upload/download privado de documentos com R2 (etapa própria).
- Notificações e agendamento diário (etapa própria).
- Logs, limites de execução, custos, backups e restauração.

A hospedagem só será aprovada para produção depois de todos os critérios críticos passarem. Se houver incompatibilidade relevante, manteremos a aplicação atual e prepararemos Render ou DigitalOcean sem reescrever os módulos de RH.
