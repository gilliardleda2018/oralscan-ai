from contextlib import nullcontext
import io

import numpy as np
from PIL import Image
import pytest

from app.models.pytorch_vision import (
    TorchVisionAdapter,
    VisionInputError,
    VisionOutputError,
)
from app.models.vision import MockVisionModel
from app.models.vision_contracts import (
    LesionDetector,
    LesionSegmenter,
    VisionModel,
    VisualClassifier,
    VisualEmbeddingExtractor,
)


class FakeTensor:
    def __init__(self, values: np.ndarray) -> None:
        self.values = values

    def unsqueeze(self, axis: int) -> "FakeTensor":
        return FakeTensor(np.expand_dims(self.values, axis))

    def to(self, _device: str) -> "FakeTensor":
        return self


class FakeTorch:
    @staticmethod
    def from_numpy(values: np.ndarray) -> FakeTensor:
        return FakeTensor(values)

    @staticmethod
    def inference_mode():
        return nullcontext()


class FakeModule:
    def __init__(self, output) -> None:
        self.output = output
        self.device = None
        self.evaluation_mode = False
        self.last_input = None

    def to(self, device: str) -> "FakeModule":
        self.device = device
        return self

    def eval(self) -> "FakeModule":
        self.evaluation_mode = True
        return self

    def __call__(self, tensor: FakeTensor):
        self.last_input = tensor.values
        return self.output


def image_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 6), (64, 128, 192)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_mock_implements_all_contracts_without_inventing_outputs() -> None:
    model = MockVisionModel()

    assert isinstance(model, VisionModel)
    assert isinstance(model, LesionDetector)
    assert isinstance(model, LesionSegmenter)
    assert isinstance(model, VisualClassifier)
    assert isinstance(model, VisualEmbeddingExtractor)
    prediction = model.predict(image_bytes())
    assert prediction.available is False
    assert prediction.probability is None
    assert prediction.components_available == ()
    assert prediction.detection.detections == ()
    assert prediction.segmentation.masks == ()
    assert prediction.embedding.values == ()


def test_torch_adapter_decodes_all_components() -> None:
    module = FakeModule(
        {
            "boxes": np.array([[1, 2, 6, 5], [0, 0, 2, 2]], dtype=np.float32),
            "scores": np.array([0.9, 0.2], dtype=np.float32),
            "labels": np.array([1, 2]),
            "masks": np.array(
                [
                    [[[0, 1], [1, 1]]],
                    [[[1, 1], [1, 1]]],
                ],
                dtype=np.float32,
            ),
            "probability": np.array([0.8]),
            "class_probabilities": {"low": 0.2, "priority": 0.8},
            "embedding": np.array([[1.0, 2.0, 3.0]]),
        }
    )
    adapter = TorchVisionAdapter(
        module,
        version="torch-test-1",
        detection_threshold=0.5,
        label_names={1: "lesion"},
        torch_module=FakeTorch(),
    )

    prediction = adapter.predict(image_bytes())

    assert module.device == "cpu"
    assert module.evaluation_mode is True
    assert module.last_input.shape == (1, 3, 6, 8)
    assert 0 <= module.last_input.min() <= module.last_input.max() <= 1
    assert prediction.available is True
    assert prediction.components_available == (
        "detection",
        "segmentation",
        "classification",
        "embedding",
    )
    assert prediction.probability == 0.8
    assert len(prediction.detection.detections) == 1
    assert prediction.detection.detections[0].label == "lesion"
    assert len(prediction.segmentation.masks) == 1
    mask = prediction.segmentation.masks[0]
    assert mask.area_pixels == 3
    assert sum(mask.counts) == mask.height * mask.width
    assert prediction.embedding.dimension == 3


def test_torch_adapter_reports_components_that_are_not_available() -> None:
    adapter = TorchVisionAdapter(
        FakeModule({}),
        version="torch-test-2",
        torch_module=FakeTorch(),
    )

    prediction = adapter.predict(image_bytes())

    assert prediction.available is False
    assert prediction.components_available == ()
    assert prediction.probability is None


def test_torch_adapter_rejects_invalid_probability() -> None:
    adapter = TorchVisionAdapter(
        FakeModule({"probability": np.array([1.5])}),
        version="torch-test-3",
        torch_module=FakeTorch(),
    )

    with pytest.raises(VisionOutputError, match="probabilities"):
        adapter.predict(image_bytes())


def test_torch_adapter_rejects_corrupted_image() -> None:
    adapter = TorchVisionAdapter(
        FakeModule({}),
        version="torch-test-4",
        torch_module=FakeTorch(),
    )

    with pytest.raises(VisionInputError, match="could not be decoded"):
        adapter.predict(b"not-an-image")
