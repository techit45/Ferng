# Integration Example: Multi-Angle Detection

## การเชื่อมต่อ Flutter กับ Backend

### 1. อัปเดต AppStateProvider

เพิ่ม field สำหรับเก็บ multi-angle result:

```dart
// ใน app_state_provider.dart
import '../models/multi_angle_result.dart';

class AppStateProvider with ChangeNotifier {
  // ... existing code ...

  // Multi-angle detection result
  MultiAngleDetectionResult? _multiAngleResult;
  MultiAngleDetectionResult? get multiAngleResult => _multiAngleResult;

  // Captured images for 4 angles
  List<String> _capturedImages = []; // base64 strings
  List<String> get capturedImages => _capturedImages;

  int _currentAngleIndex = 0;
  int get currentAngleIndex => _currentAngleIndex;

  /// Capture image for specific angle
  Future<void> captureAngleImage(int angleIndex) async {
    if (angleIndex >= 0 && angleIndex < 4) {
      _currentAngleIndex = angleIndex;

      // Capture current frame
      if (_currentVideoFrame != null) {
        if (_capturedImages.length <= angleIndex) {
          _capturedImages.add(_currentVideoFrame!);
        } else {
          _capturedImages[angleIndex] = _currentVideoFrame!;
        }
        notifyListeners();
      }
    }
  }

  /// Analyze all captured images
  Future<void> analyzeMultiAngle() async {
    if (_capturedImages.length < 4) {
      _lastError = 'Please capture all 4 angles';
      notifyListeners();
      return;
    }

    try {
      _scanState = ScanState.analyzing;
      notifyListeners();

      // Send images to backend for analysis
      final response = await _wsService.analyzeMultiAngle(_capturedImages);

      if (response != null) {
        _multiAngleResult = MultiAngleDetectionResult.fromJson(response);
        _scanState = ScanState.completed;
      } else {
        _scanState = ScanState.error;
        _lastError = 'Analysis failed';
      }

      notifyListeners();
    } catch (e) {
      _scanState = ScanState.error;
      _lastError = e.toString();
      notifyListeners();
    }
  }

  /// Reset multi-angle capture
  void resetMultiAngleCapture() {
    _capturedImages.clear();
    _currentAngleIndex = 0;
    _multiAngleResult = null;
    notifyListeners();
  }
}
```

### 2. อัปเดต WebSocketService

เพิ่ม method สำหรับส่ง multi-angle images:

```dart
// ใน websocket_service.dart
class WebSocketService {
  // ... existing code ...

  /// Send multi-angle images for analysis
  Future<Map<String, dynamic>?> analyzeMultiAngle(
    List<String> imageBase64List,
  ) async {
    if (!_isConnected || _socket == null) {
      return null;
    }

    try {
      // Create completer for response
      final completer = Completer<Map<String, dynamic>>();

      // Listen for analysis result
      final subscription = _socket!.listen((data) {
        if (data is Map && data['type'] == 'multi_angle_result') {
          completer.complete(data['data'] as Map<String, dynamic>);
        }
      });

      // Send command
      _socket!.add(jsonEncode({
        'command': 'ANALYZE_MULTI_ANGLE',
        'images': imageBase64List,
      }));

      // Wait for response with timeout
      final result = await completer.future.timeout(
        const Duration(seconds: 30),
        onTimeout: () => <String, dynamic>{},
      );

      subscription.cancel();
      return result;

    } catch (e) {
      debugPrint('Error analyzing multi-angle: $e');
      return null;
    }
  }
}
```

### 3. สร้าง Capture Screen สำหรับถ่ายภาพ 4 มุม

