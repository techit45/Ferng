import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/system_status.dart';
import '../models/ai_detection_result.dart';
import '../models/multi_angle_result.dart';
import '../models/scan_state.dart';
import '../services/websocket_service.dart';

/// Application State Provider
/// Manages the entire application state using Provider pattern
class AppStateProvider with ChangeNotifier {
  final WebSocketService _wsService;

  // Connection state
  bool _isConnected = false;
  bool get isConnected => _isConnected;

  // System status
  SystemStatus _systemStatus = SystemStatus.initial();
  SystemStatus get systemStatus => _systemStatus;

  // Scanning state
  ScanState _scanState = ScanState.idle;
  ScanState get scanState => _scanState;

  // Video frame (base64 encoded)
  String? _currentVideoFrame;
  String? get currentVideoFrame => _currentVideoFrame;

  // AI detection results
  AIDetectionResult? _lastAIResult;
  AIDetectionResult? get lastAIResult => _lastAIResult;

  // Multi-angle detection result
  MultiAngleDetectionResult? _multiAngleResult;
  MultiAngleDetectionResult? get multiAngleResult => _multiAngleResult;

  // Captured images for 4 angles (base64 encoded)
  final List<String> _capturedImages = [];
  List<String> get capturedImages => List.unmodifiable(_capturedImages);

  // Current angle index being captured (0-3)
  int _currentAngleIndex = 0;
  int get currentAngleIndex => _currentAngleIndex;

  // Angle names
  static const List<String> angleNames = [
    'ด้านหน้า (Front)',
    'แก้มซ้าย (Left Cheek)',
    'แก้มขวา (Right Cheek)',
    'เพดาน/ลิ้น (Palate/Tongue)',
  ];

  // Scanning progress (0.0 - 1.0)
  double _scanProgress = 0.0;
  double get scanProgress => _scanProgress;

  // Error messages
  String? _lastError;
  String? get lastError => _lastError;

  // Stream subscriptions
  StreamSubscription? _systemStatusSubscription;
  StreamSubscription? _videoFrameSubscription;
  StreamSubscription? _aiResultSubscription;
  StreamSubscription? _connectionSubscription;
  StreamSubscription? _errorSubscription;

  AppStateProvider({String host = 'localhost', int port = 8000})
      : _wsService = WebSocketService(host: host, port: port) {
    _initializeListeners();
  }

  /// Initialize stream listeners
  void _initializeListeners() {
    // Listen to system status updates
    _systemStatusSubscription = _wsService.systemStatusStream.listen((status) {
      _systemStatus = status;
      notifyListeners();
    });

    // Listen to video frames
    _videoFrameSubscription = _wsService.videoFrameStream.listen((frame) {
      _currentVideoFrame = frame;
      notifyListeners();
    });

    // Listen to AI results
    _aiResultSubscription = _wsService.aiResultStream.listen((result) {
      _lastAIResult = result;
      if (result.detected) {
        _scanState = ScanState.analyzing;
      }
      notifyListeners();
    });

    // Listen to connection status
    _connectionSubscription = _wsService.connectionStream.listen((connected) {
      _isConnected = connected;
      if (!connected) {
        _scanState = ScanState.idle;
      }
      notifyListeners();
    });

    // Listen to errors
    _errorSubscription = _wsService.errorStream.listen((error) {
      _lastError = error;
      _scanState = ScanState.error;
      notifyListeners();
    });
  }

  /// Connect to backend server
  Future<bool> connect() async {
    try {
      final success = await _wsService.connect();
      if (success) {
        _isConnected = true;
        // Get initial status
        await _wsService.getStatus();
      }
      notifyListeners();
      return success;
    } catch (e) {
      _lastError = 'Connection failed: $e';
      _isConnected = false;
      notifyListeners();
      return false;
    }
  }

  /// Disconnect from backend
  void disconnect() {
    _wsService.disconnect();
    _isConnected = false;
    _scanState = ScanState.idle;
    notifyListeners();
  }

