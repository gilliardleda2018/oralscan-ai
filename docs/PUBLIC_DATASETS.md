# Catálogo de datasets públicos

O catálogo em `config/public_datasets.json` registra fontes candidatas antes de qualquer
download, importação ou treinamento. Ele não transforma uma página pública em autorização de
uso: licença, versão, modalidade, proveniência dos rótulos e termos de acesso continuam sendo
requisitos explícitos.

## Fontes catalogadas

| ID | Modalidade | Estado para treinamento |
| --- | --- | --- |
| `memosa` | fotografia intraoral | permitido para pesquisa após aprovação e aceite dos termos; coleções têm licenças distintas |
| `smart-om` | fotografia intraoral | CC BY 4.0 no item Figshare v1; permitido com atribuição e split por paciente |
| `ndb-ufes` | histopatologia | CC BY 4.0 na versão 4; permitido apenas em experimentos histopatológicos separados |
| `hancock` | histopatologia | exploração e referência; revisar termos específicos da coleção TCIA |
| `iarc-oral-atlas` | atlas educacional | somente referência |

As contagens e condições refletem as fontes consultadas na data indicada por `updated_at`.
Antes de usar uma nova versão, confirme novamente a página do repositório e atualize o catálogo.

## Auditoria sem download

Listar as decisões para todas as fontes:

```powershell
python scripts/audit_public_datasets.py
```

Verificar MeMoSA para treinamento de fotografia clínica:

```powershell
python scripts/audit_public_datasets.py `
  --dataset memosa `
  --purpose training `
  --modality clinical_intraoral_photo `
  --acknowledge-terms
```

O processo retorna código `2` quando existe qualquer bloqueador. `--acknowledge-terms` registra
somente uma decisão consciente durante a execução; ele não substitui cadastro, aprovação do
responsável, contrato de uso de dados ou revisão jurídica.

## Aquisição verificada do SMART-OM

O item oficial do Figshare `31341790`, versão 1, declara licença CC BY 4.0 e fornece um arquivo
`SMART-OM.zip` de 1.005.947.172 bytes. O aquisidor confirma a licença ativa na API, valida tamanho
e MD5, retoma um download parcial e grava um recibo de proveniência:

```powershell
python scripts/acquire_smart_om.py `
  --destination C:\secure\oralscan-datasets `
  --acknowledge-license
```

Reserve pelo menos 5 GB livres para arquivo, extração e outputs auditados. Use armazenamento
local seguro fora do repositório e fora de pastas pessoais sincronizadas. O script nunca extrai
automaticamente o conteúdo nem sobrescreve silenciosamente um arquivo com hash divergente.

## Regras para formar um cohort

- não combinar fotografias clínicas, radiologia e histopatologia como se fossem a mesma entrada;
- preservar um identificador pseudônimo de paciente para splits sem leakage;
- separar origem clínica, consenso de especialistas e histopatologia na auditoria dos rótulos;
- manter coleções com licenças diferentes identificáveis mesmo quando treinadas em conjunto;
- produzir treino, calibração e teste por paciente e por instituição;
- reservar uma instituição ou população brasileira para validação externa;
- não promover pesos enquanto licença de derivados, model card, calibração e subgrupos não forem
  documentados.

## Próxima integração

Após a concessão formal de acesso a uma fonte, crie um importador específico para o layout real,
seguindo as garantias de `app/datasets/sri_lanka.py`: inspeção sem linhas, pseudonimização HMAC,
hashes de arquivos, qualidade de imagem, manifesto visual, auditoria de rótulos e outputs
imutáveis. Não automatize a aceitação de acordos nem contorne áreas restritas.
