from app.models.vision_contracts import (
    ClassificationResult,
    DetectionResult,
    EmbeddingResult,
    SegmentationResult,
    VisionPrediction,
)


class MockVisionModel:
    """Contrato temporário. Não infere doença a partir da imagem."""

    version = "mock-vision-0.1.0"

    def detect(self, _: bytes) -> DetectionResult:
        return DetectionResult(available=False)

    def segment(
        self, _: bytes, detections: DetectionResult | None = None
    ) -> SegmentationResult:
        return SegmentationResult(available=False)

    def classify(
        self, _: bytes, segmentation: SegmentationResult | None = None
    ) -> ClassificationResult:
        return ClassificationResult(available=False)

    def embed(
        self, _: bytes, segmentation: SegmentationResult | None = None
    ) -> EmbeddingResult:
        return EmbeddingResult(available=False)

    def predict(self, image: bytes) -> VisionPrediction:
        detection = self.detect(image)
        segmentation = self.segment(image, detection)
        classification = self.classify(image, segmentation)
        embedding = self.embed(image, segmentation)
        return VisionPrediction(
            probability=None,
            version=self.version,
            available=False,
            detection=detection,
            segmentation=segmentation,
            classification=classification,
            embedding=embedding,
        )
