/**
 * Multi-Angle Detection Module
 * Handles 4-angle image analysis with bounding box visualization
 */

// WebSocket connection for multi-angle module
window.multiAngleWS = {
    ws: null,
    isConnected: false,
    connect: function() {
        const wsUrl = 'ws://localhost:8000/ws';
        console.log('🔌 Multi-Angle connecting to:', wsUrl);

        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
            this.isConnected = true;
            console.log('✅ Multi-Angle WebSocket connected');
        };

        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            console.log('📨 Multi-Angle received:', data.type);

            if (data.type === 'video_frame' && data.data.frame) {
                // Update webcam feed
                const feed = document.getElementById('webcam-feed');
                if (feed) {
                    feed.src = 'data:image/jpeg;base64,' + data.data.frame;
                }
            } else if (data.type === 'multi_angle_result') {
                // Handle analysis result
                console.log('✅ Multi-angle analysis result received');
                handleMultiAngleResult(data.data);
            } else if (data.type === 'uv_status') {
                // Handle UV status updates
                console.log('✅ UV status confirmed:', data.data);
                if (typeof window.uvActive !== 'undefined') {
                    window.uvActive = data.data.uv_active;
                    updateUVButton(window.uvActive);
                }
            }
        };

        this.ws.onerror = (error) => {
            console.error('❌ Multi-Angle WebSocket error:', error);
        };

        this.ws.onclose = () => {
            this.isConnected = false;
            console.log('🔌 Multi-Angle WebSocket disconnected');
        };
    },

    send: function(message) {
        if (this.ws && this.isConnected) {
            this.ws.send(JSON.stringify(message));
        }
    }
};

// Auto-connect when module loads
window.multiAngleWS.connect();

// Store captured images and analysis results
window.multiAngleData = {
    capturedImages: [],  // Array of base64 images
    analysisResult: null, // Multi-angle detection result
    showDetections: true, // Toggle for bounding boxes
    confidenceThreshold: 0.5, // Confidence threshold (0-1)
    currentViewerImage: null, // Currently viewing image in modal
    currentViewerIndex: -1 // Currently viewing image index
};

/**
 * Open camera to capture image for specific angle
 */
function openCamera(angleIndex) {
    console.log('📸 Opening camera for angle:', angleIndex);

    const angleNames = ['หน้าตรง', 'แก้มซ้าย', 'แก้มขวา', 'เพดาน/ลิ้น'];
    const modal = document.getElementById('camera-modal');
    const feed = document.getElementById('webcam-feed');
    const angleName = document.getElementById('camera-angle-name');

    // Store current angle
    window.currentCaptureAngle = angleIndex;

    // Set angle name
    angleName.textContent = angleNames[angleIndex];

    // Show modal
    modal.classList.remove('hidden');

    // Start WebSocket stream
    if (window.multiAngleWS && window.multiAngleWS.isConnected) {
        console.log('📤 Sending START_SCAN command');
        window.multiAngleWS.send({ command: 'START_SCAN' });
    } else {
        console.error('❌ WebSocket not ready');
    }
}

/**
 * Close camera modal
 */
function closeCamera() {
    const modal = document.getElementById('camera-modal');
    modal.classList.add('hidden');

    // Stop stream
    if (window.multiAngleWS && window.multiAngleWS.isConnected) {
        console.log('📤 Sending STOP_SCAN command');
        window.multiAngleWS.send({ command: 'STOP_SCAN' });
    }
}

/**
 * Capture current frame and save to slot
 */
function capture() {
    const angleIndex = window.currentCaptureAngle;
    const feed = document.getElementById('webcam-feed');
    const canvas = document.getElementById('capture-canvas');
    const ctx = canvas.getContext('2d');

    console.log('📷 Capturing image for angle:', angleIndex);

    // Set canvas size to match image
    canvas.width = feed.naturalWidth || 640;
    canvas.height = feed.naturalHeight || 480;

    // Draw image to canvas
    ctx.drawImage(feed, 0, 0, canvas.width, canvas.height);

    // Get base64 data
    const imageData = canvas.toDataURL('image/jpeg', 0.9);

    // Store in captured images (ensure array has 4 slots)
    while (window.multiAngleData.capturedImages.length < 4) {
        window.multiAngleData.capturedImages.push(null);
    }
    window.multiAngleData.capturedImages[angleIndex] = imageData;

    // Update preview
    const preview = document.getElementById(`preview-${angleIndex}`);
    const placeholder = document.querySelector(`#slot-${angleIndex} .placeholder`);
    const slot = document.getElementById(`slot-${angleIndex}`);
    const deleteBtn = document.querySelector(`#slot-${angleIndex} .delete-btn`);

    if (preview) preview.src = imageData;
    if (preview) preview.classList.remove('hidden');
    if (placeholder) placeholder.classList.add('hidden');
    if (slot) slot.classList.add('filled');
    if (deleteBtn) deleteBtn.classList.remove('hidden');

    // Check if all 4 images captured
    updateAnalyzeButton();

    // Close camera
    closeCamera();

    console.log('✅ Image captured:', angleIndex);
}

