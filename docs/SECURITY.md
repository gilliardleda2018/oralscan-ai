# Segurança do ambiente de pesquisa

Esta API trata imagens e dados clínicos pseudonimizados. Ela não deve ser publicada com os
valores de exemplo de `.env.example`.

## Autenticação e papéis

As rotas de pesquisa exigem JWT HS256 com `issuer`, `audience`, emissão e expiração validados.
Os papéis são:

- `collector`: envia triagens;
- `specialist`: revisa casos e solicita acesso temporário às imagens;
- `researcher`: lê casos e solicita acesso temporário às imagens;
- `administrator`: possui todas as permissões e aplica retenção.

Gere cada hash de senha de forma interativa:

```powershell
python scripts/hash_password.py
```

Configure `AUTH_USERS_JSON` sem armazená-lo no Git:

```json
{
  "research-user": {
    "password_hash": "pbkdf2_sha256$...",
    "role": "researcher"
  }
}
```

Obtenha um token com `POST /api/v1/auth/token`, usando formulário OAuth2 com `username` e
`password`. Em produção, injete `JWT_SECRET` e `STORAGE_SIGNING_SECRET` distintos a partir de
um gerenciador de segredos. A aplicação rejeita segredos com menos de 32 caracteres.

## Rate limiting e logs

O limite padrão é de 60 requisições por usuário, método e rota a cada 60 segundos. O backend
em memória é apropriado ao ambiente de pesquisa com uma única instância. Em múltiplas réplicas,
aplique também um limitador compartilhado no gateway.

O access log bruto do Uvicorn é desabilitado. O log seguro contém somente método, molde da
rota, status, duração e identificador da requisição. Corpo, query string, headers, tokens,
senhas e identificadores clínicos não são registrados.

## Imagens privadas

As imagens são gravadas atomicamente sob `PRIVATE_STORAGE_ROOT`; o banco guarda somente uma
URI `private://`. O download direto não existe. Especialistas e pesquisadores solicitam uma
URL HMAC temporária em:

```text
POST /api/v1/cases/{case_id}/images/{image_id}/access-url
```

O prazo é controlado por `SIGNED_URL_TTL_SECONDS`. Um token alterado, expirado, referente a
arquivo removido ou incompatível com o registro do banco é recusado.

## Retenção

`RETENTION_DAYS` define a idade máxima dos casos. A API administrativa executa somente uma
simulação por padrão:

```text
POST /api/v1/admin/retention/purge
POST /api/v1/admin/retention/purge?dry_run=false
```

Também é possível usar o CLI. A exclusão só ocorre com `--execute`:

```powershell
python scripts/purge_retention.py
python scripts/purge_retention.py --execute
```

Casos são removidos com suas avaliações, previsões, rótulos e metadados de imagens; os
arquivos privados correspondentes são removidos após o commit do banco. Falhas no storage
são contabilizadas para reconciliação operacional.
