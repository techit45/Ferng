/// Scanning State Enumeration
enum ScanState {
  idle,
  preparing,
  scanning,
  analyzing,
  completed,
  error,
  emergencyStopped,
}

extension ScanStateExtension on ScanState {
  String get displayName {
    switch (this) {
      case ScanState.idle:
        return 'Idle';
      case ScanState.preparing:
        return 'Preparing...';
      case ScanState.scanning:
        return 'Scanning';
      case ScanState.analyzing:
        return 'Analyzing';
      case ScanState.completed:
        return 'Completed';
      case ScanState.error:
        return 'Error';
      case ScanState.emergencyStopped:
        return 'Emergency Stopped';
    }
  }

  bool get isActive =>
      this == ScanState.preparing ||
      this == ScanState.scanning ||
      this == ScanState.analyzing;

  bool get canStartScan => this == ScanState.idle || this == ScanState.completed;
}