/**
 * Delete captured image
 */
function deleteImage(angleIndex) {
    console.log('🗑️ Deleting image:', angleIndex);

    // Set to null in array
    if (window.multiAngleData.capturedImages[angleIndex]) {
        window.multiAngleData.capturedImages[angleIndex] = null;
    }

    // Update UI
    const preview = document.getElementById(`preview-${angleIndex}`);
    const placeholder = document.querySelector(`#slot-${angleIndex} .placeholder`);
    const slot = document.getElementById(`slot-${angleIndex}`);
    const deleteBtn = document.querySelector(`#slot-${angleIndex} .delete-btn`);

    if (preview) preview.src = '';
    if (preview) preview.classList.add('hidden');
    if (placeholder) placeholder.classList.remove('hidden');
    if (slot) slot.classList.remove('filled');
    if (deleteBtn) deleteBtn.classList.add('hidden');

    updateAnalyzeButton();
}

/**
 * Update analyze button state
 */
function updateAnalyzeButton() {
    const btn = document.getElementById('analyze-btn');
    if (!btn) return;

    const allCaptured = window.multiAngleData.capturedImages.filter(img => img !== null).length >= 4;

    if (allCaptured) {
        btn.disabled = false;
        btn.classList.remove('bg-slate-300');
        btn.classList.add('bg-theme-primary', 'hover:bg-blue-700', 'shadow-lg');
    } else {
        btn.disabled = true;
        btn.classList.add('bg-slate-300');
        btn.classList.remove('bg-theme-primary', 'hover:bg-blue-700', 'shadow-lg');
    }
}

/**
 * Start multi-angle analysis
 */
async function startAnalysis() {
    const images = window.multiAngleData.capturedImages.filter(img => img !== null);

    if (images.length < 4) {
        alert('กรุณาถ่ายภาพครบทั้ง 4 มุม');
        return;
    }

    console.log('🔍 Starting multi-angle analysis...');

    // Show loading screen
    document.getElementById('step-2-capture').classList.add('hidden');
    document.getElementById('step-3-loading').classList.remove('hidden');

    // Strip data URL prefix from images
    const imageBase64List = images.map(img => {
        if (img && img.includes(',')) {
            return img.split(',')[1];
        }
        return img;
    });

    // Send to backend via WebSocket
    if (window.multiAngleWS && window.multiAngleWS.isConnected) {
        const message = {
            command: 'ANALYZE_MULTI_ANGLE',
            images: imageBase64List
        };

        window.multiAngleWS.send(message);
        console.log('📤 Sent ANALYZE_MULTI_ANGLE command with', imageBase64List.length, 'images');
    } else {
        console.error('❌ Not connected to backend');
        alert('ไม่สามารถเชื่อมต่อกับระบบได้');
        document.getElementById('step-3-loading').classList.add('hidden');
        document.getElementById('step-2-capture').classList.remove('hidden');
    }
}

/**
 * Handle multi-angle result from backend
 */
function handleMultiAngleResult(data) {
    console.log('✅ Multi-angle result received:', data);

    // Debug: Log detailed detection info
    console.log('📊 DEBUG - Total detections:', data.total_detections);
    console.log('📊 DEBUG - detected flag:', data.detected);

    if (data.angle_results) {
        data.angle_results.forEach((angle, idx) => {
            console.log(`📊 DEBUG - Angle ${idx} (${angle.angle}):`, {
                detection_count: angle.detection_count,
                detections: angle.detections
            });
        });
    }

    console.log('📊 DEBUG - Risk assessment:', data.risk_assessment);
    console.log('📊 DEBUG - Full data:', JSON.stringify(data, null, 2));

    // Store result
    window.multiAngleData.analysisResult = data;

    // Hide loading
    document.getElementById('step-3-loading').classList.add('hidden');

    // Show results
    displayMultiAngleResults(data);
    document.getElementById('step-4-results').classList.remove('hidden');
}

