# Interface de coleta

A interface web do OralScan AI está em `frontend/` e consome exclusivamente a API protegida.
Ela não possui banco paralelo e não usa `localStorage` ou `sessionStorage` para credenciais,
dados clínicos ou fotografias.

## Fluxos por papel

- `collector`: consentimento, dados clínicos, fotografia guiada, revisão e resultado;
- `specialist`: fila priorizada, filtros, auditoria do caso e imagem por URL assinada;
- `administrator`: mesmas funções da fila, além das funções administrativas da API;
- `researcher`: tela protegida sem acesso à fila assistencial.

O resultado sempre declara que a saída não é diagnóstico. Percentuais não devem ser
comunicados como risco individual de doença nem usados para recomendar tratamento.

## Execução local

Inicie a API na porta 8000 e configure a origem exata da interface:

```env
CORS_ALLOWED_ORIGINS=http://localhost:3000
```

Depois inicie a interface:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

`NEXT_PUBLIC_API_BASE_URL` deve apontar para uma API OralScan acessível pelo navegador. Em uma
publicação separada, adicione a origem HTTPS final da interface a `CORS_ALLOWED_ORIGINS`.
Wildcards são recusados pela API.

## Fila do especialista

`GET /api/v1/specialist/queue` aceita `offset`, `limit` e `category`. A ordenação é:

1. avaliação prioritária;
2. coleta inconclusiva;
3. fluxo regular;
4. maior escore disponível;
5. coleta mais recente.

Ao abrir um item, os detalhes vêm do endpoint auditado do caso. A fotografia somente é
carregada após ação explícita e por uma URL assinada de curta duração.

## Verificação

```powershell
cd frontend
npm test
npm run lint
```

Os testes da API validam ordenação da fila, filtro, RBAC e política CORS.
