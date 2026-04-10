import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state_provider.dart';
import '../utils/app_theme.dart';
import 'multi_angle_result_screen.dart';

/// Multi-Angle Capture Screen
/// Allows user to capture images from 4 different angles
class MultiAngleCaptureScreen extends StatefulWidget {
  const MultiAngleCaptureScreen({Key? key}) : super(key: key);

  @override
  State<MultiAngleCaptureScreen> createState() =>
      _MultiAngleCaptureScreenState();
}

class _MultiAngleCaptureScreenState extends State<MultiAngleCaptureScreen> {
  bool _isAnalyzing = false;

  @override
  void initState() {
    super.initState();
    // Reset capture when entering this screen
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<AppStateProvider>().startMultiAngleCapture();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.white,
      appBar: AppBar(
        backgroundColor: AppTheme.primaryBlue,
        foregroundColor: AppTheme.white,
        title: const Text('ถ่ายภาพ 4 มุม'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () {
              context.read<AppStateProvider>().resetMultiAngleCapture();
            },
            tooltip: 'เริ่มใหม่',
          ),
        ],
      ),
      body: Consumer<AppStateProvider>(
        builder: (context, appState, _) {
          final currentAngle = appState.currentAngleIndex;
          final capturedCount = appState.capturedImages.length;
          final allCaptured = appState.allAnglesCaptured;

          return Column(
            children: [
              // Progress indicator
              _buildProgressIndicator(capturedCount),

              // Current angle indicator
              _buildAngleIndicator(appState),

              // Video stream with guide overlay
              Expanded(
                child: Stack(
                  children: [
                    // Camera feed
                    Center(
                      child: _buildVideoFeed(appState),
                    ),

                    // Angle guide overlay
                    _buildAngleGuide(currentAngle),

                    // Capture instruction
                    Positioned(
                      bottom: 16,
                      left: 16,
                      right: 16,
                      child: _buildCaptureInstruction(currentAngle),
                    ),
                  ],
                ),
              ),

              // Captured images preview
              if (capturedCount > 0)
                _buildCapturedPreview(appState),

              // Control buttons
              _buildControlButtons(context, appState, allCaptured),
            ],
          );
        },
      ),
    );
  }

  /// Progress indicator
  Widget _buildProgressIndicator(int capturedCount) {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 4,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        children: [
          LinearProgressIndicator(
            value: capturedCount / 4,
            backgroundColor: AppTheme.softGrey,
            valueColor: AlwaysStoppedAnimation<Color>(AppTheme.primaryBlue),
            minHeight: 6,
          ),
          Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(
                  Icons.camera_alt,
                  size: 20,
                  color: AppTheme.primaryBlue,
                ),
                const SizedBox(width: 8),
                Text(
                  'ถ่ายแล้ว $capturedCount/4 มุม',
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: AppTheme.primaryBlue,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  /// Current angle indicator
  Widget _buildAngleIndicator(AppStateProvider appState) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      color: AppTheme.primaryBlue.withOpacity(0.1),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: const BoxDecoration(
              color: AppTheme.primaryBlue,
              shape: BoxShape.circle,
            ),
            child: Text(
              '${appState.currentAngleIndex + 1}',
              style: const TextStyle(
                color: AppTheme.white,
                fontWeight: FontWeight.bold,
                fontSize: 18,
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              appState.currentAngleName,
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
              textAlign: TextAlign.center,
            ),
          ),
        ],
      ),
    );
  }

  /// Video feed display
  Widget _buildVideoFeed(AppStateProvider appState) {
    final frame = appState.currentVideoFrame;

    if (frame == null) {
      return Container(
        color: Colors.black,
        child: const Center(
          child: CircularProgressIndicator(
            color: AppTheme.white,
          ),
        ),
      );
    }

    try {
      final Uint8List bytes = base64Decode(frame);
      return Image.memory(
        bytes,
        fit: BoxFit.contain,
        width: double.infinity,
      );
    } catch (e) {
      return Container(
        color: Colors.black,
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(
                Icons.error_outline,
                color: Colors.red,
                size: 48,
              ),
              const SizedBox(height: 8),
              Text(
                'Error loading video: $e',
                style: const TextStyle(color: Colors.white),
              ),
            ],
          ),
        ),
      );
    }
  }

  /// Angle guide overlay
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
        child: Row(
          children: [
            const Icon(
              Icons.info_outline,
              color: AppTheme.white,
              size: 24,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                _getAngleInstructions(angleIndex),
                style: const TextStyle(
                  color: AppTheme.white,
                  fontSize: 14,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Capture instruction
  Widget _buildCaptureInstruction(int angleIndex) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.primaryBlue.withOpacity(0.9),
        borderRadius: BorderRadius.circular(8),
      ),
      child: const Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.touch_app, color: AppTheme.white),
          SizedBox(width: 8),
          Text(
            'กดปุ่ม "ถ่ายภาพ" เมื่อพร้อม',
            style: TextStyle(
              color: AppTheme.white,
              fontSize: 16,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }

  /// Captured images preview
  Widget _buildCapturedPreview(AppStateProvider appState) {
    return Container(
      height: 120,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.softGrey,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 4,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: ListView.builder(
        scrollDirection: Axis.horizontal,
        itemCount: 4,
        itemBuilder: (context, index) {
          final isCaptured = index < appState.capturedImages.length;
          final isCurrentAngle = index == appState.currentAngleIndex;

          return Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4),
            child: GestureDetector(
              onTap: isCaptured
                  ? () {
                      // Show delete dialog
                      _showDeleteDialog(context, appState, index);
                    }
                  : null,
              child: Column(
                children: [
                  Container(
                    width: 80,
                    height: 80,
                    decoration: BoxDecoration(
                      border: Border.all(
                        color: isCurrentAngle
                            ? AppTheme.primaryBlue
                            : (isCaptured ? Colors.green : Colors.grey),
                        width: isCurrentAngle ? 3 : 2,
                      ),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: isCaptured
                        ? ClipRRect(
                            borderRadius: BorderRadius.circular(6),
                            child: Image.memory(
                              base64Decode(appState.capturedImages[index]),
                              fit: BoxFit.cover,
                            ),
                          )
                        : Center(
                            child: Icon(
                              isCurrentAngle
                                  ? Icons.camera_alt
                                  : Icons.add_a_photo,
                              color: isCurrentAngle
                                  ? AppTheme.primaryBlue
                                  : Colors.grey,
                              size: 32,
                            ),
                          ),
                  ),
                  const SizedBox(height: 4),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        'มุม ${index + 1}',
                        style: TextStyle(
                          color: isCurrentAngle
                              ? AppTheme.primaryBlue
                              : (isCaptured ? Colors.green : Colors.grey),
                          fontWeight: FontWeight.bold,
                          fontSize: 12,
                        ),
                      ),
                      if (isCaptured) ...[
                        const SizedBox(width: 4),
                        const Icon(
                          Icons.check_circle,
                          color: Colors.green,
                          size: 16,
                        ),
                      ],
                    ],
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  /// Control buttons
  Widget _buildControlButtons(
    BuildContext context,
    AppStateProvider appState,
    bool allCaptured,
  ) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.white,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 4,
            offset: const Offset(0, -2),
          ),
        ],
      ),
      child: Row(
        children: [
          // Capture button
          Expanded(
            flex: 2,
            child: ElevatedButton.icon(
              onPressed: allCaptured
                  ? null
                  : () async {
                      await appState.captureAngleImage();
                    },
              icon: const Icon(Icons.camera),
              label: Text(
                allCaptured ? 'ถ่ายครบแล้ว' : 'ถ่ายภาพ',
                style: const TextStyle(fontSize: 16),
              ),
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
                backgroundColor:
                    allCaptured ? Colors.grey : AppTheme.primaryBlue,
              ),
            ),
          ),

          const SizedBox(width: 12),

          // Analyze button
          Expanded(
            flex: 2,
            child: ElevatedButton.icon(
              onPressed: allCaptured && !_isAnalyzing
                  ? () => _analyzeImages(context, appState)
                  : null,
              icon: _isAnalyzing
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: AppTheme.white,
                      ),
                    )
                  : const Icon(Icons.analytics),
              label: Text(
                _isAnalyzing ? 'กำลังวิเคราะห์...' : 'วิเคราะห์',
                style: const TextStyle(fontSize: 16),
              ),
              style: ElevatedButton.styleFrom(
                padding: const EdgeInsets.symmetric(vertical: 16),
                backgroundColor: allCaptured && !_isAnalyzing
                    ? Colors.green
                    : Colors.grey,
              ),
            ),
          ),
        ],
      ),
    );
  }

  /// Get angle-specific instructions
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

  /// Show delete confirmation dialog
  Future<void> _showDeleteDialog(
    BuildContext context,
    AppStateProvider appState,
    int index,
  ) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('ลบภาพนี้?'),
        content: Text('คุณต้องการลบภาพ${AppStateProvider.angleNames[index]} หรือไม่?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: const Text('ยกเลิก'),
          ),
          TextButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: const Text(
              'ลบ',
              style: TextStyle(color: Colors.red),
            ),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      appState.deleteCapturedImage(index);
    }
  }

  /// Analyze all captured images
  Future<void> _analyzeImages(
    BuildContext context,
    AppStateProvider appState,
  ) async {
    setState(() {
      _isAnalyzing = true;
    });

    try {
      await appState.analyzeMultiAngle();

      if (!mounted) return;

      // Navigate to result screen
      if (appState.multiAngleResult != null) {
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(
            builder: (context) => MultiAngleResultScreen(
              result: appState.multiAngleResult!,
            ),
          ),
        );
      } else {
        // Show error
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(appState.lastError ?? 'การวิเคราะห์ล้มเหลว'),
            backgroundColor: Colors.red,
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('เกิดข้อผิดพลาด: $e'),
          backgroundColor: Colors.red,
        ),
      );
    } finally {
      if (mounted) {
        setState(() {
          _isAnalyzing = false;
        });
      }
    }
  }
}