  /// Start scanning process
  Future<void> startScan() async {
    if (!_isConnected) {
      _lastError = 'Not connected to backend';
      notifyListeners();
      return;
    }

    try {
      _scanState = ScanState.preparing;
      _scanProgress = 0.0;
      _lastAIResult = null;
      notifyListeners();

      await _wsService.startScan();

      _scanState = ScanState.scanning;
      notifyListeners();

      // Simulate progress (in real app, backend would send progress updates)
      _simulateScanProgress();
    } catch (e) {
      _lastError = 'Failed to start scan: $e';
      _scanState = ScanState.error;
      notifyListeners();
    }
  }

  /// Simulate scan progress (replace with real progress from backend)
  Future<void> _simulateScanProgress() async {
    for (int i = 0; i <= 100; i++) {
      if (_scanState != ScanState.scanning) break;
      
      _scanProgress = i / 100.0;
      notifyListeners();
      
      await Future.delayed(const Duration(milliseconds: 100));
      
      // Trigger AI analysis at 50% and 80%
      if (i == 50 || i == 80) {
        await analyzeFrame();
      }
    }

    if (_scanState == ScanState.scanning) {
      _scanState = ScanState.completed;
      notifyListeners();
    }
  }

  /// Stop scanning
  Future<void> stopScan() async {
    try {
      await _wsService.stopScan();
      _scanState = ScanState.idle;
      _scanProgress = 0.0;
      notifyListeners();
    } catch (e) {
      _lastError = 'Failed to stop scan: $e';
      notifyListeners();
    }
  }

  /// Emergency stop
  Future<void> emergencyStop() async {
    try {
      await _wsService.emergencyStop();
      _scanState = ScanState.emergencyStopped;
      _scanProgress = 0.0;
      notifyListeners();
    } catch (e) {
      _lastError = 'Emergency stop failed: $e';
      notifyListeners();
    }
  }

  /// Move linear actuator
  Future<void> moveLinearActuator(int position) async {
    try {
      await _wsService.moveLinearActuator(position);
    } catch (e) {
      _lastError = 'Failed to move actuator: $e';
      notifyListeners();
    }
  }

  /// Control pan/tilt
  Future<void> setPanTilt({int? pan, int? tilt}) async {
    try {
      await _wsService.setPanTilt(pan: pan, tilt: tilt);
    } catch (e) {
      _lastError = 'Failed to set pan/tilt: $e';
      notifyListeners();
    }
  }

  /// Toggle UV sterilization
  Future<void> toggleUVSterilization(bool active) async {
    try {
      await _wsService.toggleUVSterilization(active);
    } catch (e) {
      _lastError = 'Failed to toggle UV: $e';
      notifyListeners();
    }
  }

  /// Analyze current frame with AI
  Future<void> analyzeFrame() async {
    try {
      await _wsService.analyzeFrame();
    } catch (e) {
      _lastError = 'Failed to analyze frame: $e';
      notifyListeners();
    }
  }

  /// Reset to home position
  Future<void> resetToHome() async {
    try {
      await stopScan();
      _scanState = ScanState.idle;
      _scanProgress = 0.0;
      _lastAIResult = null;
      _currentVideoFrame = null;
      notifyListeners();
    } catch (e) {
      _lastError = 'Failed to reset: $e';
      notifyListeners();
    }
  }

  /// Clear error message
  void clearError() {
    _lastError = null;
    notifyListeners();
  }

  // ===================================================================
  // MULTI-ANGLE DETECTION METHODS
  // ===================================================================

  /// Get current angle name
  String get currentAngleName {
    if (_currentAngleIndex >= 0 && _currentAngleIndex < angleNames.length) {
      return angleNames[_currentAngleIndex];
    }
    return 'Unknown';
  }

  /// Check if all angles are captured
  bool get allAnglesCaptured => _capturedImages.length >= 4;