/**
 * Update confidence filter
 */
function updateConfidenceFilter(value) {
    const confidence = parseInt(value) / 100;
    window.multiAngleData.confidenceThreshold = confidence;

    // Update display
    const valueDisplay = document.getElementById('confidence-value');
    if (valueDisplay) {
        valueDisplay.textContent = value + '%';
    }

    console.log('📊 Confidence threshold updated:', confidence);

    // Redraw bounding boxes with new threshold
    if (window.multiAngleData.analysisResult) {
        redrawAllBoundingBoxes();
    }
}

/**
 * Toggle detection visibility
 */
function toggleDetections() {
    const checkbox = document.getElementById('ai-detection-toggle');
    window.multiAngleData.showDetections = checkbox ? checkbox.checked : !window.multiAngleData.showDetections;

    console.log('👁️ Detection visibility:', window.multiAngleData.showDetections);

    // Redraw bounding boxes
    if (window.multiAngleData.analysisResult) {
        redrawAllBoundingBoxes();
    }
}

/**
 * Redraw all bounding boxes on result images
 */
function redrawAllBoundingBoxes() {
    const data = window.multiAngleData.analysisResult;
    if (!data || !data.angle_results) return;

    const angleResults = data.angle_results;
    const threshold = window.multiAngleData.confidenceThreshold;
    const showDetections = window.multiAngleData.showDetections;

    angleResults.forEach((angleData, index) => {
        if (index < 4) {
            const canvas = document.getElementById(`res-canvas-${index}`);
            const img = document.getElementById(`res-img-${index}`);
            const countEl = document.getElementById(`res-count-${index}`);

            if (!canvas || !img) return;

            // Filter detections by confidence
            const filteredDetections = (angleData.detections || []).filter(d => d.score >= threshold);

            // Update count
            if (countEl) {
                countEl.textContent = `พบ ${filteredDetections.length} จุด`;
                countEl.className = filteredDetections.length > 0 ? 'text-[10px] text-red-400 font-bold' : 'text-[10px] text-blue-300';
            }

            // Draw on canvas
            drawBoundingBoxesOnCanvas(canvas, img, filteredDetections, showDetections);
        }
    });
}

/**
 * Draw bounding boxes on canvas
 */
function drawBoundingBoxesOnCanvas(canvas, img, detections, show = true) {
    const ctx = canvas.getContext('2d');

    // Set canvas size to match image display size
    const rect = img.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!show || !detections || detections.length === 0) return;

    // Calculate scale factors
    const scaleX = rect.width / (img.naturalWidth || rect.width);
    const scaleY = rect.height / (img.naturalHeight || rect.height);

    // Draw each detection
    detections.forEach(detection => {
        const bbox = detection.bbox || [0, 0, 0, 0];
        const [x1, y1, x2, y2] = bbox;

        // Scale coordinates
        const sx1 = x1 * scaleX;
        const sy1 = y1 * scaleY;
        const sWidth = (x2 - x1) * scaleX;
        const sHeight = (y2 - y1) * scaleY;

        // Get color (convert BGR to RGB)
        const color = detection.color || [0, 0, 255];
        const rgbColor = `rgb(${color[2]}, ${color[1]}, ${color[0]})`;

        // Draw rectangle
        ctx.strokeStyle = rgbColor;
        ctx.lineWidth = 2;
        ctx.strokeRect(sx1, sy1, sWidth, sHeight);

        // Draw label background
        const label = `${(detection.score * 100).toFixed(0)}%`;
        ctx.font = 'bold 10px sans-serif';
        const labelWidth = ctx.measureText(label).width + 6;
        const labelHeight = 14;

        ctx.fillStyle = rgbColor;
        ctx.fillRect(sx1, sy1 - labelHeight, labelWidth, labelHeight);

        // Draw label text
        ctx.fillStyle = 'white';
        ctx.fillText(label, sx1 + 3, sy1 - 3);
    });
}

/**
 * Display multi-angle results
 */
