# Agendamento das notificações do MARKYS RH

O comando Django `refresh_hr_notifications` recalcula os alertas de todas as empresas ativas sem depender de uma requisição à tela de notificações.

## Execução manual

Na pasta `backend`, com ambiente virtual e variáveis de ambiente carregados:

```bash
python manage.py refresh_hr_notifications
```

Cada empresa é processada em transação independente. Uma falha é registrada sem impedir as demais; ao final, o comando retorna erro para o agendador identificar execução incompleta. Alertas ativos que continuam válidos preservam o estado de leitura.

## Agendamento em produção

Configure o agendador do provedor/servidor para executar diariamente, por exemplo às 06:00 em `America/Manaus`. Exemplo de cron Linux (ajuste caminhos reais):

```cron
0 6 * * * cd /caminho/para/backend && /caminho/para/venv/bin/python manage.py refresh_hr_notifications
```

Ajuste usuário, caminhos e carregamento de variáveis conforme a hospedagem. Não armazene senhas ou chaves no repositório.

## Limite

O repositório fornece o comando e o exemplo, mas não cria agendador hospedado nem configura acesso ao banco de produção. A ativação diária depende do serviço onde o MARKYS RH estiver hospedado. A tela de notificações continua recalculando alertas quando consultada.
