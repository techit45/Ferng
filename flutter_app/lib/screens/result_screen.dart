import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';
import '../providers/app_state_provider.dart';
import '../utils/app_theme.dart';

/// Result Screen
/// Shows scan results with captured image and AI analysis
class ResultScreen extends StatelessWidget {
  const ResultScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.white,
      body: Consumer<AppStateProvider>(
        builder: (context, appState, _) {
          return SafeArea(
            child: Column(
              children: [
                // Header
                _buildHeader(context),
                
                // Main Content
                Expanded(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        // Captured Image
                        _buildCapturedImage(context, appState),
                        
                        const SizedBox(height: 24),
                        
                        // Analysis Results
                        _buildAnalysisResults(context, appState),
                        
                        const SizedBox(height: 24),
                        
                        // Recommendations
                        _buildRecommendations(context, appState),
                        
                        const SizedBox(height: 32),
                        
                        // Action Buttons
                        _buildActionButtons(context, appState),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  /// Header section
  Widget _buildHeader(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: AppTheme.primaryBlue,
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.1),
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Column(
        children: [
          Row(
            children: [
              const Icon(
                Icons.check_circle_rounded,
                color: AppTheme.white,
                size: 32,
              ),
              const SizedBox(width: 12),
              Text(
                'Scan Complete',
                style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  color: AppTheme.white,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              const SizedBox(width: 44), // Align with text above
              Text(
                DateFormat('MMM dd, yyyy • HH:mm').format(DateTime.now()),
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.white.withOpacity(0.9),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  /// Captured image section
  Widget _buildCapturedImage(BuildContext context, AppStateProvider appState) {
    return Card(
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Captured Image',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
            
            // Image Display
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: _buildResultImage(context, appState),
            ),
          ],
        ),
      ),
    );
  }

  /// Result image display
  Widget _buildResultImage(BuildContext context, AppStateProvider appState) {
    final frameBase64 = appState.currentVideoFrame;

    if (frameBase64 == null) {
      return Container(
        height: 300,
        color: AppTheme.softGrey,
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(
                Icons.image_not_supported,
                size: 48,
                color: AppTheme.mediumGrey,
              ),
              const SizedBox(height: 8),
              Text(
                'No image captured',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.textSecondary,
                ),
              ),
            ],
          ),
        ),
      );
    }

    try {
      final Uint8List bytes = base64Decode(frameBase64);
      return Image.memory(
        bytes,
        fit: BoxFit.cover,
        width: double.infinity,
      );
    } catch (e) {
      return Container(
        height: 300,
        color: AppTheme.softGrey,
        child: Center(
          child: Text(
            'Error loading image',
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: AppTheme.alertRed,
            ),
          ),
        ),
      );
    }
  }

  /// Analysis results section
  Widget _buildAnalysisResults(
    BuildContext context,
    AppStateProvider appState,
  ) {
    final aiResult = appState.lastAIResult;
    final hasDetection = aiResult?.detected ?? false;

    return Card(
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Analysis Results',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
            
            // Detection Status
            _buildResultItem(
              context,
              icon: hasDetection 
                  ? Icons.warning_rounded 
                  : Icons.check_circle_rounded,
              iconColor: hasDetection ? AppTheme.alertRed : AppTheme.successGreen,
              title: hasDetection 
                  ? 'Suspicious Lesion Detected' 
                  : 'No Abnormalities Detected',
              subtitle: hasDetection
                  ? 'Further examination recommended'
                  : 'Oral cavity appears healthy',
            ),
            
            if (hasDetection && aiResult != null) ...[
              const Divider(height: 32),
              
              // Confidence Level
              _buildResultItem(
                context,
                icon: Icons.analytics_rounded,
                iconColor: AppTheme.primaryBlue,
                title: 'Confidence Level',
                subtitle: aiResult.confidencePercentage,
              ),
              
              if (aiResult.classification != null) ...[
                const Divider(height: 32),
                
                // Classification
                _buildResultItem(
                  context,
                  icon: Icons.category_rounded,
                  iconColor: AppTheme.warningOrange,
                  title: 'Classification',
                  subtitle: aiResult.classification!,
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  /// Individual result item
  Widget _buildResultItem(
    BuildContext context, {
    required IconData icon,
    required Color iconColor,
    required String title,
    required String subtitle,
  }) {
    return Row(
      children: [
        Container(
          width: 48,
          height: 48,
          decoration: BoxDecoration(
            color: iconColor.withOpacity(0.1),
            shape: BoxShape.circle,
          ),
          child: Icon(
            icon,
            color: iconColor,
            size: 24,
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                subtitle,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.textSecondary,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  /// Recommendations section
  Widget _buildRecommendations(
    BuildContext context,
    AppStateProvider appState,
  ) {
    final hasDetection = appState.lastAIResult?.detected ?? false;

    final recommendations = hasDetection
        ? [
            'Consult with an oral health specialist immediately',
            'Schedule a follow-up examination within 1 week',
            'Avoid irritating the affected area',
            'Maintain good oral hygiene',
          ]
        : [
            'Continue regular oral health check-ups',
            'Maintain daily oral hygiene routine',
            'Schedule next screening in 6 months',
            'Report any unusual changes immediately',
          ];

    return Card(
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.lightbulb_rounded,
                  color: AppTheme.warningOrange,
                  size: 24,
                ),
                const SizedBox(width: 8),
                Text(
                  'Recommendations',
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            
            ...recommendations.map((rec) => Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    margin: const EdgeInsets.only(top: 6),
                    width: 6,
                    height: 6,
                    decoration: BoxDecoration(
                      color: AppTheme.primaryBlue,
                      shape: BoxShape.circle,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      rec,
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  ),
                ],
              ),
            )),
          ],
        ),
      ),
    );
  }

  /// Action buttons
  Widget _buildActionButtons(BuildContext context, AppStateProvider appState) {
    return Row(
      children: [
        Expanded(
          child: OutlinedButton.icon(
            onPressed: () {
              // TODO: Implement save/export functionality
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Save functionality coming soon'),
                ),
              );
            },
            icon: const Icon(Icons.save_rounded),
            label: const Text('Save Report'),
            style: OutlinedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 16),
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: ElevatedButton.icon(
            onPressed: () => _handleFinish(context, appState),
            icon: const Icon(Icons.home_rounded),
            label: const Text('Finish'),
            style: ElevatedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 16),
            ),
          ),
        ),
      ],
    );
  }

  /// Handle finish button
  Future<void> _handleFinish(
    BuildContext context,
    AppStateProvider appState,
  ) async {
    await appState.resetToHome();
    
    if (context.mounted) {
      Navigator.of(context).popUntil((route) => route.isFirst);
    }
  }
}