function displayMultiAngleResults(data) {
    console.log('📊 Displaying multi-angle results');

    // Update risk level
    const riskLevel = data.risk_assessment?.risk_level || 'Unknown';
    const riskScore = data.risk_assessment?.risk_score || 0;
    const riskElement = document.getElementById('res-risk-level');

    if (riskElement) {
        riskElement.textContent = riskLevel === 'High' ? 'สูง' : (riskLevel === 'Medium' ? 'ปานกลาง' : 'ต่ำ');
        riskElement.className = 'text-3xl font-extrabold';

        // Color code risk level
        if (riskLevel === 'High') {
            riskElement.classList.add('text-red-600');
        } else if (riskLevel === 'Medium') {
            riskElement.classList.add('text-orange-500');
        } else {
            riskElement.classList.add('text-green-600');
        }
    }

    // Update images
    const angleResults = data.angle_results || [];
    angleResults.forEach((angleData, index) => {
        if (index < 4) {
            const img = document.getElementById(`res-img-${index}`);

            // Set image source
            if (img && angleData.image_base64) {
                img.src = 'data:image/jpeg;base64,' + angleData.image_base64;

                // Wait for image to load then draw boxes
                img.onload = () => {
                    redrawAllBoundingBoxes();
                };
            }
        }
    });

    // Update assessment text
    const recommendation = data.risk_assessment?.recommendation || 'ไม่พบความผิดปกติ';
    const assessmentEl = document.getElementById('res-assessment');
    if (assessmentEl) {
        assessmentEl.textContent = recommendation;
    }

    // Update probability bars
    const probability = Math.min(100, riskScore);
    const probEl = document.getElementById('res-prob');
    const barProbEl = document.getElementById('bar-prob');
    if (probEl) probEl.textContent = probability + '%';
    if (barProbEl) barProbEl.style.width = probability + '%';

    const totalDetections = data.total_detections || 0;
    const irregularity = Math.min(100, totalDetections * 15);
    const irregEl = document.getElementById('res-irreg');
    const barIrregEl = document.getElementById('bar-irreg');
    if (irregEl) irregEl.textContent = irregularity + '%';
    if (barIrregEl) barIrregEl.style.width = irregularity + '%';

    // Generate QR code
    try {
        const qrContainer = document.getElementById('qrcode');
        if (qrContainer && typeof QRCode !== 'undefined') {
            const refId = generateReferenceId();
            qrContainer.innerHTML = '';
            new QRCode(qrContainer, {
                text: `SCAN-RESULT-${refId}`,
                width: 80,
                height: 80,
                colorDark: '#2563eb',
                colorLight: '#ffffff'
            });
        }
    } catch (e) {
        console.warn('QR code generation failed:', e);
    }

    // Initial draw of bounding boxes
    setTimeout(() => {
        redrawAllBoundingBoxes();
    }, 500);
}

/**
 * Open result image viewer (from result page)
 */
function openResultImageViewer(index) {
    const data = window.multiAngleData.analysisResult;
    if (!data || !data.angle_results || !data.angle_results[index]) {
        console.warn('No data for angle:', index);
        return;
    }

    const angleData = data.angle_results[index];
    openImageViewer(index, angleData);
}

/**
 * Open full-screen image viewer
 */
function openImageViewer(angleIndex, angleData) {
    console.log('🖼️ Opening image viewer for angle:', angleIndex);

    const modal = document.getElementById('image-viewer-modal');
    const img = document.getElementById('viewer-image');
    const canvas = document.getElementById('viewer-canvas');
    const title = document.getElementById('viewer-title');
    const detectionsList = document.getElementById('viewer-detections-list');

    if (!modal) {
        console.error('Image viewer modal not found');
        return;
    }

    const angleNames = ['ด้านหน้า (Front)', 'แก้มซ้าย (Left)', 'แก้มขวา (Right)', 'เพดาน/ลิ้น (Palate)'];

    // Store current index
    window.multiAngleData.currentViewerIndex = angleIndex;
    window.multiAngleData.currentViewerImage = angleData;

    // Set title
    if (title) title.textContent = angleNames[angleIndex];

    // Set image
    if (img && angleData.image_base64) {
        img.src = 'data:image/jpeg;base64,' + angleData.image_base64;
    }

    // Draw bounding boxes after image loads
    if (img) {
        img.onload = () => {
            drawViewerBoundingBoxes(canvas, img, angleData);
        };

        // If already loaded
        if (img.complete) {
            drawViewerBoundingBoxes(canvas, img, angleData);
        }
    }

    // Update detections list
    if (detectionsList) {
        const threshold = window.multiAngleData.confidenceThreshold;
        const filteredDetections = (angleData.detections || []).filter(d => d.score >= threshold);

        detectionsList.innerHTML = '';

        if (filteredDetections.length > 0) {
            filteredDetections.forEach((detection, idx) => {
                const color = detection.color || [0, 0, 255];
                const rgbColor = `rgb(${color[2]}, ${color[1]}, ${color[0]})`;

                const item = document.createElement('div');
                item.className = 'flex items-center gap-3 p-2 bg-white/10 rounded-lg';
                item.innerHTML = `
                    <div class="w-4 h-4 rounded-full border-2 border-white" style="background: ${rgbColor}"></div>
                    <div class="flex-1 text-white">
                        <div class="font-bold text-sm">${detection.class_name || 'Unknown'}</div>
                        <div class="text-xs text-white/70">${(detection.score * 100).toFixed(1)}% • ${detection.priority || 'N/A'}</div>
                    </div>
                `;
                detectionsList.appendChild(item);
            });
        } else {
            detectionsList.innerHTML = '<div class="text-white/60 text-sm py-2">ไม่พบความผิดปกติในมุมนี้ (หรือต่ำกว่า threshold)</div>';
        }
    }

    // Show modal
    modal.classList.remove('hidden');
}

