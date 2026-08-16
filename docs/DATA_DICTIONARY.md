# Dicionário mínimo de dados

## Identificação pseudônima

- `pseudonymous_patient_id`: UUID ou identificador irreversível.
- Dados identificáveis devem ficar em sistema separado e com acesso restrito.

## Persistência operacional

- `cases`: UUID do caso, identificador pseudônimo do paciente, estado, consentimento e UTC.
- `clinical_assessments`: variáveis clínicas estruturadas e JSON original validado.
- `images`: URI privada, SHA-256, MIME type, dimensões e qualidade; nunca base64.
- `predictions`: versões, escores, categoria, fatores, limitações e timestamp UTC.
- `labels`: referência diagnóstica, fonte e grau de certeza A-D.

Campos diretamente identificáveis, incluindo nome, CPF, telefone e endereço, não pertencem
a esse esquema. O identificador pseudônimo deve ser gerado sem incorporar esses valores.

### Métricas de qualidade da imagem

- `laplacian_variance`: variância do Laplaciano em escala de cinza; indicador de foco.
- `mean_brightness`: luminosidade média em escala de 0 a 255.
- `saturated_pixel_ratio`: proporção de pixels com luminosidade menor ou igual a 5 ou
  maior ou igual a 250.
- `is_acceptable`: resultado dos limiares técnicos configurados.
- `reasons`: códigos dos critérios que falharam.
- `recapture_instruction`: orientação não diagnóstica para uma nova captura.

## Desfecho de referência

- `label_source`: `anatomopatologico`, `consenso_especialistas`, `seguimento_clinico`, `hipotese`.
- `certainty_grade`: A, B, C ou D.
- `pathology_result`: texto codificado e revisado, quando disponível.

## Regras antileakage

Não usar como variáveis preditoras:

- resultado da biópsia;
- laudo anatomopatológico;
- conduta tomada após conhecimento do diagnóstico;
- identificador de hospital que revele diretamente o desfecho;
- campos preenchidos após a confirmação diagnóstica.
