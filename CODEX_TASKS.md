# Plano de execução para o Codex

## Contexto permanente

Você está trabalhando no OralScan AI, um sistema de pesquisa para triagem de lesões orais. O produto não diagnostica câncer e não recomenda tratamento. Toda saída deve ser apresentada como apoio experimental à priorização de avaliação profissional.

## Tarefa 1 — Persistência e auditoria

Implemente PostgreSQL com SQLAlchemy 2 e Alembic.

Entidades mínimas:

- `cases`: UUID, pseudonymous_patient_id, created_at, status, consent_version.
- `clinical_assessments`: dados clínicos estruturados e JSON original.
- `images`: URI privada, SHA-256, MIME type, dimensões, qualidade.
- `predictions`: versão dos componentes, escores, categoria, fatores, timestamp.
- `labels`: referência diagnóstica, fonte do rótulo e grau de certeza A-D.

Critérios de aceite:

1. Migração inicial reproduzível.
2. Não armazenar nome, CPF, telefone ou endereço.
3. Testes de criação e leitura de caso.
4. Transação atômica para caso + avaliação + predição.

## Tarefa 2 — Serviço de qualidade de imagem

Substitua o validador básico por métricas objetivas:

- resolução mínima;
- variância do Laplaciano para desfoque;
- luminosidade média;
- proporção de pixels saturados;
- detecção de arquivo corrompido.

A resposta deve incluir `is_acceptable`, métricas, motivos e instrução de recaptura.

## Tarefa 3 — Modelo clínico baseline

Crie pipeline de treinamento para regressão logística e CatBoost usando dados tabulares anonimizados.

Requisitos:

- split por paciente;
- imputação dentro do pipeline;
- tratamento explícito de categóricas;
- calibração de probabilidade;
- AUROC, AUPRC, sensibilidade, especificidade, VPN, VPP e Brier score;
- artefato versionado;
- relatório por subgrupo.

Não use a coluna de diagnóstico como feature. Adicione teste contra leakage.

## Tarefa 4 — Modelo visual

Crie interfaces para:

- detecção da lesão;
- segmentação;
- classificação visual;
- extração de embedding.

Primeiro implemente um `MockVisionModel` e um adaptador PyTorch. Não inclua pesos reais no repositório.

## Tarefa 5 — Fusão multimodal

Implemente três baselines comparáveis:

1. clínico apenas;
2. imagem apenas;
3. fusão tardia por regressão logística sobre os escores.

O endpoint deve informar quais componentes estavam disponíveis. Se a imagem falhar, não inventar escore visual.

## Tarefa 6 — Segurança

- autenticação JWT para ambiente de pesquisa;
- RBAC: coletor, especialista, pesquisador, administrador;
- rate limiting;
- logs sem dados sensíveis;
- armazenamento privado e URLs assinadas;
- política de retenção configurável.

## Tarefa 7 — Interface de coleta

Criar frontend com:

- consentimento;
- formulário clínico;
- captura guiada;
- revisão antes do envio;
- resultado com linguagem não diagnóstica;
- fila de casos prioritários para especialista.

## Definição de pronto de cada tarefa

- testes automatizados;
- tipagem;
- documentação;
- sem segredos no Git;
- nenhuma afirmação de diagnóstico;
- changelog atualizado.