/**
 * Draw bounding boxes on viewer canvas
 */
function drawViewerBoundingBoxes(canvas, img, angleData) {
    if (!canvas || !img) return;

    const ctx = canvas.getContext('2d');
    const threshold = window.multiAngleData.confidenceThreshold;
    const showDetections = window.multiAngleData.showDetections;

    // Set canvas size
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;

    // Clear
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!showDetections || !angleData.detections) return;

    // Filter by confidence
    const filteredDetections = angleData.detections.filter(d => d.score >= threshold);

    // Draw each detection
    filteredDetections.forEach(detection => {
        const bbox = detection.bbox || [0, 0, 0, 0];
        const [x1, y1, x2, y2] = bbox;
        const width = x2 - x1;
        const height = y2 - y1;

        const color = detection.color || [0, 0, 255];
        const rgbColor = `rgb(${color[2]}, ${color[1]}, ${color[0]})`;

        // Draw rectangle
        ctx.strokeStyle = rgbColor;
        ctx.lineWidth = 4;
        ctx.strokeRect(x1, y1, width, height);

        // Draw label
        const label = `${detection.class_name}: ${(detection.score * 100).toFixed(1)}%`;
        ctx.font = 'bold 18px sans-serif';
        const labelWidth = ctx.measureText(label).width + 16;
        const labelHeight = 28;

        ctx.fillStyle = rgbColor;
        ctx.fillRect(x1, y1 - labelHeight - 4, labelWidth, labelHeight);

        ctx.fillStyle = 'white';
        ctx.fillText(label, x1 + 8, y1 - 10);
    });
}

/**
 * Toggle detections in viewer
 */
function toggleViewerDetections() {
    const checkbox = document.getElementById('viewer-detection-toggle');
    window.multiAngleData.showDetections = checkbox ? checkbox.checked : !window.multiAngleData.showDetections;

    // Sync with main toggle
    const mainCheckbox = document.getElementById('ai-detection-toggle');
    if (mainCheckbox) mainCheckbox.checked = window.multiAngleData.showDetections;

    // Redraw viewer
    const angleData = window.multiAngleData.currentViewerImage;
    if (angleData) {
        const canvas = document.getElementById('viewer-canvas');
        const img = document.getElementById('viewer-image');
        drawViewerBoundingBoxes(canvas, img, angleData);

        // Update detection list
        updateViewerDetectionsList(angleData);
    }

    // Redraw result page
    redrawAllBoundingBoxes();
}

/**
 * Update confidence from viewer slider
 */
function updateViewerConfidence(value) {
    const confidence = parseInt(value) / 100;
    window.multiAngleData.confidenceThreshold = confidence;

    // Update viewer display
    const viewerValueDisplay = document.getElementById('viewer-confidence-value');
    if (viewerValueDisplay) viewerValueDisplay.textContent = value + '%';

    // Sync with main slider
    const mainSlider = document.getElementById('confidence-slider');
    const mainValueDisplay = document.getElementById('confidence-value');
    if (mainSlider) mainSlider.value = value;
    if (mainValueDisplay) mainValueDisplay.textContent = value + '%';

    // Redraw viewer
    const angleData = window.multiAngleData.currentViewerImage;
    if (angleData) {
        const canvas = document.getElementById('viewer-canvas');
        const img = document.getElementById('viewer-image');
        drawViewerBoundingBoxes(canvas, img, angleData);

        // Update detection list
        updateViewerDetectionsList(angleData);
    }

    // Redraw result page
    redrawAllBoundingBoxes();
}

/**
 * Update viewer detections list
 */
