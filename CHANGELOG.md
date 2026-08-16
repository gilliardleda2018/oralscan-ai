# Changelog
## [0.1.0-rc1] - 2026-08-16

### Release candidate audit

- Completed OSS-01H repository release-candidate audit.
- Hardened `.gitignore` against private keys, environment variants, model artifacts and research datasets.
- Confirmed no high-confidence secrets or restricted model/data artifacts in the audited snapshot.
- Confirmed the public placeholder image contains no EXIF metadata.
- Revalidated the backend suite with 68/68 tests passing.
- Added `RELEASE_AUDIT.md` with residual checks required before promotion to v0.1.0.



## OSS-01F - Dependency Hardening

- hardened the supported ML compatibility range to scikit-learn 1.8.x and CatBoost 1.2.9+;
- added `constraints-tested.txt` with the recommended target pair scikit-learn 1.8.0 / CatBoost 1.2.10;
- added a narrow legacy compatibility adapter for CatBoost 1.2.8 environments;
- documented dependency upgrade and validation policy in `docs/DEPENDENCIES.md`;
- updated local installation instructions to use tested constraints.

## 0.10.0 - em desenvolvimento

- Governança open source adicionada com Apache-2.0, segurança clínica, dados, comunidade e divulgação responsável.
- Governança de modelos adicionada com gates de promoção, versionamento, proveniência e regras de release.
- Model card público criado para `heuristic-baseline-0.1.0`, explicitando ausência de validação clínica e métricas não avaliadas.
- Catálogo versionado de datasets públicos para fotografia intraoral, histopatologia e referência.
- Auditoria pré-download de licença, modalidade, termos de acesso e origem dos rótulos.
- Bloqueio de treino sem split por paciente, permissão de derivados ou compatibilidade de uso.
- Proteção contra mistura silenciosa de fotografias clínicas e imagens histopatológicas.
- Registro inicial de SMART-OM, MeMoSA, NDB-UFES, HANCOCK e atlas oral da IARC.
- Aquisidor retomável do SMART-OM com confirmação da licença ativa, tamanho, MD5 e recibo.

## 0.9.0

- Interface web responsiva com autenticação por papel e sessão somente em memória.
- Fluxo de coleta em quatro etapas: consentimento, clínica, fotografia guiada e revisão.
- Captura por câmera traseira, prévia local e instruções objetivas de enquadramento.
- Resultado com linguagem explicitamente não diagnóstica e orientação de próximo passo.
- Fila protegida do especialista, ordenada por prioridade e escore disponível.
- Filtros por categoria, detalhes auditados do caso e fotografia por URL temporária.
- Endpoint paginado de fila com RBAC e testes de ordenação, filtros e CORS.
- Identidade visual responsiva, acessível e cartão social próprio.
- Endpoint de prontidão valida banco, contas, JWT, assinatura de storage e CORS de produção.
- Container não-root e pacote Azure para API HTTPS, PostgreSQL privado e Azure Files.

## 0.8.0

- Autenticação JWT com issuer, audience, emissão e expiração validados.
- RBAC para coletor, especialista, pesquisador e administrador.
- Senhas externas ao repositório com hashes PBKDF2-SHA256 e utilitário interativo.
- Rate limiting por usuário, método e rota, incluindo proteção do login e URLs assinadas.
- Logs estruturados sem corpo, query string, headers, credenciais ou identificadores clínicos.
- Armazenamento local privado e atômico, com compensação em falha transacional.
- URLs assinadas de curta duração para acesso autorizado às imagens.
- Retenção configurável, simulação segura, execução administrativa e CLI.
- Volume privado persistente adicionado ao ambiente Docker.

## 0.7.0

- Baselines clínico, visual e fusão tardia comparados no mesmo holdout por paciente.
- Treinamento versionado de regressão logística sobre os dois escores componentes.
- Artefato JSON portável com coeficientes, limiar, métricas, hashes e versões de componentes.
- Endpoint informa componentes disponíveis, motivos de indisponibilidade e base da decisão.
- Falha de qualidade nunca executa o modelo visual nem produz escore visual ou combinado.
- Dados clínicos críticos ausentes impedem o escore clínico e a fusão.
- Trava de compatibilidade entre versões de treinamento e de execução dos componentes.
- Disponibilidade e base da decisão persistidas com nova migração Alembic.

