# Implantação Azure

Este pacote implanta a API em Azure Container Apps, com PostgreSQL Flexible Server em rede
privada, Azure Files persistente e HTTPS gerenciado. A aplicação permanece com uma réplica,
pois o rate limiting atual é local ao processo.

Antes de executar, revise a região e os custos da assinatura. A implantação cria recursos
cobráveis: Container Apps, PostgreSQL, Container Registry, Storage e rede.

```powershell
az login
$env:ORALSCAN_POSTGRES_ADMIN_PASSWORD = "..."
$env:ORALSCAN_JWT_SECRET = "..."
$env:ORALSCAN_STORAGE_SIGNING_SECRET = "..."
$env:ORALSCAN_AUTH_USERS_JSON = '{"collector-user":{"password_hash":"pbkdf2_sha256$...","role":"collector"}}'
./infra/azure/deploy.ps1 -Suffix "seuidentificador" -Location "regiao-escolhida"
```

O script não grava os segredos em arquivos. A senha do PostgreSQL, as chaves JWT/storage e as
contas ficam nos secrets do Container App. O arquivo YAML gerado durante a atualização contém
somente referências a esses secrets e é removido ao final.

Após a implantação, configure `NEXT_PUBLIC_API_BASE_URL` da interface com `ApiUrl`, mantenha a
origem HTTPS da interface em `CORS_ALLOWED_ORIGINS` e republique o site privado.
