import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../models/system_status.dart';
import '../models/ai_detection_result.dart';
import '../models/multi_angle_result.dart';

/// WebSocket Service
/// Handles real-time communication with Python backend
class WebSocketService {
  // WebSocket connection
  WebSocketChannel? _channel;
  bool _isConnected = false;

  // Backend server configuration
  final String host;
  final int port;

  // Streams for different message types
  final _systemStatusController = StreamController<SystemStatus>.broadcast();
  final _videoFrameController = StreamController<String>.broadcast();
  final _aiResultController = StreamController<AIDetectionResult>.broadcast();
  final _connectionController = StreamController<bool>.broadcast();
  final _errorController = StreamController<String>.broadcast();

  // Completer for awaiting multi-angle analysis result
  Completer<MultiAngleDetectionResult?>? _multiAngleCompleter;

  // Public streams
  Stream<SystemStatus> get systemStatusStream => _systemStatusController.stream;
  Stream<String> get videoFrameStream => _videoFrameController.stream;
  Stream<AIDetectionResult> get aiResultStream => _aiResultController.stream;
  Stream<bool> get connectionStream => _connectionController.stream;
  Stream<String> get errorStream => _errorController.stream;

  /// Check if connected to backend
  bool get isConnected => _isConnected;

  WebSocketService({
    this.host = 'localhost',
    this.port = 8000,
  });

  /// Connect to WebSocket server
  Future<bool> connect() async {
    if (_isConnected) {
      debugPrint('⚠️ Already connected to WebSocket');
      return true;
    }

    try {
      final wsUrl = 'ws://$host:$port/ws';
      debugPrint('🔌 Connecting to WebSocket at $wsUrl');
      
      _channel = WebSocketChannel.connect(Uri.parse(wsUrl));

      // Listen to WebSocket messages
      _channel?.stream.listen(
        (message) {
          _handleMessage(message);
        },
        onError: (error) {
          debugPrint('❌ WebSocket error: $error');
          _isConnected = false;
          _connectionController.add(false);
          _errorController.add(error.toString());
        },
        onDone: () {
          debugPrint('🔌 WebSocket connection closed');
          _isConnected = false;
          _connectionController.add(false);
        },
      );

      _isConnected = true;
      _connectionController.add(true);
      debugPrint('✅ WebSocket connected');
      return true;
    } catch (e) {
      debugPrint('❌ WebSocket connection error: $e');
      _isConnected = false;
      _connectionController.add(false);
      _errorController.add(e.toString());
      return false;
    }
  }

  /// Handle incoming WebSocket messages
  void _handleMessage(dynamic message) {
    try {
      final data = json.decode(message as String);
      final String messageType = data['type'] ?? '';
      final dynamic messageData = data['data'];

      debugPrint('📨 Received message type: $messageType');

      switch (messageType) {
        case 'connection_established':
        case 'status_update':
        case 'hardware_update':
          if (messageData != null) {
            final status = SystemStatus.fromJson(messageData);
            _systemStatusController.add(status);
          }
          break;

        case 'video_frame':
          if (messageData != null && messageData['frame'] != null) {
            final frameBase64 = messageData['frame'] as String;
            _videoFrameController.add(frameBase64);
          }
          break;

        case 'ai_result':
          if (messageData != null) {
            final result = AIDetectionResult.fromJson(messageData);
            _aiResultController.add(result);
          }
          break;

        case 'multi_angle_result':
          debugPrint('📊 Received multi-angle result');
          if (messageData != null && _multiAngleCompleter != null) {
            try {
              final result = MultiAngleDetectionResult.fromJson(messageData);
              _multiAngleCompleter!.complete(result);
              _multiAngleCompleter = null;
            } catch (e) {
              debugPrint('❌ Error parsing multi-angle result: $e');
              _multiAngleCompleter!.completeError(e);
              _multiAngleCompleter = null;
            }
          }
          break;

        case 'scan_started':
        case 'scan_stopped':
        case 'emergency_stop':
          debugPrint('ℹ️ Event: $messageType');
          break;

        case 'error':
          final errorMsg = messageData?['message'] ?? 'Unknown error';
          debugPrint('❌ Error from backend: $errorMsg');
          _errorController.add(errorMsg);
          break;

        default:
          debugPrint('⚠️ Unknown message type: $messageType');
      }
    } catch (e) {
      debugPrint('❌ Error handling message: $e');
      _errorController.add('Failed to parse message: $e');
    }
  }

