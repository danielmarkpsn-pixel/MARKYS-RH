# Armazenamento de documentos do MARKYS RH

Os anexos de colaboradores são arquivos privados. O sistema não deve publicar o bucket nem servir a pasta de mídia diretamente pela aplicação web.

## Opção 1 — volume persistente local

Use quando a hospedagem oferece um disco/volume persistente anexado ao serviço:

```env
DOCUMENT_STORAGE_BACKEND=local
DJANGO_MEDIA_ROOT=/var/lib/markys-rh/media
```

Crie o diretório, conceda permissão de leitura/escrita ao usuário do processo Django e configure o volume da hospedagem para montar exatamente nesse caminho. O volume precisa sobreviver a reinicializações e novas implantações. Não use o diretório temporário do container.

## Opção 2 — bucket S3 ou compatível

Use para produção distribuída ou quando a hospedagem não oferece volume persistente:

```env
DOCUMENT_STORAGE_BACKEND=s3
AWS_STORAGE_BUCKET_NAME=nome-do-bucket-privado
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_S3_REGION_NAME=sa-east-1
# Opcional para provedores compatíveis com S3:
AWS_S3_ENDPOINT_URL=
AWS_S3_ADDRESSING_STYLE=auto
```

- Mantenha o bucket privado, sem acesso público e sem ACL pública.
- Dê à credencial somente permissões necessárias para listar/ler/gravar/excluir objetos no bucket/prefixo usado pelo aplicativo.
- Não coloque chaves no repositório, frontend, logs ou arquivos versionados.
- Configure criptografia em repouso e política de backup/retensão no provedor.
- A aplicação gera downloads por endpoint autenticado, após validar associação ativa à empresa e papel autorizado.
- O endpoint atual transmite o arquivo pelo backend após autenticação; não expõe URLs públicas ou assinadas diretamente ao navegador.

## Implantação segura

1. Escolha o tipo de armazenamento e configure as variáveis de ambiente no provedor.
2. Instale as dependências de `backend/requirements.txt` durante o build.
3. Faça um teste de envio, download autenticado e exclusão com uma conta RH.
4. Teste também que um usuário de outra empresa recebe acesso negado.
5. Antes de migrar arquivos existentes do armazenamento local para um bucket, faça backup e copie os objetos preservando a estrutura `company_documents/<empresa>/<colaborador>/...`.
6. Só remova os arquivos antigos depois de validar contagem, tamanhos e downloads no destino.

## Importante

O repositório agora suporta volume persistente local ou storage S3 privado, mas não escolhe nem cria um provedor de hospedagem/bucket automaticamente. Em ambiente local, os arquivos continuam no diretório configurado. Em produção, o administrador da infraestrutura precisa provisionar e configurar o volume ou bucket antes de habilitar o backend correspondente.
