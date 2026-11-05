# MARKYS RH

Sistema de gestão de Recursos Humanos em modelo SaaS, multiempresa e acessível pela internet.

## Objetivo

Oferecer uma plataforma profissional de RH para múltiplas empresas, com isolamento rigoroso dos dados de cada organização.

## Plano inicial

- Plano Starter: até 100 colaboradores ativos por empresa.
- Idioma: português do Brasil.
- Interface: moderna, responsiva e acessível pelo navegador.
- Administração da plataforma separada da administração de cada empresa cliente.

## Segurança e privacidade

- Isolamento de dados por empresa validado no servidor.
- Controle de acesso por usuário, perfil e permissão.
- Senhas armazenadas com hash seguro.
- Auditoria de operações relevantes.
- Proteção de documentos e dados pessoais conforme a LGPD.
- Nunca versionar credenciais, chaves, arquivos `.env` ou dados reais de colaboradores.

## Módulos previstos

Painel, empresas e unidades, colaboradores, departamentos e cargos, férias e afastamentos, ponto e frequência, remuneração e benefícios, documentos e contratos, treinamentos, avaliações, saúde ocupacional, desligamentos, relatórios e configurações.

## Arquitetura inicial proposta

- Frontend: React + TypeScript.
- Backend: Python + Django REST Framework.
- Banco de dados: PostgreSQL.
- Cache e tarefas assíncronas: Redis.
- Empacotamento e desenvolvimento: Docker.

As decisões técnicas serão registradas e validadas durante a implementação. Recursos de folha de pagamento e obrigações legais exigirão validação especializada e atualização normativa antes de uso oficial.

## Desenvolvimento

O trabalho inicial será feito em branches de funcionalidade e integrado à `main` após validação.