```dart
// multi_angle_capture_screen.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state_provider.dart';
import '../screens/multi_angle_result_screen.dart';

class MultiAngleCaptureScreen extends StatefulWidget {
  const MultiAngleCaptureScreen({Key? key}) : super(key: key);

  @override
  State<MultiAngleCaptureScreen> createState() =>
      _MultiAngleCaptureScreenState();
}

class _MultiAngleCaptureScreenState extends State<MultiAngleCaptureScreen> {
  final List<String> _angleNames = [
    'ด้านหน้า (Front)',
    'แก้มซ้าย (Left Cheek)',
    'แก้มขวา (Right Cheek)',
    'เพดาน/ลิ้น (Palate/Tongue)',
  ];

  @override
  Widget build(BuildContext context) {
    return Consumer<AppStateProvider>(
      builder: (context, appState, _) {
        final currentAngle = appState.currentAngleIndex;
        final capturedCount = appState.capturedImages.length;
        final allCaptured = capturedCount >= 4;

        return Scaffold(
          appBar: AppBar(
            title: const Text('ถ่ายภาพ 4 มุม'),
          ),
          body: Column(
            children: [
              // Progress indicator
              LinearProgressIndicator(
                value: capturedCount / 4,
              ),

              // Current angle indicator
              Container(
                padding: const EdgeInsets.all(16),
                color: Colors.blue.shade50,
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(Icons.camera_alt, color: Colors.blue),
                    const SizedBox(width: 8),
                    Text(
                      'กำลังถ่าย: ${_angleNames[currentAngle]}',
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
              ),

              // Video stream
              Expanded(
                child: Stack(
                  children: [
                    // Camera feed
                    Center(
                      child: _buildVideoFeed(appState),
                    ),

                    // Angle guide overlay
                    _buildAngleGuide(currentAngle),
                  ],
                ),
              ),

              // Captured images preview
              if (capturedCount > 0)
                Container(
                  height: 100,
                  padding: const EdgeInsets.all(8),
                  child: ListView.builder(
                    scrollDirection: Axis.horizontal,
                    itemCount: 4,
                    itemBuilder: (context, index) {
                      final isCaptured = index < capturedCount;
                      return Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 4),
                        child: Column(
                          children: [
                            Container(
                              width: 70,
                              height: 70,
                              decoration: BoxDecoration(
                                border: Border.all(
                                  color: isCaptured
                                      ? Colors.green
                                      : Colors.grey,
                                  width: 2,
                                ),
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: isCaptured
                                  ? ClipRRect(
                                      borderRadius: BorderRadius.circular(6),
                                      child: Image.memory(
                                        base64Decode(
                                            appState.capturedImages[index]),
                                        fit: BoxFit.cover,
                                      ),
                                    )
                                  : const Center(
                                      child: Icon(
                                        Icons.add_a_photo,
                                        color: Colors.grey,
                                      ),
                                    ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              '${index + 1}',
                              style: TextStyle(
                                color:
                                    isCaptured ? Colors.green : Colors.grey,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
                ),

              // Control buttons
              Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    // Capture button
                    Expanded(
                      child: ElevatedButton.icon(
                        onPressed: allCaptured
                            ? null
                            : () async {
                                await appState.captureAngleImage(currentAngle);

                                // Auto advance to next angle
                                if (currentAngle < 3) {
                                  setState(() {
                                    // Will update via provider
                                  });
                                }
                              },
                        icon: const Icon(Icons.camera),
                        label: Text(
                          allCaptured ? 'ถ่ายครบแล้ว' : 'ถ่ายภาพ',
                        ),
                        style: ElevatedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 16),
                        ),
                      ),
                    ),

                    const SizedBox(width: 16),

                    // Analyze button
                    Expanded(
                      child: ElevatedButton.icon(
                        onPressed: allCaptured
                            ? () => _analyzeImages(context, appState)
                            : null,
                        icon: const Icon(Icons.analytics),
                        label: const Text('วิเคราะห์'),
                        style: ElevatedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 16),
                          backgroundColor: Colors.green,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildVideoFeed(AppStateProvider appState) {
    final frame = appState.currentVideoFrame;

    if (frame == null) {
      return const Center(
        child: CircularProgressIndicator(),
      );
    }

    try {
      return Image.memory(
        base64Decode(frame),
        fit: BoxFit.contain,
      );
    } catch (e) {
      return const Center(
        child: Text('Error loading video'),
      );
    }
  }

  Widget _buildAngleGuide(int angleIndex) {
    return Positioned(
      top: 16,
      left: 16,
      right: 16,
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: Colors.black.withOpacity(0.7),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              _angleNames[angleIndex],
              style: const TextStyle(
                color: Colors.white,
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              _getAngleInstructions(angleIndex),
              style: const TextStyle(
                color: Colors.white,
                fontSize: 14,
              ),
            ),
          ],
        ),
      ),
    );
  }

  String _getAngleInstructions(int angleIndex) {
    switch (angleIndex) {
      case 0:
        return 'เปิดปากกว้างและมองตรงเข้ากล้อง';
      case 1:
        return 'หันหน้าเข้าหากล้องและเปิดปากให้เห็นแก้มซ้าย';
      case 2:
        return 'หันหน้าเข้าหากล้องและเปิดปากให้เห็นแก้มขวา';
      case 3:
        return 'แลบลิ้นและเงยหน้าเล็กน้อยให้เห็นเพดานปาก';
      default:
        return '';
    }
  }

  Future<void> _analyzeImages(
    BuildContext context,
    AppStateProvider appState,
  ) async {
    // Show loading
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => const Center(
        child: CircularProgressIndicator(),
      ),
    );

    // Analyze
    await appState.analyzeMultiAngle();

    // Hide loading
    if (context.mounted) {
      Navigator.of(context).pop();
    }

    // Show result
    if (appState.multiAngleResult != null && context.mounted) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute(
          builder: (context) => MultiAngleResultScreen(
            result: appState.multiAngleResult!,
          ),
        ),
      );
    } else if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(appState.lastError ?? 'Analysis failed'),
          backgroundColor: Colors.red,
        ),
      );
    }
  }
}
```