function updateViewerDetectionsList(angleData) {
    const detectionsList = document.getElementById('viewer-detections-list');
    if (!detectionsList) return;

    const threshold = window.multiAngleData.confidenceThreshold;
    const filteredDetections = (angleData.detections || []).filter(d => d.score >= threshold);

    detectionsList.innerHTML = '';

    if (filteredDetections.length > 0) {
        filteredDetections.forEach((detection) => {
            const color = detection.color || [0, 0, 255];
            const rgbColor = `rgb(${color[2]}, ${color[1]}, ${color[0]})`;

            const item = document.createElement('div');
            item.className = 'flex items-center gap-2 px-3 py-1.5 bg-white/10 rounded-full';
            item.innerHTML = `
                <div class="w-3 h-3 rounded-full" style="background: ${rgbColor}"></div>
                <span class="text-white text-sm font-medium">${detection.class_name || 'Unknown'}</span>
                <span class="text-white/60 text-xs">${(detection.score * 100).toFixed(0)}%</span>
            `;
            detectionsList.appendChild(item);
        });
    } else {
        detectionsList.innerHTML = '<div class="text-white/50 text-sm">ไม่พบความผิดปกติ (ตาม threshold ที่ตั้งไว้)</div>';
    }
}

/**
 * Close image viewer
 */
function closeImageViewer() {
    const modal = document.getElementById('image-viewer-modal');
    if (modal) modal.classList.add('hidden');
}

/**
 * Reset zoom in image viewer
 */
function resetZoom() {
    const container = document.querySelector('#image-viewer-modal .relative');
    if (container) container.style.transform = 'scale(1)';
}

/**
 * Generate reference ID
 */
function generateReferenceId() {
    const timestamp = Date.now();
    const random = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
    return `SOS-${timestamp}-${random}`;
}

/**
 * Initialize WebSocket message handler
 */
function initWebSocketHandler() {
    if (window.app && window.app.state && window.app.state.ws) {
        const originalOnMessage = window.app.state.ws.onmessage;

        window.app.state.ws.onmessage = function(event) {
            try {
                const data = JSON.parse(event.data);

                if (data.type === 'multi_angle_result') {
                    handleMultiAngleResult(data.data);
                    return;
                }
            } catch (e) {
                // Not JSON, continue
            }

            // Call original handler
            if (originalOnMessage) {
                originalOnMessage.call(window.app.state.ws, event);
            }
        };

        console.log('✅ WebSocket handler patched for multi_angle_result');
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Wait for app to initialize
    setTimeout(() => {
        initWebSocketHandler();

        // Re-patch if WebSocket reconnects
        if (window.app && window.app.state) {
            const originalConnect = window.app.connectWebSocket;
            if (originalConnect) {
                window.app.connectWebSocket = function() {
                    originalConnect.call(window.app);
                    setTimeout(initWebSocketHandler, 1000);
                };
            }
        }
    }, 1500);

    // Handle window resize - redraw boxes
    window.addEventListener('resize', () => {
        if (window.multiAngleData.analysisResult) {
            setTimeout(redrawAllBoundingBoxes, 100);
        }
    });
});

/**
 * Toggle UV Sterilization Light
 */
window.uvActive = false;  // Track UV state

function toggleUV() {
    if (!window.multiAngleWS || !window.multiAngleWS.isConnected) {
        console.error('❌ WebSocket not connected');
        alert('ไม่สามารถเชื่อมต่อกับระบบได้');
        return;
    }

    // Toggle state
    window.uvActive = !window.uvActive;

    // Send command to backend
    window.multiAngleWS.send({
        command: 'TOGGLE_UV',
        params: {
            active: window.uvActive
        }
    });

    console.log('💡 Toggling UV:', window.uvActive ? 'ON' : 'OFF');

    // Update button UI immediately (will be confirmed by backend response)
    updateUVButton(window.uvActive);
}

/**
 * Update UV button appearance
 */
function updateUVButton(isOn) {
    const btn = document.getElementById('uv-control-btn');
    const statusText = document.getElementById('uv-status-text');

    if (!btn || !statusText) return;

    if (isOn) {
        btn.classList.remove('uv-btn-off');
        btn.classList.add('uv-btn-on');
        statusText.textContent = 'ON';
        btn.title = 'คลิกเพื่อปิดไฟ UV';
    } else {
        btn.classList.remove('uv-btn-on');
        btn.classList.add('uv-btn-off');
        statusText.textContent = 'OFF';
        btn.title = 'คลิกเพื่อเปิดไฟ UV';
    }
}

console.log('✅ Multi-Angle Detection module loaded');
