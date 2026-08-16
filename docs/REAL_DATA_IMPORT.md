# Importação do dataset real de Peradeniya

## Fonte e restrições

O importador atende ao dataset “Dataset of Annotated Oral Cavity Images for Oral Cancer
Detection”, disponível sob acesso restrito em <https://zenodo.org/records/10664056> e descrito
na publicação <https://doi.org/10.1016/j.oraloncology.2024.106946>.

A publicação descreve 3.000 imagens de 714 pacientes, categorias `Healthy`, `Benign`, `OPMD`
e `OCA`, anotações poligonais COCO e metadados de idade, sexo, tabagismo, álcool e betel quid.
Ela informa confirmação histopatológica em 100% de OCA, 56,4% de OPMD e 15,4% dos casos
benignos. Por isso o importador não inventa um grau de certeza por linha.

O acesso e o uso devem obedecer ao acordo concedido pelos responsáveis e à licença
CC BY-NC-ND 4.0. Antes de treinar ou distribuir artefatos, confirme por escrito se o uso
pretendido e a eventual distribuição de modelos são permitidos. O projeto não automatiza o
download nem contorna o controle de acesso.

## Armazenamento de origem

Mantenha os arquivos recebidos em um diretório seguro fora do repositório e, de preferência,
fora de pastas sincronizadas pessoais. A estrutura publicada é:

```text
dataset/
├── Patientwise_data.csv
├── Imagewise_data.csv
├── Annotation.json
└── Images/
```

Os nomes exatos das colunas não são públicos. O arquivo de exemplo contém hipóteses explícitas,
não fatos confirmados sobre os cabeçalhos.

## 1. Inspecionar sem revelar registros

```powershell
python scripts/import_sri_lanka_dataset.py `
  --source C:\secure\peradeniya `
  --inspect-only
```

O comando mostra somente cabeçalhos, contagens, extensões e categorias COCO. Ele não imprime
IDs, diagnósticos nem valores das linhas.

## 2. Ajustar o mapeamento

Copie `config/sri_lanka_dataset.example.json` para
`config/sri_lanka_dataset.local.json`. Arquivos `*.local.json` são ignorados pelo Git.

Revise obrigatoriamente:

- nomes de arquivos e diretório de imagens;
- nomes exatos das colunas dos dois CSVs;
- coluna de paciente na tabela de imagens ou regex que o extrai do ID;
- valores reais de sexo, tabagismo, álcool e betel quid;
- mapeamento de categoria para o alvo experimental.

O mapeamento sugerido usa `OPMD/OCA → 1` e `Healthy/Benign → 0`, representando prioridade de
avaliação, não diagnóstico. Confirme essa definição no protocolo antes de usá-la.

## 3. Fornecer chave de pseudonimização

Defina `ORALSCAN_PSEUDONYM_KEY` por um gerenciador de segredos com pelo menos 128 bits de
entropia. A mesma chave reproduz os UUIDs em novas importações; uma chave diferente impede a
ligação entre versões. A chave nunca é gravada nos outputs ou logs.

Não coloque a chave em `.env.example`, commits, notebooks ou relatórios.

## 4. Importar

```powershell
python scripts/import_sri_lanka_dataset.py `
  --source C:\secure\peradeniya `
  --config config\sri_lanka_dataset.local.json `
  --output-root data\processed\sri_lanka `
  --version source-2024-import-v1 `
  --acknowledge-license
```

Por padrão, as imagens são copiadas e renomeadas com UUIDs pseudônimos. Use
`--no-copy-images` somente quando o processamento ocorrer dentro do armazenamento seguro de
origem. Uma versão existente nunca é sobrescrita. Falhas removem apenas o diretório temporário
daquela execução.

## Outputs

```text
data/processed/sri_lanka/source-2024-import-v1/
├── images/
├── clinical_training.csv
├── visual_manifest.jsonl
├── label_audit.jsonl
├── patient_audit.jsonl
├── annotations.coco.json
└── dataset_manifest.json
```

- `clinical_training.csv`: uma linha por paciente, somente features permitidas e alvo agregado;
- `visual_manifest.jsonl`: uma linha por imagem, qualidade, hash, categoria e caminho;
- `label_audit.jsonl`: diagnóstico clínico e origem do rótulo, isolados das features;
- `patient_audit.jsonl`: exposição a betel quid e conferência de quantidade de imagens;
- `annotations.coco.json`: imagens e anotações remapeadas sem nomes originais;
- `dataset_manifest.json`: hashes de origem, licença, contagens, mapeamento e limitações.

O alvo clínico do paciente é a prioridade máxima entre suas imagens. Essa decisão fica registrada
no manifesto. Campos clínicos não disponíveis, como duração, induração e localização, permanecem
ausentes; o importador nunca os preenche por inferência.

## Uso inicial

Primeiro execute somente auditorias:

1. confira contagem de 714 pacientes e 3.000 imagens;
2. compare a distribuição de classes com a publicação;
3. revise divergências entre contagens dos CSVs e COCO;
4. examine a taxa de aceitação do serviço de qualidade por classe e dispositivo;
5. faça revisão manual amostral dos vínculos paciente–imagem–anotação.

Somente depois treine o baseline clínico:

```powershell
python scripts/train_clinical_model.py `
  --data data\processed\sri_lanka\source-2024-import-v1\clinical_training.csv `
  --model all `
  --version peradeniya-clinical-v1
```

Como vários campos do OralScan não existem nessa fonte e parte dos rótulos não possui confirmação
histopatológica, os resultados devem permanecer identificados como exploração retrospectiva. Não
use esse dataset isoladamente para promover um modelo à avaliação clínica prospectiva.
