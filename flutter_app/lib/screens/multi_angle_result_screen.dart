import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/multi_angle_result.dart';
import '../widgets/detection_image_viewer.dart';
import '../utils/app_theme.dart';

/// Multi-Angle Result Screen
/// Shows detection results from multiple camera angles
class MultiAngleResultScreen extends StatefulWidget {
  final MultiAngleDetectionResult result;

  const MultiAngleResultScreen({
    Key? key,
    required this.result,
  }) : super(key: key);

  @override
  State<MultiAngleResultScreen> createState() =>
      _MultiAngleResultScreenState();
}

class _MultiAngleResultScreenState extends State<MultiAngleResultScreen> {
  bool _showDetections = true;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.white,
      body: SafeArea(
        child: Column(
          children: [
            // Header
            _buildHeader(context),

            // Toggle Button
            _buildToggleButton(),

            // Main Content
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    // Images Grid (4 angles)
                    _buildImagesGrid(context),

                    const SizedBox(height: 24),

                    // Risk Assessment
                    _buildRiskAssessment(context),

                    const SizedBox(height: 24),

                    // Severity Statistics
                    _buildSeverityStats(context),

                    const SizedBox(height: 24),

                    // Detection Details
                    _buildDetectionDetails(context),

                    const SizedBox(height: 24),

                    // Recommendations
                    _buildRecommendations(context),

                    const SizedBox(height: 32),

                    // Action Buttons
                    _buildActionButtons(context),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Header section
  Widget _buildHeader(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: _getRiskColor(widget.result.riskAssessment.riskLevel),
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
              Icon(
                widget.result.detected
                    ? Icons.warning_rounded
                    : Icons.check_circle_rounded,
                color: AppTheme.white,
                size: 32,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  widget.result.detected
                      ? 'ตรวจพบความผิดปกติ'
                      : 'ไม่พบความผิดปกติ',
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                        color: AppTheme.white,
                        fontWeight: FontWeight.bold,
                      ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              const SizedBox(width: 44),
              Text(
                DateFormat('dd/MM/yyyy • HH:mm').format(widget.result.timestamp),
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

  /// Toggle detections button
  Widget _buildToggleButton() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
      child: ElevatedButton.icon(
        onPressed: () {
          setState(() {
            _showDetections = !_showDetections;
          });
        },
        icon: Icon(
          _showDetections ? Icons.visibility : Icons.visibility_off,
        ),
        label: Text(
          _showDetections ? 'ซ่อนจุดที่ตรวจพบ' : 'แสดงจุดที่ตรวจพบ',
        ),
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.primaryBlue,
          foregroundColor: AppTheme.white,
          padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 24),
        ),
      ),
    );
  }

  /// Images grid (4 angles)
  Widget _buildImagesGrid(BuildContext context) {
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
              'ภาพจากกล้อง 4 มุม',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                  ),
            ),
            const SizedBox(height: 16),

            // Grid of images
            GridView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 2,
                crossAxisSpacing: 12,
                mainAxisSpacing: 12,
                childAspectRatio: 1.2,
              ),
              itemCount: widget.result.angleResults.length,
              itemBuilder: (context, index) {
                final angleResult = widget.result.angleResults[index];
                return _buildAngleCard(context, angleResult, index);
              },
            ),
          ],
        ),
      ),
    );
  }

  /// Single angle card
  Widget _buildAngleCard(
    BuildContext context,
    AngleDetection angleResult,
    int index,
  ) {
    final hasImage = angleResult.imageBase64 != null;

    return GestureDetector(
      onTap: hasImage
          ? () {
              // Open full screen viewer
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (context) => FullScreenImageViewer(
                    imageBase64: angleResult.imageBase64!,
                    detections: angleResult.detections,
                    title: angleResult.angle,
                  ),
                ),
              );
            }
          : null,
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: angleResult.detectionCount > 0
                ? Colors.red.withOpacity(0.5)
                : AppTheme.softGrey,
            width: 2,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Image
            Expanded(
              child: ClipRRect(
                borderRadius: const BorderRadius.vertical(
                  top: Radius.circular(6),
                ),
                child: hasImage
                    ? DetectionImageViewer(
                        imageBase64: angleResult.imageBase64!,
                        detections: angleResult.detections,
                        showDetections: _showDetections,
                        fit: BoxFit.cover,
                      )
                    : Container(
                        color: AppTheme.softGrey,
                        child: const Center(
                          child: Icon(
                            Icons.image_not_supported,
                            color: AppTheme.mediumGrey,
                            size: 32,
                          ),
                        ),
                      ),
              ),
            ),

            // Label
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: angleResult.detectionCount > 0
                    ? Colors.red.withOpacity(0.1)
                    : AppTheme.softGrey,
                borderRadius: const BorderRadius.vertical(
                  bottom: Radius.circular(6),
                ),
              ),
              child: Column(
                children: [
                  Text(
                    angleResult.angle,
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                    textAlign: TextAlign.center,
                  ),
                  if (angleResult.detectionCount > 0)
                    Text(
                      'พบ ${angleResult.detectionCount} จุด',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: Colors.red,
                            fontWeight: FontWeight.bold,
                          ),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Risk assessment card
  Widget _buildRiskAssessment(BuildContext context) {
    final risk = widget.result.riskAssessment;

    return Card(
      elevation: 2,
      color: _getRiskColor(risk.riskLevel).withOpacity(0.1),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: _getRiskColor(risk.riskLevel),
          width: 2,
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.health_and_safety_rounded,
                  color: _getRiskColor(risk.riskLevel),
                  size: 28,
                ),
                const SizedBox(width: 12),
                Text(
                  'การประเมินความเสี่ยง',
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                ),
              ],
            ),
            const SizedBox(height: 16),

            // Risk Level
            _buildInfoRow(
              context,
              'ระดับความเสี่ยง:',
              risk.riskLevel,
              color: _getRiskColor(risk.riskLevel),
            ),

            const SizedBox(height: 8),

            // Risk Score
            _buildInfoRow(
              context,
              'คะแนนความเสี่ยง:',
              '${risk.riskScore}/100',
            ),

            const Divider(height: 24),

            // Recommendation
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                risk.recommendation,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w500,
                    ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Severity statistics
  Widget _buildSeverityStats(BuildContext context) {
    final stats = widget.result.severityStats;

    if (stats.totalCount == 0) {
      return const SizedBox.shrink();
    }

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
              'สถิติความรุนแรง',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                  ),
            ),
            const SizedBox(height: 16),

            _buildSeverityRow(context, 'วิกฤต', stats.criticalCount, Colors.red),
            _buildSeverityRow(context, 'สูง', stats.highCount, Colors.orange),
            _buildSeverityRow(
                context, 'ปานกลาง', stats.moderateCount, Colors.yellow),
            _buildSeverityRow(context, 'ต่ำ', stats.lowCount, Colors.blue),
            _buildSeverityRow(context, 'ปกติ', stats.normalCount, Colors.green),
          ],
        ),
      ),
    );
  }

  /// Severity row
  Widget _buildSeverityRow(
    BuildContext context,
    String label,
    int count,
    Color color,
  ) {
    if (count == 0) return const SizedBox.shrink();

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        children: [
          Container(
            width: 16,
            height: 16,
            decoration: BoxDecoration(
              color: color,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 12),
          Text(
            label,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          const Spacer(),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            decoration: BoxDecoration(
              color: color.withOpacity(0.2),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text(
              count.toString(),
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    fontWeight: FontWeight.bold,
                    color: color,
                  ),
            ),
          ),
        ],
      ),
    );
  }

  /// Detection details
  Widget _buildDetectionDetails(BuildContext context) {
    if (!widget.result.detected) {
      return const SizedBox.shrink();
    }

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
              'รายละเอียดที่ตรวจพบ',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                  ),
            ),
            const SizedBox(height: 16),

            ...widget.result.angleResults.expand((angleResult) {
              if (angleResult.detectionCount == 0) return <Widget>[];

              return [
                // Angle header
                Container(
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(
                    color: AppTheme.primaryBlue.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    angleResult.angle,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: AppTheme.primaryBlue,
                        ),
                  ),
                ),
                const SizedBox(height: 8),

                // Detections list
                ...angleResult.detections.map((detection) => Padding(
                      padding: const EdgeInsets.only(bottom: 8, left: 12),
                      child: Row(
                        children: [
                          Container(
                            width: 12,
                            height: 12,
                            decoration: BoxDecoration(
                              color: Color.fromRGBO(
                                detection.color[2],
                                detection.color[1],
                                detection.color[0],
                                1.0,
                              ),
                              shape: BoxShape.circle,
                            ),
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  '${detection.className} (${detection.scorePercentage})',
                                  style: Theme.of(context)
                                      .textTheme
                                      .bodyMedium
                                      ?.copyWith(
                                        fontWeight: FontWeight.w600,
                                      ),
                                ),
                                Text(
                                  detection.description,
                                  style: Theme.of(context)
                                      .textTheme
                                      .bodySmall
                                      ?.copyWith(
                                        color: AppTheme.textSecondary,
                                      ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    )),

                const SizedBox(height: 12),
              ];
            }),
          ],
        ),
      ),
    );
  }

  /// Recommendations
  Widget _buildRecommendations(BuildContext context) {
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
                const Icon(
                  Icons.lightbulb_rounded,
                  color: AppTheme.warningOrange,
                  size: 24,
                ),
                const SizedBox(width: 8),
                Text(
                  'คำแนะนำ',
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.bold,
                      ),
                ),
              ],
            ),
            const SizedBox(height: 16),

            _buildRecommendationItem(
              context,
              'บันทึกผลการตรวจเพื่อติดตามอาการ',
            ),
            _buildRecommendationItem(
              context,
              'ปรึกษาทันตแพทย์หากพบความผิดปกติ',
            ),
            _buildRecommendationItem(
              context,
              'รักษาความสะอาดช่องปากอย่างสม่ำเสมอ',
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRecommendationItem(BuildContext context, String text) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            margin: const EdgeInsets.only(top: 6),
            width: 6,
            height: 6,
            decoration: const BoxDecoration(
              color: AppTheme.primaryBlue,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Text(
              text,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
        ],
      ),
    );
  }

  /// Action buttons
  Widget _buildActionButtons(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: OutlinedButton.icon(
            onPressed: () {
              // TODO: Implement save/export
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('กำลังพัฒนาฟีเจอร์นี้')),
              );
            },
            icon: const Icon(Icons.save_rounded),
            label: const Text('บันทึกรายงาน'),
            style: OutlinedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 16),
            ),
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: ElevatedButton.icon(
            onPressed: () {
              Navigator.of(context).popUntil((route) => route.isFirst);
            },
            icon: const Icon(Icons.home_rounded),
            label: const Text('เสร็จสิ้น'),
            style: ElevatedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 16),
            ),
          ),
        ),
      ],
    );
  }

  /// Helper: Get risk color
  Color _getRiskColor(String riskLevel) {
    switch (riskLevel.toLowerCase()) {
      case 'high':
        return Colors.red;
      case 'medium':
        return Colors.orange;
      case 'low':
      default:
        return Colors.green;
    }
  }

  /// Helper: Build info row
  Widget _buildInfoRow(
    BuildContext context,
    String label,
    String value, {
    Color? color,
  }) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: Theme.of(context).textTheme.bodyMedium,
        ),
        Text(
          value,
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                fontWeight: FontWeight.bold,
                color: color,
              ),
        ),
      ],
    );
  }
}
