/// System Status Model
/// Represents the current state of the hardware system
class SystemStatus {
  final bool systemReady;
  final int linearPosition;
  final int panAngle;
  final int tiltAngle;
  final bool uvActive;
  final DateTime timestamp;

  SystemStatus({
    required this.systemReady,
    required this.linearPosition,
    required this.panAngle,
    required this.tiltAngle,
    required this.uvActive,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();

  factory SystemStatus.fromJson(Map<String, dynamic> json) {
    return SystemStatus(
      systemReady: json['system_ready'] ?? false,
      linearPosition: json['linear_position'] ?? 0,
      panAngle: json['pan_angle'] ?? 90,
      tiltAngle: json['tilt_angle'] ?? 90,
      uvActive: json['uv_active'] ?? false,
      timestamp: json['timestamp'] != null
          ? DateTime.parse(json['timestamp'])
          : DateTime.now(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'system_ready': systemReady,
      'linear_position': linearPosition,
      'pan_angle': panAngle,
      'tilt_angle': tiltAngle,
      'uv_active': uvActive,
      'timestamp': timestamp.toIso8601String(),
    };
  }

  SystemStatus copyWith({
    bool? systemReady,
    int? linearPosition,
    int? panAngle,
    int? tiltAngle,
    bool? uvActive,
    DateTime? timestamp,
  }) {
    return SystemStatus(
      systemReady: systemReady ?? this.systemReady,
      linearPosition: linearPosition ?? this.linearPosition,
      panAngle: panAngle ?? this.panAngle,
      tiltAngle: tiltAngle ?? this.tiltAngle,
      uvActive: uvActive ?? this.uvActive,
      timestamp: timestamp ?? this.timestamp,
    );
  }

  static SystemStatus initial() {
    return SystemStatus(
      systemReady: true,
      linearPosition: 0,
      panAngle: 90,
      tiltAngle: 90,
      uvActive: false,
    );
  }
}
