/// AI Detection Result Model
/// Represents the results from oral lesion detection AI
class AIDetectionResult {
  final bool detected;
  final double confidence;
  final BoundingBox? bbox;
  final String? classification;
  final DateTime timestamp;

  AIDetectionResult({
    required this.detected,
    required this.confidence,
    this.bbox,
    this.classification,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();

  factory AIDetectionResult.fromJson(Map<String, dynamic> json) {
    return AIDetectionResult(
      detected: json['detected'] ?? false,
      confidence: (json['confidence'] ?? 0.0).toDouble(),
      bbox: json['bbox'] != null
          ? BoundingBox.fromList(List<int>.from(json['bbox']))
          : null,
      classification: json['classification'],
      timestamp: json['timestamp'] != null
          ? DateTime.parse(json['timestamp'])
          : DateTime.now(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'detected': detected,
      'confidence': confidence,
      'bbox': bbox?.toList(),
      'classification': classification,
      'timestamp': timestamp.toIso8601String(),
    };
  }

  /// Get confidence as percentage string
  String get confidencePercentage => '${(confidence * 100).toStringAsFixed(1)}%';

  /// Check if detection is high confidence (>70%)
  bool get isHighConfidence => confidence > 0.7;
}

/// Bounding Box Model for AI detections
class BoundingBox {
  final int x;
  final int y;
  final int width;
  final int height;

  BoundingBox({
    required this.x,
    required this.y,
    required this.width,
    required this.height,
  });

  factory BoundingBox.fromList(List<int> list) {
    if (list.length != 4) {
      throw ArgumentError('Bounding box must have 4 values [x, y, width, height]');
    }
    return BoundingBox(
      x: list[0],
      y: list[1],
      width: list[2],
      height: list[3],
    );
  }

  List<int> toList() => [x, y, width, height];

  @override
  String toString() => 'BoundingBox(x: $x, y: $y, w: $width, h: $height)';
}
