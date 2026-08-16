# Deploy no Render com banco Supabase

Este fluxo publica dois serviços Render a partir do repositório privado:

- `oralscan-api`: API FastAPI em Docker;
- `oralscan-web`: interface Vinext/Node.

O PostgreSQL fica em um projeto Supabase exclusivo. O frontend não recebe credenciais do banco
nem chaves administrativas.

## Conexão do banco

Render não oferece conectividade IPv6 para o endpoint direto do Supabase. Use a string do
**Shared Pooler em session mode**, porta `5432`, com SSL, convertendo o esquema para o driver
SQLAlchemy/Psycopg:

```text
postgresql+psycopg://postgres.<project-ref>:<password>@<pooler-host>:5432/postgres?sslmode=require
```

Não use a conexão direta `db.<project-ref>.supabase.co` no Render sem o add-on IPv4. Não coloque
a URL com senha em `render.yaml`, `.env`, documentação, issues ou logs.

## Variáveis solicitadas pelo Blueprint

- `DATABASE_URL`: conexão session pooler do projeto Supabase;
- `AUTH_USERS_JSON`: usuários e hashes PBKDF2-SHA256, nunca senhas em texto;
- `CORS_ALLOWED_ORIGINS`: preenchida automaticamente com a URL HTTPS de `oralscan-web`;
- `NEXT_PUBLIC_API_BASE_URL`: preenchida automaticamente com a URL HTTPS de `oralscan-api`.

`JWT_SECRET` e `STORAGE_SIGNING_SECRET` são gerados pelo Render.

## Limitação do plano gratuito

O filesystem do Render Free é efêmero. Esta configuração usa `/tmp/oralscan-images`, retenção de
um dia e destina-se somente a homologação com imagens sintéticas ou autorizadas. Reinícios,
redeploys e suspensão podem apagar os arquivos. Antes de dados clínicos reais, implemente storage
privado persistente aprovado e revise LGPD, consentimento, retenção e controle de acesso.

## Validação

Após o deploy:

1. `GET /health` deve retornar `200`;
2. `GET /ready` deve retornar `200` e validar banco e segredos;
3. o login de coletor e especialista deve funcionar pela URL HTTPS do frontend;
4. a origem do frontend deve ser a única origem configurada no CORS;
5. os advisors de segurança e desempenho do Supabase devem ser revisados.
