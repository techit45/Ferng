import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state_provider.dart';
import '../models/scan_state.dart';
import '../utils/app_theme.dart';

/// Scanning Screen
/// Main screen showing live camera feed, AI overlay, and controls
class ScanningScreen extends StatelessWidget {
  const ScanningScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return WillPopScope(
      onWillPop: () async {
        // Prevent back navigation during scanning
        final appState = context.read<AppStateProvider>();
        if (appState.scanState.isActive) {
          _showExitConfirmation(context, appState);
          return false;
        }
        return true;
      },
      child: Scaffold(
        backgroundColor: AppTheme.darkGrey,
        body: Consumer<AppStateProvider>(
          builder: (context, appState, _) {
            return SafeArea(
              child: Column(
                children: [
                  // Top Bar
                  _buildTopBar(context, appState),
                  
                  // Camera Feed Area
                  Expanded(
                    child: _buildCameraFeed(context, appState),
                  ),
                  
                  // Progress Bar
                  _buildProgressBar(context, appState),
                  
                  // Control Panel
                  _buildControlPanel(context, appState),
                ],
              ),
            );
          },
        ),
      ),
    );
  }

  /// Top bar with status and emergency stop
  Widget _buildTopBar(BuildContext context, AppStateProvider appState) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
      color: Colors.black87,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          // Status
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                appState.scanState.displayName,
                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                  color: AppTheme.white,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                'Position: ${appState.systemStatus.linearPosition}%',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: AppTheme.textLight,
                ),
              ),
            ],
          ),
          
          // Emergency Stop Button
          _buildEmergencyStopButton(context, appState),
        ],
      ),
    );
  }

  /// Emergency stop button
  Widget _buildEmergencyStopButton(
    BuildContext context,
    AppStateProvider appState,
  ) {
    return SizedBox(
      width: 140,
      height: 60,
      child: ElevatedButton(
        onPressed: () => _handleEmergencyStop(context, appState),
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.alertRed,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(8),
          ),
          elevation: 4,
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: const [
            Icon(Icons.stop_circle, color: AppTheme.white, size: 28),
            SizedBox(width: 8),
            Text(
              'STOP',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: AppTheme.white,
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Camera feed display area
  Widget _buildCameraFeed(BuildContext context, AppStateProvider appState) {
    return Container(
      margin: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.black,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: AppTheme.primaryBlue,
          width: 2,
        ),
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(10),
        child: Stack(
          fit: StackFit.expand,
          children: [
            // Video Frame
            _buildVideoFrame(context, appState),
            
            // AI Detection Overlay
            if (appState.lastAIResult != null && appState.lastAIResult!.detected)
              _buildAIOverlay(context, appState),
            
            // Scanning Instructions
            if (appState.scanState == ScanState.scanning)
              _buildScanningInstructions(context),
          ],
        ),
      ),
    );
  }

  /// Video frame display
  Widget _buildVideoFrame(BuildContext context, AppStateProvider appState) {
    final frameBase64 = appState.currentVideoFrame;

    if (frameBase64 == null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const CircularProgressIndicator(
              valueColor: AlwaysStoppedAnimation<Color>(AppTheme.primaryBlue),
            ),
            const SizedBox(height: 16),
            Text(
              'Waiting for video feed...',
              style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                color: AppTheme.white,
              ),
            ),
          ],
        ),
      );
    }

    try {
      final Uint8List bytes = base64Decode(frameBase64);
      return Image.memory(
        bytes,
        fit: BoxFit.contain,
        gaplessPlayback: true,
      );
    } catch (e) {
      return Center(
        child: Text(
          'Error loading video frame',
          style: Theme.of(context).textTheme.bodyLarge?.copyWith(
            color: AppTheme.alertRed,
          ),
        ),
      );
    }
  }

  /// AI detection overlay
  Widget _buildAIOverlay(BuildContext context, AppStateProvider appState) {
    final result = appState.lastAIResult!;
    
    return Positioned(
      top: 20,
      left: 20,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(
          color: result.isHighConfidence
              ? AppTheme.alertRed.withOpacity(0.9)
              : AppTheme.warningOrange.withOpacity(0.9),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(
                  Icons.warning_rounded,
                  color: AppTheme.white,
                  size: 24,
                ),
                const SizedBox(width: 8),
                Text(
                  'Lesion Detected',
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    color: AppTheme.white,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              'Confidence: ${result.confidencePercentage}',
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: AppTheme.white,
              ),
            ),
            if (result.classification != null) ...[
              const SizedBox(height: 4),
              Text(
                result.classification!,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  color: AppTheme.white,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  /// Scanning instructions overlay
  Widget _buildScanningInstructions(BuildContext context) {
    return Positioned(
      bottom: 20,
      left: 0,
      right: 0,
      child: Center(
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
          decoration: BoxDecoration(
            color: Colors.black.withOpacity(0.7),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(
            'Please keep still during scanning...',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: AppTheme.white,
            ),
          ),
        ),
      ),
    );
  }

  /// Progress bar
  Widget _buildProgressBar(BuildContext context, AppStateProvider appState) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
      color: Colors.black87,
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Scan Progress',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.white,
                ),
              ),
              Text(
                '${(appState.scanProgress * 100).toInt()}%',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.primaryBlue,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: appState.scanProgress,
              minHeight: 8,
              backgroundColor: AppTheme.darkGrey,
              valueColor: const AlwaysStoppedAnimation<Color>(
                AppTheme.primaryBlue,
              ),
            ),
          ),
        ],
      ),
    );
  }

  /// Control panel at bottom
  Widget _buildControlPanel(BuildContext context, AppStateProvider appState) {
    return Container(
      padding: const EdgeInsets.all(24),
      color: Colors.black87,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceEvenly,
        children: [
          // Manual Controls (if needed)
          _buildControlButton(
            context,
            icon: Icons.camera_alt,
            label: 'Capture',
            onPressed: () => appState.analyzeFrame(),
          ),
          
          _buildControlButton(
            context,
            icon: Icons.pause,
            label: 'Pause',
            onPressed: appState.scanState.isActive
                ? () => appState.stopScan()
                : null,
          ),
          
          _buildControlButton(
            context,
            icon: Icons.check_circle,
            label: 'Complete',
            onPressed: appState.scanState == ScanState.completed
                ? () => _handleComplete(context, appState)
                : null,
          ),
        ],
      ),
    );
  }

  /// Individual control button
  Widget _buildControlButton(
    BuildContext context, {
    required IconData icon,
    required String label,
    required VoidCallback? onPressed,
  }) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        IconButton(
          onPressed: onPressed,
          icon: Icon(icon),
          iconSize: 32,
          color: onPressed != null ? AppTheme.primaryBlue : AppTheme.mediumGrey,
        ),
        const SizedBox(height: 4),
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
            color: onPressed != null ? AppTheme.white : AppTheme.mediumGrey,
          ),
        ),
      ],
    );
  }

  /// Handle emergency stop
  Future<void> _handleEmergencyStop(
    BuildContext context,
    AppStateProvider appState,
  ) async {
    await appState.emergencyStop();
    
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Emergency stop activated'),
          backgroundColor: AppTheme.alertRed,
        ),
      );
      
      Navigator.pop(context);
    }
  }

  /// Handle scan completion
  void _handleComplete(BuildContext context, AppStateProvider appState) {
    Navigator.pushReplacementNamed(context, '/result');
  }

  /// Show exit confirmation dialog
  void _showExitConfirmation(BuildContext context, AppStateProvider appState) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Stop Scanning?'),
        content: const Text(
          'Are you sure you want to stop the current scanning process?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            onPressed: () {
              appState.stopScan();
              Navigator.pop(context); // Close dialog
              Navigator.pop(context); // Return to welcome
            },
            style: ElevatedButton.styleFrom(
              backgroundColor: AppTheme.alertRed,
            ),
            child: const Text('Stop'),
          ),
        ],
      ),
    );
  }
}
