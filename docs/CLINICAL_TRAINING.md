# Treinamento do baseline clínico

## Finalidade

Este pipeline produz baselines de pesquisa para priorização experimental de avaliação
profissional. Os artefatos não são modelos clinicamente validados, não diagnosticam e não
devem ser conectados ao endpoint assistencial sem validação externa e aprovação formal.

## Contrato do CSV

Cada linha representa uma observação clínica anonimizada. Um paciente pode ter mais de uma
linha, mas seu `target` deve ser consistente. Campos obrigatórios:

- agrupamento: `pseudonymous_patient_id`;
- desfecho binário: `target`, com valores 0 ou 1;
- numéricas: `age`, `duration_days`, `pack_years`;
- categóricas: `sex`, `lesion_location`, `smoking_status`, `alcohol_use`;
- binárias: `immunosuppression`, `previous_head_neck_cancer`,
  `occupational_sun_exposure`, `pain`, `bleeding`, `induration`, `growth`,
  `speech_change`, `swallowing_difficulty`, `neck_nodule`.

O `target` deve ser preparado por um processo de rotulagem governado. Colunas de diagnóstico,
anatomopatológico, biópsia, tratamento ou conduta pós-diagnóstico são rejeitadas, assim como
nome, CPF, telefone, endereço e e-mail. O alvo, o identificador do paciente e qualquer coluna
extra nunca entram na matriz de features.

## Metodologia

1. Validação do contrato, anonimização e regras contra leakage.
2. Holdout de teste por paciente.
3. Separação adicional de pacientes para calibração.
4. Imputação mediana para numéricas e moda para categóricas/binárias.
5. Padronização de numéricas e one-hot encoding explícito de categóricas.
6. Ajuste de regressão logística ou CatBoost somente no split de treino.
7. Calibração de Platt no split de calibração.
8. Avaliação única no holdout de teste.

Nenhum paciente pode aparecer em mais de um split. A imputação e a codificação são ajustadas
somente com pacientes de treino porque vivem dentro do pipeline do estimador.

## Execução

```bash
python scripts/train_clinical_model.py \
  --data data/processed/clinical_training.csv \
  --model all \
  --version 2026.07.30-v1 \
  --threshold 0.50
```

Opções relevantes:

- `--model`: `logistic_regression`, `catboost` ou `all`;
- `--test-size`: fração de pacientes reservada para teste;
- `--calibration-size`: fração do restante reservada para calibração;
- `--catboost-iterations`: iterações do CatBoost;
- `--artifact-root`: diretório de artefatos, ignorado pelo Git por padrão.

Uma versão existente nunca é sobrescrita. Cada diretório contém:

- `model.joblib`: pipeline, calibrador, contrato de features, versão e limiar;
- `report.json`: métricas globais, curva de calibração, subgrupos, contagens dos splits e
  limitações.

O relatório não contém IDs de pacientes.

## Métricas

O relatório inclui AUROC, AUPRC, sensibilidade, especificidade, VPN, VPP e Brier score. O
limiar usado nas métricas binárias é registrado com o artefato. Subgrupos são apresentados
por sexo e faixa etária (`<40`, `40–59`, `≥60`). Métricas indefinidas em grupos contendo uma
única classe são registradas como `null`, nunca inventadas.

## Riscos pendentes

- ausência de dados reais versionados e de uma coorte externa;
- limiar ainda sem justificativa clínica;
- intervalos de confiança ainda não implementados;
- subgrupos pequenos podem gerar estimativas instáveis;
- CatBoost e regressão logística ainda precisam de seleção de hiperparâmetros aninhada;
- o artefato não deve ser promovido sem model card preenchido e revisão independente.