## 0.6.0

- Importador configurável para o dataset multimodal restrito de Peradeniya/Sri Lanka.
- Inspeção segura de cabeçalhos, contagens e categorias COCO sem exibir registros.
- Pseudonimização determinística de pacientes e imagens com HMAC-SHA256 e chave externa.
- Cópia opcional de imagens com nomes pseudônimos e avaliação objetiva de qualidade.
- Geração de CSV clínico, manifesto visual, COCO remapeado e auditoria separada de rótulos.
- Proveniência, licença, hashes de origem, limitações e distribuição de classes registradas.
- Importação atômica, versões imutáveis e testes contra leakage e caminhos inseguros.

## 0.5.0

- Contratos tipados para detecção, segmentação, classificação visual e embeddings.
- `MockVisionModel` compatível com todos os contratos sem inventar resultados.
- Adaptador para módulos PyTorch injetados, sem carregamento ou inclusão de pesos.
- Pré-processamento RGB normalizado, modo de inferência e suporte a CPU/GPU configurável.
- Decodificação validada de caixas, máscaras, probabilidades, logits e embeddings.
- Máscaras armazenadas em representação RLE compacta.
- Dependências visuais opcionais em `requirements-vision.txt` e extensões de pesos ignoradas.

## 0.4.0

- Pipelines treináveis de regressão logística e CatBoost.
- Split de treino, calibração e teste isolado por paciente.
- Imputação, padronização e codificação explícita dentro dos pipelines.
- Calibração de Platt usando pacientes separados do ajuste dos modelos.
- AUROC, AUPRC, sensibilidade, especificidade, VPN, VPP e Brier score.
- Relatórios por sexo e faixa etária, com curva de calibração e limitações.
- Artefatos imutáveis e versionados, recarregáveis para inferência.
- Validações contra leakage, identificadores diretos e rótulos inconsistentes por paciente.

## 0.3.0

- Qualidade de imagem baseada em resolução, variância do Laplaciano, luminosidade média
  e proporção de pixels saturados.
- Detecção de arquivo vazio, corrompido, formato inválido e MIME type incompatível.
- Limiares de qualidade configuráveis por variáveis de ambiente.
- Resposta com métricas, motivos padronizados e orientação de recaptura.
- Testes para imagens adequadas, desfocadas, escuras, superexpostas, saturadas e corrompidas.

## 0.2.0

- Persistência com SQLAlchemy 2 e PostgreSQL, usando SQLite somente nos testes.
- Migração inicial Alembic reproduzível para casos, avaliações, imagens, predições e rótulos.
- Transação atômica para caso, avaliação clínica, metadados da imagem e predição.
- Auditoria por UUID, timestamps UTC, hash SHA-256 e versões dos componentes.
- Leitura de casos em `GET /api/v1/cases/{case_id}`.
- PostgreSQL incluído no Docker Compose com health check.
- Testes de criação, leitura, proteção contra identificadores diretos e rollback.

## 0.1.0

- Estrutura inicial FastAPI.
- Schemas clínicos e de resposta.
- Controle básico de formato e resolução de imagem.
- Baseline clínico determinístico somente para integração.
- Mock do futuro modelo visual.
- Categoria inconclusiva e linguagem não diagnóstica.
- Testes de health check, priorização e imagem inadequada.
- Plano de tarefas e prompt-mestre para Codex.

## OSS-02A - GitHub public release preparation

- Added backend and frontend CI workflows.
- Added CodeQL and pull-request dependency review workflows.
- Added Dependabot configuration for Python, npm and GitHub Actions.
- Added structured bug and feature issue forms and a pull-request template.
- Added public release checklist and GitHub publication guide.
- Added repository-security and CI guidance to the README.

