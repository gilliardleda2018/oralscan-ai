# Contratos dos modelos visuais

## Estado atual

A API continua usando `MockVisionModel`. Ele implementa detecção, segmentação, classificação
e embeddings, mas marca todos os componentes como indisponíveis. Portanto, o endpoint não
inventa probabilidade visual enquanto não houver um modelo validado e explicitamente injetado.

## Contratos

- detecção: caixas `x_min`, `y_min`, `x_max`, `y_max`, confiança e rótulo;
- segmentação: máscaras binárias compactadas por run-length encoding (RLE), dimensões e área;
- classificação: probabilidade binária opcional e probabilidades por classe;
- embedding: vetor finito e sua dimensão;
- predição composta: versão, componentes disponíveis e os quatro resultados.

Os contratos estão em `app/models/vision_contracts.py` e podem ser implementados sem PyTorch.

## Adaptador PyTorch

Instalação opcional:

```bash
pip install -r requirements-vision.txt
```

O `TorchVisionAdapter` recebe um `torch.nn.Module` já construído:

```python
adapter = TorchVisionAdapter(
    module,
    version="visual-2026.07-v1",
    device="cpu",
    detection_threshold=0.5,
    mask_threshold=0.5,
    label_names={1: "lesion"},
)
prediction = adapter.predict(image_bytes)
```

O adaptador converte a imagem para RGB, normaliza para `[0, 1]`, cria um tensor `N×C×H×W`,
move-o para o dispositivo configurado e executa o módulo em `inference_mode` e `eval`.

O módulo deve retornar um dicionário, ou uma lista unitária contendo um dicionário, com qualquer
combinação destas chaves:

- `boxes`: tensor `N×4`;
- `scores`: tensor `N`, opcional para caixas e máscaras;
- `labels`: tensor `N`, opcional;
- `masks`: tensor `N×H×W` ou `N×1×H×W`;
- `probability`: escalar entre 0 e 1, ou `logit`: escalar não calibrado;
- `class_probabilities`: mapa entre nome da classe e probabilidade;
- `embedding`: vetor ou tensor achatável.

Componentes ausentes são reportados como indisponíveis. Saídas incompatíveis, probabilidades
fora de `[0, 1]`, valores não finitos e imagens corrompidas geram erros explícitos.

## Pesos e promoção

O adaptador nunca abre um caminho de pesos. Carregamento, verificação de hash, armazenamento
privado e autorização devem ocorrer na camada de composição da aplicação. Arquivos `.pt`,
`.pth`, `.ckpt` e `.onnx` são ignorados pelo Git.

Antes de substituir o mock, ainda são necessários:

- proveniência e licença documentadas do dataset e dos pesos;
- avaliação externa e por subgrupo;
- calibração e limiar com justificativa clínica;
- model card preenchido e aprovação formal;
- monitoramento de versão e comportamento em produção.
