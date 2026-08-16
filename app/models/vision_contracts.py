from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class BoundingBox:
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    confidence: float
    label: str = "lesion"

    def __post_init__(self) -> None:
        coordinates = (self.x_min, self.y_min, self.x_max, self.y_max)
        if any(not math.isfinite(value) for value in coordinates):
            raise ValueError("Bounding box coordinates must be finite")
        if self.x_max < self.x_min or self.y_max < self.y_min:
            raise ValueError("Bounding box maximums must be greater than minimums")
        if not 0 <= self.confidence <= 1:
            raise ValueError("Bounding box confidence must be between 0 and 1")


@dataclass(frozen=True)
class DetectionResult:
    available: bool
    detections: tuple[BoundingBox, ...] = ()


@dataclass(frozen=True)
class RunLengthMask:
    height: int
    width: int
    counts: tuple[int, ...]
    area_pixels: int

    def __post_init__(self) -> None:
        pixel_count = self.height * self.width
        if self.height <= 0 or self.width <= 0:
            raise ValueError("Mask dimensions must be positive")
        if any(count < 0 for count in self.counts) or sum(self.counts) != pixel_count:
            raise ValueError("Run-length counts must cover the complete mask")
        if not 0 <= self.area_pixels <= pixel_count:
            raise ValueError("Mask area must fit its dimensions")


@dataclass(frozen=True)
class SegmentationResult:
    available: bool
    masks: tuple[RunLengthMask, ...] = ()


@dataclass(frozen=True)
class ClassificationResult:
    available: bool
    probability: float | None = None
    class_probabilities: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class EmbeddingResult:
    available: bool
    values: tuple[float, ...] = ()

    @property
    def dimension(self) -> int:
        return len(self.values)


@dataclass(frozen=True)
class VisionPrediction:
    probability: float | None
    version: str
    available: bool
    components_available: tuple[str, ...] = ()
    detection: DetectionResult = field(default_factory=lambda: DetectionResult(False))
    segmentation: SegmentationResult = field(default_factory=lambda: SegmentationResult(False))
    classification: ClassificationResult = field(
        default_factory=lambda: ClassificationResult(False)
    )
    embedding: EmbeddingResult = field(default_factory=lambda: EmbeddingResult(False))


@runtime_checkable
class LesionDetector(Protocol):
    def detect(self, image: bytes) -> DetectionResult: ...


@runtime_checkable
class LesionSegmenter(Protocol):
    def segment(
        self, image: bytes, detections: DetectionResult | None = None
    ) -> SegmentationResult: ...


@runtime_checkable
class VisualClassifier(Protocol):
    def classify(
        self, image: bytes, segmentation: SegmentationResult | None = None
    ) -> ClassificationResult: ...


@runtime_checkable
class VisualEmbeddingExtractor(Protocol):
    def embed(
        self, image: bytes, segmentation: SegmentationResult | None = None
    ) -> EmbeddingResult: ...


@runtime_checkable
class VisionModel(Protocol):
    version: str

    def predict(self, image: bytes) -> VisionPrediction: ...
