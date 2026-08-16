# Prompt-mestre para iniciar no Codex

Abra este repositório e trabalhe como engenheiro sênior de machine learning e backend em um sistema de saúde de alto risco.

## Produto

O OralScan AI é um MVP de pesquisa para triagem e priorização de avaliação de lesões orais. Ele nunca deve afirmar que confirma ou exclui câncer, nunca deve recomendar tratamento e não deve substituir avaliação profissional ou exame anatomopatológico.

## Primeiro objetivo

Implemente a **Tarefa 1 de `CODEX_TASKS.md`**, adicionando persistência e auditoria com PostgreSQL, SQLAlchemy 2 e Alembic.

## Regras de execução

1. Antes de alterar código, leia `README.md`, `CODEX_TASKS.md`, `docs/DATA_DICTIONARY.md` e `docs/MODEL_CARD_TEMPLATE.md`.
2. Preserve o contrato público de `POST /api/v1/triage` ou documente claramente qualquer mudança compatível.
3. Não armazene nome, CPF, telefone, endereço, imagem em base64 ou outros identificadores diretos.
4. Use UUIDs, timestamps UTC e transações atômicas.
5. Não registre payload clínico integral em logs.
6. Adicione tipagem, tratamento de erros e testes.
7. Execute `pytest -q` após as mudanças.
8. Apresente no final: arquivos alterados, decisões, testes e riscos pendentes.
9. Não avance para a próxima tarefa sem concluir os critérios de aceite da tarefa atual.

## Critérios adicionais da primeira tarefa

- Criar configuração de banco por variável de ambiente.
- Usar SQLite apenas nos testes, mantendo PostgreSQL como alvo de produção.
- Criar repositórios/serviços separados das rotas.
- Registrar hash SHA-256 da imagem, não seu conteúdo no banco relacional.
- Criar estado inicial do caso e histórico de predições.
- Garantir rollback quando qualquer etapa de persistência falhar.