  /// Capture image for specific angle
  Future<void> captureAngleImage([int? angleIndex]) async {
    if (!_isConnected) {
      _lastError = 'Not connected to backend';
      notifyListeners();
      return;
    }

    try {
      final index = angleIndex ?? _currentAngleIndex;

      if (index < 0 || index >= 4) {
        _lastError = 'Invalid angle index: $index';
        notifyListeners();
        return;
      }

      // Use current video frame
      if (_currentVideoFrame == null) {
        _lastError = 'No video frame available';
        notifyListeners();
        return;
      }

      // Store the captured image
      if (_capturedImages.length <= index) {
        // Add new image
        _capturedImages.add(_currentVideoFrame!);
      } else {
        // Replace existing image at this index
        _capturedImages[index] = _currentVideoFrame!;
      }

      debugPrint('✅ Captured ${angleNames[index]} (${_capturedImages.length}/4)');

      // Auto advance to next angle if not at the end
      if (index < 3 && _capturedImages.length == index + 1) {
        _currentAngleIndex = index + 1;
      }

      notifyListeners();
    } catch (e) {
      _lastError = 'Failed to capture image: $e';
      debugPrint('❌ Capture error: $e');
      notifyListeners();
    }
  }

  /// Set current angle index manually
  void setCurrentAngleIndex(int index) {
    if (index >= 0 && index < 4) {
      _currentAngleIndex = index;
      notifyListeners();
    }
  }

  /// Delete captured image at specific angle
  void deleteCapturedImage(int index) {
    if (index >= 0 && index < _capturedImages.length) {
      _capturedImages.removeAt(index);
      notifyListeners();
    }
  }

  /// Analyze all captured images (multi-angle detection)
  Future<void> analyzeMultiAngle() async {
    if (!_isConnected) {
      _lastError = 'Not connected to backend';
      notifyListeners();
      return;
    }

    if (_capturedImages.length < 4) {
      _lastError = 'กรุณาถ่ายภาพครบทั้ง 4 มุม (ถ่ายแล้ว ${_capturedImages.length}/4)';
      notifyListeners();
      return;
    }

    try {
      _scanState = ScanState.analyzing;
      _scanProgress = 0.0;
      notifyListeners();

      debugPrint('🔍 Analyzing ${_capturedImages.length} images...');

      // Send images to backend for analysis
      final result = await _wsService.analyzeMultiAngle(_capturedImages);

      if (result != null) {
        _multiAngleResult = result;
        _scanState = ScanState.completed;
        _scanProgress = 1.0;

        debugPrint('✅ Analysis complete:');
        debugPrint('   - Detected: ${result.detected}');
        debugPrint('   - Total detections: ${result.totalDetections}');
        debugPrint('   - Risk level: ${result.riskAssessment.riskLevel}');
      } else {
        _scanState = ScanState.error;
        _lastError = 'Analysis failed - no result returned';
        debugPrint('❌ Analysis failed: no result');
      }

      notifyListeners();
    } catch (e) {
      _scanState = ScanState.error;
      _lastError = 'การวิเคราะห์ล้มเหลว: $e';
      debugPrint('❌ Analysis error: $e');
      notifyListeners();
    }
  }

  /// Reset multi-angle capture
  void resetMultiAngleCapture() {
    _capturedImages.clear();
    _currentAngleIndex = 0;
    _multiAngleResult = null;
    _scanState = ScanState.idle;
    _scanProgress = 0.0;
    debugPrint('🔄 Multi-angle capture reset');
    notifyListeners();
  }

  /// Start multi-angle capture mode
  Future<void> startMultiAngleCapture() async {
    resetMultiAngleCapture();
    _scanState = ScanState.preparing;
    notifyListeners();
    debugPrint('🎬 Multi-angle capture started');
  }

  @override
  void dispose() {
    _systemStatusSubscription?.cancel();
    _videoFrameSubscription?.cancel();
    _aiResultSubscription?.cancel();
    _connectionSubscription?.cancel();
    _errorSubscription?.cancel();
    _wsService.dispose();
    super.dispose();
  }
}