### 4. อัปเดต Backend Endpoint

ในไฟล์ `backend/main.py` เพิ่ม handler:

```python
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # ... existing code ...

    elif command == "ANALYZE_MULTI_ANGLE":
        # Get images from payload
        images_base64 = data.get("images", [])

        if len(images_base64) != 4:
            await websocket.send_json({
                "type": "error",
                "message": "Expected 4 images"
            })
            continue

        # Decode images
        images = []
        for img_b64 in images_base64:
            img_bytes = base64.b64decode(img_b64)
            img_array = np.frombuffer(img_bytes, dtype=np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            images.append(img)

        # Run multi-angle detection
        result = ai_handler.detector.detect_multi_angle(images)

        # Add images back to result
        for i, angle_result in enumerate(result["angle_results"]):
            angle_result["image_base64"] = images_base64[i]

        # Send result
        await websocket.send_json({
            "type": "multi_angle_result",
            "data": result
        })
```

## 🎯 Complete Flow

```
1. User opens MultiAngleCaptureScreen
2. Captures images for 4 angles (Front, Left, Right, Palate)
3. Clicks "วิเคราะห์" button
4. AppState sends images to Backend via WebSocket
5. Backend runs TFLite detection on all 4 images
6. Backend returns MultiAngleDetectionResult
7. Navigate to MultiAngleResultScreen
8. User can:
   - View 4 images in grid
   - Click to enlarge any image
   - Toggle detection boxes on/off
   - See risk assessment
   - View detailed findings
```

## 📊 Example Backend Response

```json
{
  "detected": true,
  "total_detections": 2,
  "angle_results": [
    {
      "angle": "Front",
      "angle_index": 0,
      "detections": [
        {
          "bbox": [120, 150, 180, 200],
          "score": 0.92,
          "class_id": 0,
          "class_name": "cancer_inner",
          "class": "cancer_inner",
          "severity": 5,
          "priority": "CRITICAL",
          "color": [0, 0, 255],
          "description": "มะเร็งช่องปากด้านใน - ต้องรีบปรึกษาแพทย์ทันที"
        }
      ],
      "detection_count": 1,
      "image_base64": "/9j/4AAQSkZJRg..."
    }
  ],
  "severity_stats": {
    "critical_count": 1,
    "high_count": 1,
    "moderate_count": 0,
    "low_count": 0,
    "normal_count": 0,
    "class_distribution": {
      "cancer_inner": 1,
      "ulcer": 1
    }
  },
  "risk_assessment": {
    "risk_level": "High",
    "risk_score": 88,
    "recommendation": "⚠️ พบความผิดปกติร้ายแรง - กรุณาพบแพทย์ทันที เพื่อตรวจชิ้นเนื้อ (Biopsy)",
    "max_severity": 5,
    "avg_severity": 4.0,
    "total_findings": 2
  },
  "model_version": "TFLite YOLOv8",
  "confidence_threshold": 0.5,
  "timestamp": "2026-01-26T23:30:00.000Z"
}
```
