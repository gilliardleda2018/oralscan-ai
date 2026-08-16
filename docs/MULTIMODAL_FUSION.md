# Baselines e fusão multimodal

## Objetivo

Comparar três baselines de pesquisa no mesmo conjunto de pacientes:

1. escore clínico isolado;
2. escore de classificação visual isolado;
3. regressão logística tardia usando os dois escores.

A comparação usa exatamente as mesmas linhas e o mesmo holdout por paciente. Um escore ausente
é motivo de exclusão do conjunto de treinamento da fusão; nunca é imputado ou substituído.

## Contrato do CSV

```text
pseudonymous_patient_id,target,clinical_score,visual_score,score_provenance
patient-001,0,0.21,0.18,out_of_fold
patient-002,1,0.74,0.82,out_of_fold
```

- `pseudonymous_patient_id`: identificador agrupador, nunca feature;
- `target`: rótulo binário governado;
- `clinical_score`: probabilidade produzida por uma versão clínica congelada;
- `visual_score`: probabilidade produzida por uma versão visual congelada.
- `score_provenance`: deve ser `out_of_fold` em todas as linhas.

Diagnóstico, anatomopatológico, identificadores diretos e condutas pós-desfecho são rejeitados.
Todos os escores devem estar presentes e dentro de `[0, 1]`. Múltiplas observações do mesmo
paciente são permitidas, desde que o alvo seja consistente.

Os escores de cada paciente devem ser gerados por modelos que não foram ajustados com aquele
paciente. Previsões in-sample são rejeitadas pelo contrato, pois inflariam principalmente o
resultado da fusão. A marcação `out_of_fold` é registrada no artefato para auditoria.

## Treinamento

```powershell
python scripts/train_fusion_model.py `
  --data data\processed\fusion_scores.csv `
  --artifact-root models\artifacts `
  --version fusion-v1 `
  --clinical-model-version heuristic-baseline-0.1.0 `
  --visual-model-version visual-v1 `
  --threshold 0.50
```

O relatório inclui AUROC, AUPRC, sensibilidade, especificidade, VPN, VPP e Brier score para os
três baselines. O arquivo de entrada recebe hash SHA-256. IDs de pacientes não são gravados no
artefato.

Output:

```text
models/artifacts/fusion/fusion-v1/fusion.json
```

Uma versão existente nunca é sobrescrita. O JSON contém coeficientes, intercepto, ordem dos
componentes, versões, limiar, métricas, contagens dos splits e limitações.

## Ativação na API

Defina um caminho privado e somente leitura:

```text
FUSION_ARTIFACT_PATH=/private/models/fusion/fusion-v1/fusion.json
```

Na inicialização, a API carrega e valida o artefato. Em cada chamada:

- `clinical` só fica disponível quando os dados clínicos críticos existem;
- `visual` só fica disponível quando a qualidade passa e a classificação retorna probabilidade;
- `fusion` só fica disponível quando os dois anteriores existem;
- versões clínica e visual devem coincidir com as registradas no artefato;
- falha de qualquer requisito mantém `combined=null`.

A resposta inclui:

- `components_available`;
- `components_unavailable`, com motivo por componente;
- `decision_basis`: `clinical`, `fusion` ou `none`;
- escores clínico, visual e combinado separadamente.

Mesmo quando um escore visual existe, dados clínicos críticos ausentes mantêm a triagem como
`inconclusivo`. O baseline visual pode ser avaliado retrospectivamente, mas não assume sozinho a
decisão do endpoint.

## Limitações

- ainda não há modelo visual real ou dataset autorizado no workspace;
- o baseline clínico servido pela API continua heurístico;
- não há validação externa nem justificativa clínica do limiar;
- o artefato de fusão só deve ser ativado após congelamento e revisão dos componentes;
- comparação retrospectiva não autoriza uso assistencial.
