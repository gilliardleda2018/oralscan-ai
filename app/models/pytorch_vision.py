from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
import math
from typing import Any

import numpy as np
from PIL import Image, UnidentifiedImageError

from app.models.vision_contracts import (
    BoundingBox,
    ClassificationResult,
    DetectionResult,
    EmbeddingResult,
    RunLengthMask,
    SegmentationResult,
    VisionPrediction,
)


class VisionAdapterError(RuntimeError):
    """Base exception for invalid model setup or output."""


class VisionInputError(VisionAdapterError):
    """Raised when image bytes cannot be decoded."""


class VisionOutputError(VisionAdapterError):
    """Raised when a module violates the adapter output contract."""


class TorchVisionAdapter:
    """Adapts an injected PyTorch module to the OralScan visual contracts.

    The module must return a mapping, or a one-item list containing a mapping. Supported
    keys are: boxes, scores, labels, masks, probability or logit, class_probabilities,
    and embedding. This adapter never loads weights from disk.
    """

    def __init__(
        self,
        module: Any,
        *,
        version: str,
        device: str = "cpu",
        detection_threshold: float = 0.5,
        mask_threshold: float = 0.5,
        label_names: Mapping[int, str] | None = None,
        torch_module: Any | None = None,
    ) -> None:
        if not version.strip():
            raise ValueError("A non-empty model version is required")
        if not 0 <= detection_threshold <= 1 or not 0 <= mask_threshold <= 1:
            raise ValueError("Detection and mask thresholds must be between 0 and 1")
        if torch_module is None:
            try:
                import torch as torch_module  # type: ignore[no-redef]
            except ImportError as exc:
                raise VisionAdapterError(
                    "PyTorch is required; install requirements-vision.txt"
                ) from exc

        self.version = version
        self.device = device
        self.detection_threshold = detection_threshold
        self.mask_threshold = mask_threshold
        self.label_names = dict(label_names or {})
        self._torch = torch_module
        self._module = module.to(device)
        self._module.eval()

    def predict(self, image: bytes) -> VisionPrediction:
        output = self._infer(image)
        detection = self._decode_detection(output)
        segmentation = self._decode_segmentation(output)
        classification = self._decode_classification(output)
        embedding = self._decode_embedding(output)
        components = tuple(
            name
            for name, result in [
                ("detection", detection),
                ("segmentation", segmentation),
                ("classification", classification),
                ("embedding", embedding),
            ]
            if result.available
        )
        return VisionPrediction(
            probability=classification.probability,
            version=self.version,
            available=bool(components),
            components_available=components,
            detection=detection,
            segmentation=segmentation,
            classification=classification,
            embedding=embedding,
        )

    def detect(self, image: bytes) -> DetectionResult:
        return self._decode_detection(self._infer(image))

    def segment(
        self, image: bytes, detections: DetectionResult | None = None
    ) -> SegmentationResult:
        return self._decode_segmentation(self._infer(image))

    def classify(
        self, image: bytes, segmentation: SegmentationResult | None = None
    ) -> ClassificationResult:
        return self._decode_classification(self._infer(image))

    def embed(
        self, image: bytes, segmentation: SegmentationResult | None = None
    ) -> EmbeddingResult:
        return self._decode_embedding(self._infer(image))

    def _infer(self, image: bytes) -> Mapping[str, Any]:
        tensor = self._prepare_tensor(image)
        with self._torch.inference_mode():
            output = self._module(tensor)
        if isinstance(output, (list, tuple)) and len(output) == 1:
            output = output[0]
        if not isinstance(output, Mapping):
            raise VisionOutputError("PyTorch module output must be a mapping")
        return output

    def _prepare_tensor(self, content: bytes) -> Any:
        try:
            with Image.open(BytesIO(content)) as image:
                rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise VisionInputError("Image bytes could not be decoded") from exc
        channels_first = np.ascontiguousarray(rgb.transpose(2, 0, 1) / 255.0)
        return self._torch.from_numpy(channels_first).unsqueeze(0).to(self.device)

    def _decode_detection(self, output: Mapping[str, Any]) -> DetectionResult:
        if "boxes" not in output:
            return DetectionResult(available=False)
        boxes = self._to_numpy(output["boxes"])
        if boxes.size == 0:
            return DetectionResult(available=True)
        boxes = boxes.reshape(-1, 4)
        scores = self._optional_vector(output.get("scores"), len(boxes), default=1.0)
        labels = self._optional_vector(output.get("labels"), len(boxes), default=0)
        detections = []
        for box, score, label in zip(boxes, scores, labels, strict=True):
            confidence = float(score)
            if confidence < self.detection_threshold:
                continue
            label_number = int(label)
            detections.append(
                BoundingBox(
                    x_min=float(box[0]),
                    y_min=float(box[1]),
                    x_max=float(box[2]),
                    y_max=float(box[3]),
                    confidence=confidence,
                    label=self.label_names.get(label_number, str(label_number)),
                )
            )
        return DetectionResult(available=True, detections=tuple(detections))

    def _decode_segmentation(self, output: Mapping[str, Any]) -> SegmentationResult:
        if "masks" not in output:
            return SegmentationResult(available=False)
        masks = self._to_numpy(output["masks"])
        if masks.size == 0:
            return SegmentationResult(available=True)
        if masks.ndim == 4 and masks.shape[1] == 1:
            masks = masks[:, 0]
        elif masks.ndim == 2:
            masks = masks[np.newaxis, ...]
        if masks.ndim != 3:
            raise VisionOutputError("masks must have shape N×H×W or N×1×H×W")
        scores = self._optional_vector(output.get("scores"), len(masks), default=1.0)
        encoded = tuple(
            self._encode_mask(mask >= self.mask_threshold)
            for mask, score in zip(masks, scores, strict=True)
            if float(score) >= self.detection_threshold
        )
        return SegmentationResult(available=True, masks=encoded)

    def _decode_classification(self, output: Mapping[str, Any]) -> ClassificationResult:
        probability: float | None = None
        if "probability" in output:
            probability = self._scalar(output["probability"])
        elif "logit" in output:
            logit = self._scalar(output["logit"])
            if logit >= 0:
                probability = 1 / (1 + math.exp(-logit))
            else:
                exponential = math.exp(logit)
                probability = exponential / (1 + exponential)

        class_probabilities: dict[str, float] = {}
        raw_classes = output.get("class_probabilities")
        if raw_classes is not None:
            if not isinstance(raw_classes, Mapping):
                raise VisionOutputError("class_probabilities must be a mapping")
            class_probabilities = {
                str(name): self._scalar(value) for name, value in raw_classes.items()
            }
        values = ([probability] if probability is not None else []) + list(
            class_probabilities.values()
        )
        if any(value < 0 or value > 1 or not math.isfinite(value) for value in values):
            raise VisionOutputError("Classification probabilities must be finite and in [0, 1]")
        return ClassificationResult(
            available=probability is not None or bool(class_probabilities),
            probability=probability,
            class_probabilities=class_probabilities,
        )

    def _decode_embedding(self, output: Mapping[str, Any]) -> EmbeddingResult:
        if "embedding" not in output:
            return EmbeddingResult(available=False)
        values = tuple(float(value) for value in self._to_numpy(output["embedding"]).reshape(-1))
        if any(not math.isfinite(value) for value in values):
            raise VisionOutputError("Embedding values must be finite")
        return EmbeddingResult(available=True, values=values)

    @staticmethod
    def _encode_mask(mask: np.ndarray) -> RunLengthMask:
        height, width = mask.shape
        counts: list[int] = []
        current = False
        run_length = 0
        for value in mask.reshape(-1):
            pixel = bool(value)
            if pixel == current:
                run_length += 1
            else:
                counts.append(run_length)
                current = pixel
                run_length = 1
        counts.append(run_length)
        return RunLengthMask(
            height=height,
            width=width,
            counts=tuple(counts),
            area_pixels=int(mask.sum()),
        )

    @staticmethod
    def _to_numpy(value: Any) -> np.ndarray:
        if hasattr(value, "detach"):
            value = value.detach()
        if hasattr(value, "cpu"):
            value = value.cpu()
        if hasattr(value, "numpy"):
            value = value.numpy()
        return np.asarray(value)

    def _optional_vector(self, value: Any, length: int, default: float) -> np.ndarray:
        if value is None:
            return np.full(length, default)
        vector = self._to_numpy(value).reshape(-1)
        if len(vector) != length:
            raise VisionOutputError("Model output arrays have incompatible lengths")
        return vector

    def _scalar(self, value: Any) -> float:
        array = self._to_numpy(value).reshape(-1)
        if len(array) != 1:
            raise VisionOutputError("Expected a scalar model output")
        return float(array[0])
