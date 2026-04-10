import 'dart:convert';
import 'dart:typed_data';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import '../models/multi_angle_result.dart';
import '../utils/app_theme.dart';

/// Detection Image Viewer
/// Displays image with optional bounding boxes overlay
class DetectionImageViewer extends StatefulWidget {
  final String imageBase64;
  final List<Detection> detections;
  final bool showDetections;
  final VoidCallback? onTap;
  final double? height;
  final BoxFit fit;

  const DetectionImageViewer({
    Key? key,
    required this.imageBase64,
    required this.detections,
    this.showDetections = true,
    this.onTap,
    this.height,
    this.fit = BoxFit.cover,
  }) : super(key: key);

  @override
  State<DetectionImageViewer> createState() => _DetectionImageViewerState();
}

class _DetectionImageViewerState extends State<DetectionImageViewer> {
  Uint8List? _imageBytes;
  ui.Image? _uiImage;
  Size _imageSize = Size.zero;

  @override
  void initState() {
    super.initState();
    _loadImage();
  }

  @override
  void didUpdateWidget(DetectionImageViewer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.imageBase64 != widget.imageBase64) {
      _loadImage();
    }
  }

  Future<void> _loadImage() async {
    try {
      final bytes = base64Decode(widget.imageBase64);
      final codec = await ui.instantiateImageCodec(bytes);
      final frame = await codec.getNextFrame();

      if (mounted) {
        setState(() {
          _imageBytes = bytes;
          _uiImage = frame.image;
          _imageSize = Size(
            frame.image.width.toDouble(),
            frame.image.height.toDouble(),
          );
        });
      }
    } catch (e) {
      debugPrint('Error loading image: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_imageBytes == null) {
      return Container(
        height: widget.height ?? 300,
        color: AppTheme.softGrey,
        child: const Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

    return GestureDetector(
      onTap: widget.onTap,
      child: SizedBox(
        height: widget.height,
        child: CustomPaint(
          painter: widget.showDetections
              ? DetectionPainter(
                  detections: widget.detections,
                  imageSize: _imageSize,
                )
              : null,
          child: Image.memory(
            _imageBytes!,
            fit: widget.fit,
            width: double.infinity,
          ),
        ),
      ),
    );
  }

  @override
  void dispose() {
    _uiImage?.dispose();
    super.dispose();
  }
}

/// Custom Painter for drawing detection bounding boxes
class DetectionPainter extends CustomPainter {
  final List<Detection> detections;
  final Size imageSize;

  DetectionPainter({
    required this.detections,
    required this.imageSize,
  });

  @override
  void paint(Canvas canvas, Size size) {
    if (imageSize == Size.zero || detections.isEmpty) return;

    // Calculate scale factors
    final scaleX = size.width / imageSize.width;
    final scaleY = size.height / imageSize.height;

    for (final detection in detections) {
      // Scale bounding box coordinates
      final x1 = detection.x1 * scaleX;
      final y1 = detection.y1 * scaleY;
      final x2 = detection.x2 * scaleX;
      final y2 = detection.y2 * scaleY;

      // Convert BGR to RGB color
      final color = Color.fromRGBO(
        detection.color[2], // B -> R
        detection.color[1], // G -> G
        detection.color[0], // R -> B
        1.0,
      );

      // Draw bounding box
      final rect = Rect.fromLTRB(x1, y1, x2, y2);
      final paint = Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3.0;

      canvas.drawRect(rect, paint);

      // Draw label background
      final label = '${detection.className}: ${detection.scorePercentage}';
      final textPainter = TextPainter(
        text: TextSpan(
          text: label,
          style: const TextStyle(
            color: Colors.white,
            fontSize: 14,
            fontWeight: FontWeight.bold,
          ),
        ),
        textDirection: TextDirection.ltr,
      );
      textPainter.layout();

      final labelWidth = textPainter.width + 8;
      final labelHeight = textPainter.height + 4;

      // Background for label
      final labelRect = Rect.fromLTWH(
        x1,
        y1 - labelHeight - 2,
        labelWidth,
        labelHeight,
      );

      final labelPaint = Paint()..color = color;
      canvas.drawRect(labelRect, labelPaint);

      // Draw label text
      textPainter.paint(
        canvas,
        Offset(x1 + 4, y1 - labelHeight),
      );
    }
  }

  @override
  bool shouldRepaint(DetectionPainter oldDelegate) {
    return oldDelegate.detections != detections ||
        oldDelegate.imageSize != imageSize;
  }
}

/// Full Screen Image Viewer with Detection Overlay
class FullScreenImageViewer extends StatefulWidget {
  final String imageBase64;
  final List<Detection> detections;
  final String title;

  const FullScreenImageViewer({
    Key? key,
    required this.imageBase64,
    required this.detections,
    required this.title,
  }) : super(key: key);

  @override
  State<FullScreenImageViewer> createState() => _FullScreenImageViewerState();
}

class _FullScreenImageViewerState extends State<FullScreenImageViewer> {
  bool _showDetections = true;
  final TransformationController _transformationController =
      TransformationController();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: Text(widget.title),
        actions: [
          // Toggle detections button
          IconButton(
            icon: Icon(
              _showDetections ? Icons.visibility : Icons.visibility_off,
            ),
            onPressed: () {
              setState(() {
                _showDetections = !_showDetections;
              });
            },
            tooltip: _showDetections ? 'Hide Detections' : 'Show Detections',
          ),
          // Reset zoom button
          IconButton(
            icon: const Icon(Icons.zoom_out_map),
            onPressed: () {
              _transformationController.value = Matrix4.identity();
            },
            tooltip: 'Reset Zoom',
          ),
        ],
      ),
      body: Stack(
        children: [
          // Zoomable image
          InteractiveViewer(
            transformationController: _transformationController,
            minScale: 0.5,
            maxScale: 4.0,
            child: Center(
              child: DetectionImageViewer(
                imageBase64: widget.imageBase64,
                detections: widget.detections,
                showDetections: _showDetections,
                fit: BoxFit.contain,
              ),
            ),
          ),

          // Detection count indicator
          if (_showDetections && widget.detections.isNotEmpty)
            Positioned(
              bottom: 16,
              left: 16,
              right: 16,
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 12,
                ),
                decoration: BoxDecoration(
                  color: Colors.black.withOpacity(0.7),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      '${widget.detections.length} Detection(s) Found',
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 8),
                    ...widget.detections.map((det) => Padding(
                          padding: const EdgeInsets.only(bottom: 4),
                          child: Row(
                            children: [
                              Container(
                                width: 12,
                                height: 12,
                                decoration: BoxDecoration(
                                  color: Color.fromRGBO(
                                    det.color[2],
                                    det.color[1],
                                    det.color[0],
                                    1.0,
                                  ),
                                  shape: BoxShape.circle,
                                ),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Text(
                                  '${det.className}: ${det.scorePercentage}',
                                  style: const TextStyle(
                                    color: Colors.white,
                                    fontSize: 14,
                                  ),
                                ),
                              ),
                              Text(
                                det.priority,
                                style: TextStyle(
                                  color: _getPriorityColor(det.priority),
                                  fontSize: 12,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                        )),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }

  Color _getPriorityColor(String priority) {
    switch (priority) {
      case 'CRITICAL':
        return Colors.red;
      case 'HIGH':
        return Colors.orange;
      case 'MODERATE':
        return Colors.yellow;
      case 'LOW':
        return Colors.blue;
      default:
        return Colors.green;
    }
  }

  @override
  void dispose() {
    _transformationController.dispose();
    super.dispose();
  }
}
