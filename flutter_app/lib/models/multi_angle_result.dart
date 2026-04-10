/// Multi-Angle Detection Result Model
/// Represents detection results from multiple camera angles
class MultiAngleDetectionResult {
  final bool detected;
  final int totalDetections;
  final List<AngleDetection> angleResults;
  final SeverityStats severityStats;
  final RiskAssessment riskAssessment;
  final String modelVersion;
  final double confidenceThreshold;
  final DateTime timestamp;

  MultiAngleDetectionResult({
    required this.detected,
    required this.totalDetections,
    required this.angleResults,
    required this.severityStats,
    required this.riskAssessment,
    required this.modelVersion,
    required this.confidenceThreshold,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();

  factory MultiAngleDetectionResult.fromJson(Map<String, dynamic> json) {
    return MultiAngleDetectionResult(
      detected: json['detected'] ?? false,
      totalDetections: json['total_detections'] ?? 0,
      angleResults: (json['angle_results'] as List<dynamic>?)
              ?.map((e) => AngleDetection.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      severityStats: SeverityStats.fromJson(
          json['severity_stats'] as Map<String, dynamic>? ?? {}),
      riskAssessment: RiskAssessment.fromJson(
          json['risk_assessment'] as Map<String, dynamic>? ?? {}),
      modelVersion: json['model_version'] ?? 'Unknown',
      confidenceThreshold: (json['confidence_threshold'] ?? 0.5).toDouble(),
      timestamp: json['timestamp'] != null
          ? DateTime.parse(json['timestamp'])
          : DateTime.now(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'detected': detected,
      'total_detections': totalDetections,
      'angle_results': angleResults.map((e) => e.toJson()).toList(),
      'severity_stats': severityStats.toJson(),
      'risk_assessment': riskAssessment.toJson(),
      'model_version': modelVersion,
      'confidence_threshold': confidenceThreshold,
      'timestamp': timestamp.toIso8601String(),
    };
  }
}

/// Detection result for a single camera angle
class AngleDetection {
  final String angle;
  final int angleIndex;
  final List<Detection> detections;
  final int detectionCount;
  final String? imageBase64; // Base64 encoded image for this angle

  AngleDetection({
    required this.angle,
    required this.angleIndex,
    required this.detections,
    required this.detectionCount,
    this.imageBase64,
  });

  factory AngleDetection.fromJson(Map<String, dynamic> json) {
    return AngleDetection(
      angle: json['angle'] ?? '',
      angleIndex: json['angle_index'] ?? 0,
      detections: (json['detections'] as List<dynamic>?)
              ?.map((e) => Detection.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      detectionCount: json['detection_count'] ?? 0,
      imageBase64: json['image_base64'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'angle': angle,
      'angle_index': angleIndex,
      'detections': detections.map((e) => e.toJson()).toList(),
      'detection_count': detectionCount,
      'image_base64': imageBase64,
    };
  }
}

/// Individual detection (bounding box + classification)
class Detection {
  final List<int> bbox; // [x1, y1, x2, y2]
  final double score;
  final int classId;
  final String className;
  final int severity;
  final String priority;
  final List<int> color; // BGR color
  final String description;

  Detection({
    required this.bbox,
    required this.score,
    required this.classId,
    required this.className,
    required this.severity,
    required this.priority,
    required this.color,
    required this.description,
  });

  factory Detection.fromJson(Map<String, dynamic> json) {
    return Detection(
      bbox: List<int>.from(json['bbox'] ?? [0, 0, 0, 0]),
      score: (json['score'] ?? 0.0).toDouble(),
      classId: json['class_id'] ?? 0,
      className: json['class_name'] ?? json['class'] ?? 'Unknown',
      severity: json['severity'] ?? 0,
      priority: json['priority'] ?? 'NORMAL',
      color: List<int>.from(json['color'] ?? [128, 128, 128]),
      description: json['description'] ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'bbox': bbox,
      'score': score,
      'class_id': classId,
      'class_name': className,
      'severity': severity,
      'priority': priority,
      'color': color,
      'description': description,
    };
  }

  /// Get confidence as percentage string
  String get scorePercentage => '${(score * 100).toStringAsFixed(1)}%';

  /// Get bounding box coordinates
  int get x1 => bbox.isNotEmpty ? bbox[0] : 0;
  int get y1 => bbox.length > 1 ? bbox[1] : 0;
  int get x2 => bbox.length > 2 ? bbox[2] : 0;
  int get y2 => bbox.length > 3 ? bbox[3] : 0;

  /// Get width and height
  int get width => x2 - x1;
  int get height => y2 - y1;
}

/// Severity statistics across all angles
class SeverityStats {
  final int criticalCount;
  final int highCount;
  final int moderateCount;
  final int lowCount;
  final int normalCount;
  final Map<String, int> classDistribution;

  SeverityStats({
    required this.criticalCount,
    required this.highCount,
    required this.moderateCount,
    required this.lowCount,
    required this.normalCount,
    required this.classDistribution,
  });

  factory SeverityStats.fromJson(Map<String, dynamic> json) {
    return SeverityStats(
      criticalCount: json['critical_count'] ?? 0,
      highCount: json['high_count'] ?? 0,
      moderateCount: json['moderate_count'] ?? 0,
      lowCount: json['low_count'] ?? 0,
      normalCount: json['normal_count'] ?? 0,
      classDistribution: Map<String, int>.from(
          json['class_distribution'] as Map<dynamic, dynamic>? ?? {}),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'critical_count': criticalCount,
      'high_count': highCount,
      'moderate_count': moderateCount,
      'low_count': lowCount,
      'normal_count': normalCount,
      'class_distribution': classDistribution,
    };
  }

  int get totalCount =>
      criticalCount + highCount + moderateCount + lowCount + normalCount;
}

/// Risk assessment result
class RiskAssessment {
  final String riskLevel; // Low, Medium, High
  final int riskScore; // 0-100
  final String recommendation;
  final int maxSeverity;
  final double avgSeverity;
  final int totalFindings;

  RiskAssessment({
    required this.riskLevel,
    required this.riskScore,
    required this.recommendation,
    required this.maxSeverity,
    required this.avgSeverity,
    required this.totalFindings,
  });

  factory RiskAssessment.fromJson(Map<String, dynamic> json) {
    return RiskAssessment(
      riskLevel: json['risk_level'] ?? 'Low',
      riskScore: json['risk_score'] ?? 0,
      recommendation: json['recommendation'] ?? '',
      maxSeverity: json['max_severity'] ?? 0,
      avgSeverity: (json['avg_severity'] ?? 0.0).toDouble(),
      totalFindings: json['total_findings'] ?? 0,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'risk_level': riskLevel,
      'risk_score': riskScore,
      'recommendation': recommendation,
      'max_severity': maxSeverity,
      'avg_severity': avgSeverity,
      'total_findings': totalFindings,
    };
  }
}