  /// Disconnect from WebSocket
  void disconnect() {
    _channel?.sink.close();
    _channel = null;
    _isConnected = false;
    _connectionController.add(false);
    debugPrint('🔌 WebSocket disconnected');
  }

  /// Send command to backend
  Future<void> sendCommand(String command, {Map<String, dynamic>? params}) async {
    if (!_isConnected || _channel == null) {
      throw Exception('WebSocket not connected');
    }

    final message = {
      'command': command,
      'params': params ?? {},
    };

    _channel?.sink.add(json.encode(message));
    debugPrint('📤 Sent command: $command');
  }

  /// Start scanning process
  Future<void> startScan() async {
    await sendCommand('START_SCAN');
  }

  /// Stop scanning
  Future<void> stopScan() async {
    await sendCommand('STOP_SCAN');
  }

  /// Emergency stop - halts all operations immediately
  Future<void> emergencyStop() async {
    await sendCommand('EMERGENCY_STOP');
  }

  /// Move linear actuator to specified position (0-100)
  Future<void> moveLinearActuator(int position) async {
    await sendCommand('MOVE_LINEAR', params: {'position': position});
  }

  /// Control pan and tilt servos
  Future<void> setPanTilt({int? pan, int? tilt}) async {
    await sendCommand('SET_PAN_TILT', params: {
      if (pan != null) 'pan': pan,
      if (tilt != null) 'tilt': tilt,
    });
  }

  /// Toggle UV sterilization
  Future<void> toggleUVSterilization(bool active) async {
    await sendCommand('TOGGLE_UV', params: {'active': active});
  }

  /// Trigger AI analysis on current frame
  Future<void> analyzeFrame() async {
    await sendCommand('ANALYZE_FRAME');
  }

  /// Get current system status
  Future<void> getStatus() async {
    await sendCommand('GET_STATUS');
  }

  /// Analyze multiple images (multi-angle detection)
  /// Returns MultiAngleDetectionResult or null if timeout/error
  Future<MultiAngleDetectionResult?> analyzeMultiAngle(
    List<String> imageBase64List,
  ) async {
    if (!_isConnected || _channel == null) {
      throw Exception('WebSocket not connected');
    }

    if (imageBase64List.length != 4) {
      throw Exception('Expected 4 images, got ${imageBase64List.length}');
    }

    try {
      // Create completer for awaiting response
      _multiAngleCompleter = Completer<MultiAngleDetectionResult?>();

      // Send command with images
      final message = {
        'command': 'ANALYZE_MULTI_ANGLE',
        'images': imageBase64List,
      };

      _channel?.sink.add(json.encode(message));
      debugPrint('📤 Sent ANALYZE_MULTI_ANGLE command with ${imageBase64List.length} images');

      // Wait for response with timeout
      final result = await _multiAngleCompleter!.future.timeout(
        const Duration(seconds: 60),
        onTimeout: () {
          debugPrint('⏱️ Multi-angle analysis timeout');
          return null;
        },
      );

      return result;
    } catch (e) {
      debugPrint('❌ Error analyzing multi-angle: $e');
      _multiAngleCompleter = null;
      rethrow;
    }
  }

  /// Dispose resources
  void dispose() {
    disconnect();
    _systemStatusController.close();
    _videoFrameController.close();
    _aiResultController.close();
    _connectionController.close();
    _errorController.close();
  }
}
