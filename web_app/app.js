// Smart Oral Station - Web Application
// WebSocket-based UI for Raspberry Pi touchscreen

class SmartOralStationApp {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.systemReady = false;
        this.currentScreen = 'welcome';
        this.detections = [];
        this.serverAddress = null; // Store server address for QR code
        this.currentScanData = {
            startTime: null,
            endTime: null,
            referenceId: null,
            detections: [],
            duration: 0
        };
        
        this.init();
    }
    
    init() {
        // Get DOM elements
        this.screens = {
            welcome: document.getElementById('welcomeScreen'),
            scanning: document.getElementById('scanningScreen'),
            result: document.getElementById('resultScreen'),
            summary: document.getElementById('summaryScreen')
        };
        
        this.statusIndicators = {
            camera: document.getElementById('cameraStatus'),
            ai: document.getElementById('aiStatus')
        };
        
        this.buttons = {
            start: document.getElementById('startButton'),
            stop: document.getElementById('stopButton'),
            capture: document.getElementById('captureButton'),
            done: document.getElementById('doneButton'),
            viewSummary: document.getElementById('viewSummaryButton'),
            exit: document.getElementById('exitButton'),
            exitSummary: document.getElementById('exitButtonSummary')
        };
        
        this.elements = {
            systemStatus: document.getElementById('systemStatus'),
            videoFeed: document.getElementById('videoFeed'),
            progressBar: document.getElementById('progressBar'),
            progressText: document.getElementById('progressText'),
            detectionInfo: document.getElementById('detectionInfo'),
            resultSubtitle: document.getElementById('resultSubtitle'),
            summaryText: document.getElementById('summaryText'),
            detectionsList: document.getElementById('detectionsList')
        };
        
        // Attach event listeners (only if elements exist)
        if (this.buttons.start) {
            this.buttons.start.addEventListener('click', () => this.startScan());
        }
        if (this.buttons.stop) {
            this.buttons.stop.addEventListener('click', () => this.stopScan());
        }
        if (this.buttons.capture) {
            this.buttons.capture.addEventListener('click', () => this.captureAndAnalyze());
        }
        if (this.buttons.done) {
            this.buttons.done.addEventListener('click', () => this.showScreen('welcome'));
        }
        if (this.buttons.viewSummary) {
            this.buttons.viewSummary.addEventListener('click', () => this.showSummaryReport());
        }
        if (this.buttons.exit) {
            this.buttons.exit.addEventListener('click', () => this.exitSystem());
        }
        if (this.buttons.exitSummary) {
            this.buttons.exitSummary.addEventListener('click', () => this.exitSystem());
        }
        
        // Connect to WebSocket
        this.connectWebSocket();
        
        console.log('Smart Oral Station App initialized');
    }
    
    connectWebSocket() {
        // Detect server address from current URL or use localhost
        const hostname = window.location.hostname;
        const port = window.location.port || '8000';
        
        // Store server address for QR code generation
        // Use IP address if not localhost, otherwise try to get it from backend
        if (hostname !== 'localhost' && hostname !== '127.0.0.1') {
            this.serverAddress = `http://${hostname}:${port}`;
        } else {
            // Will be set from backend response if available
            this.serverAddress = null;
        }
        
        const wsUrl = `ws://${hostname}:${port}/ws`;
        console.log('Connecting to', wsUrl);
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.isConnected = true;
            this.sendCommand('GET_STATUS');
            
            // Request server address for QR code
            this.requestServerAddress();
            
            // Request status periodically
            setInterval(() => {
                if (this.isConnected && this.currentScreen === 'welcome') {
                    this.sendCommand('GET_STATUS');
                }
            }, 2000);
        };
        
        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            } catch (error) {
                console.error('Failed to parse message:', error);
            }
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            this.isConnected = false;
            this.updateConnectionStatus(false);
            
            // Reconnect after 3 seconds
            setTimeout(() => this.connectWebSocket(), 3000);
        };
    }
    
    sendCommand(command, params = {}) {
        if (!this.isConnected) {
            console.warn('Not connected, cannot send command:', command);
            return;
        }
        
        const message = {
            command: command,
            params: params
        };
        
        this.ws.send(JSON.stringify(message));
        console.log('Sent command:', command);
    }
    
    handleMessage(data) {
        const type = data.type;
        const payload = data.data;
        
        switch (type) {
            case 'status_update':
                this.handleStatusUpdate(payload);
                break;
            case 'video_frame':
                this.handleVideoFrame(payload);
                break;
            case 'ai_result':
                this.handleAIResult(payload);
                break;
            case 'ai_recommendations':
                this.handleAIRecommendations(payload);
                break;
            case 'server_address':
                this.handleServerAddress(payload);
                break;
            case 'scan_complete':
                this.handleScanComplete(payload);
                break;
                break;
            case 'error':
                console.error('Backend error:', payload.message);
                break;
        }
    }
    
    handleStatusUpdate(status) {
        console.log('Status update:', status);

        // Update status indicators
        const cameraReady = status.camera?.is_ready || false;
        const aiReady = status.ai?.is_ready || false;

        this.updateStatusIndicator('camera', cameraReady);
        this.updateStatusIndicator('ai', aiReady);

        // Update overall system status
        this.systemReady = cameraReady && aiReady;

        if (this.elements.systemStatus) {
            if (this.systemReady) {
                this.elements.systemStatus.textContent = 'System Ready';
                this.elements.systemStatus.className = 'system-status success';
            } else {
                this.elements.systemStatus.textContent = 'System Not Ready';
                this.elements.systemStatus.className = 'system-status error';
            }
        }

        if (this.buttons.start) {
            this.buttons.start.disabled = !this.systemReady;
        }

        // Update scan progress if scanning
        if (status.scan) {
            const progress = status.scan.progress || 0;
            this.updateProgress(progress);

            if (progress >= 100) {
                setTimeout(() => this.showScreen('result'), 1000);
            }
        }
    }
    
    updateStatusIndicator(type, isReady) {
        const indicator = this.statusIndicators[type];
        if (!indicator) return; // Skip if element doesn't exist

        const statusText = indicator.querySelector('.status-text');
        if (!statusText) return; // Skip if status text doesn't exist

        if (isReady) {
            indicator.classList.remove('disconnected');
            indicator.classList.add('connected');
            statusText.textContent = 'Connected';
        } else {
            indicator.classList.remove('connected');
            indicator.classList.add('disconnected');
            statusText.textContent = 'Disconnected';
        }
    }
    
    updateConnectionStatus(connected) {
        if (!connected) {
            this.updateStatusIndicator('camera', false);
            this.updateStatusIndicator('ai', false);
            this.systemReady = false;
            this.elements.systemStatus.textContent = 'System Not Ready';
            this.elements.systemStatus.className = 'system-status error';
            this.buttons.start.disabled = true;
        }
    }
    
    handleVideoFrame(data) {
        if (data.frame) {
            // Display video frame
            if (this.elements.videoFeed) {
                this.elements.videoFeed.src = 'data:image/jpeg;base64,' + data.frame;
                this.elements.videoFeed.classList.add('active');
            }

            const videoPlaceholder = document.querySelector('.video-placeholder');
            if (videoPlaceholder) {
                videoPlaceholder.style.display = 'none';
            }

            // ALSO update webcam-feed for multi-angle mode
            const webcamFeed = document.getElementById('webcam-feed');
            if (webcamFeed) {
                webcamFeed.src = 'data:image/jpeg;base64,' + data.frame;
            }
        }
    }
    
    handleAIResult(result) {
        console.log('AI result:', result);

        const detections = result.detections || [];
        this.detections = detections;

        if (this.elements.detectionInfo) {
            if (detections.length > 0) {
                const maxScore = Math.max(...detections.map(d => d.score || 0));
                this.elements.detectionInfo.textContent = `Abnormalities Detected: ${detections.length} (Score: ${maxScore.toFixed(2)})`;
                this.elements.detectionInfo.className = 'detection-info error';
            } else {
                this.elements.detectionInfo.textContent = 'No Abnormalities Detected';
                this.elements.detectionInfo.className = 'detection-info success';
                this.detections = [];
            }
        }

        // Automatically show results screen after AI analysis
        console.log('🎯 Analysis complete, showing results...');
        setTimeout(() => {
            this.showScreen('result');
        }, 500);
    }
    
    handleAIRecommendations(data) {
        console.log('AI Recommendations received:', data);

        if (data.success && data.recommendations) {
            // Store recommendations for display in summary screen
            this.aiRecommendations = data.recommendations;
            this.aiModel = data.model_used || 'AI Assistant';

            console.log('✅ AI Recommendations ready:', this.aiRecommendations.substring(0, 100) + '...');

            // Update summary text to include AI recommendations preview
            if (this.detections.length > 0 && this.elements.summaryText) {
                this.elements.summaryText.textContent = `${this.detections.length} abnormality(ies) detected\n✨ AI recommendations available - Click "View Full Report" for details`;
            }
        } else {
            console.warn('⚠️ AI Recommendations failed:', data.error);
            this.aiRecommendations = null;
        }
    }
    
    handleServerAddress(data) {
        console.log('Server address received:', data);
        if (data.address) {
            this.serverAddress = data.address;
            console.log('✅ QR codes will use:', this.serverAddress);
        }
    }
    
    requestServerAddress() {
        // Request server's actual IP address for QR code generation
        this.sendCommand('GET_SERVER_ADDRESS');
    }
    
    handleScanComplete(data) {
        console.log('Scan complete:', data);
    }
    
    updateProgress(progress) {
        if (!this.elements.progressBar || !this.elements.progressText) return;

        this.elements.progressBar.style.width = progress + '%';
        this.elements.progressText.textContent = Math.round(progress) + '%';

        // Add animation to progress text
        this.elements.progressText.style.animation = 'none';
        setTimeout(() => {
            if (this.elements.progressText) {
                this.elements.progressText.style.animation = 'numberPulse 0.5s ease-out';
            }
        }, 10);

        // Change progress bar color based on progress
        if (progress >= 100 && this.elements.progressBar) {
            this.elements.progressBar.style.background = 'linear-gradient(90deg, #4CAF50 0%, #66BB6A 100%)';
        }
    }
    
    showScreen(screenName) {
        console.log('Showing screen:', screenName);

        // Hide all screens with animation
        Object.values(this.screens).forEach(screen => {
            if (screen) {
                screen.classList.remove('active');
            }
        });

        // Show target screen with animation
        setTimeout(() => {
            if (this.screens[screenName]) {
                this.screens[screenName].classList.add('active');
            }
            this.currentScreen = screenName;

            // Screen-specific actions
            if (screenName === 'result') {
                this.showResults();
            } else if (screenName === 'welcome') {
                this.resetScanningScreen();
            } else if (screenName === 'scanning') {
                // Add animation class to video placeholder
                const placeholder = document.querySelector('.video-placeholder');
                if (placeholder) {
                    placeholder.style.animation = 'pulse 2s ease-in-out infinite';
                }
            }
        }, 100);
    }
    
    showResults() {
        const numDetections = this.detections.length;

        if (numDetections === 0) {
            if (this.elements.resultSubtitle) {
                this.elements.resultSubtitle.textContent = 'No Abnormalities Detected';
                this.elements.resultSubtitle.className = 'subtitle success';
            }
            if (this.elements.summaryText) {
                this.elements.summaryText.textContent = 'No abnormalities detected in oral cavity\nOral health is good';
            }
            if (this.elements.detectionsList) {
                this.elements.detectionsList.innerHTML = '';
            }
        } else {
            if (this.elements.resultSubtitle) {
                this.elements.resultSubtitle.textContent = 'Abnormalities Detected';
                this.elements.resultSubtitle.className = 'subtitle error';
            }
            if (this.elements.summaryText) {
                this.elements.summaryText.textContent = `${numDetections} abnormality(ies) detected\nPlease consult a dentist for further examination`;
            }

            // Display detection cards
            if (this.elements.detectionsList) {
                this.elements.detectionsList.innerHTML = '';
                this.detections.forEach((detection, index) => {
                    const card = this.createDetectionCard(index + 1, detection);
                    this.elements.detectionsList.appendChild(card);
                });
            }
        }
    }
    
    createDetectionCard(number, detection) {
        const card = document.createElement('div');
        card.className = 'detection-card';
        card.style.animationDelay = `${(number - 1) * 0.1}s`;
        
        const score = detection.score || 0;
        const scoreClass = score > 0.7 ? 'high' : 'medium';
        const bbox = detection.bbox || [0, 0, 0, 0];
        const className = detection.class || 'Unknown';
        
        card.innerHTML = `
            <div class="detection-header">
                <span class="detection-number">Detection #${number}</span>
                <span class="detection-score ${scoreClass}">Score: ${score.toFixed(2)}</span>
            </div>
            <div class="detection-details">
                Position: X:${Math.round(bbox[0])}, Y:${Math.round(bbox[1])}, W:${Math.round(bbox[2])}, H:${Math.round(bbox[3])}<br>
                Class: ${className}
            </div>
        `;
        
        return card;
    }
    
    resetScanningScreen() {
        this.updateProgress(0);
        if (this.elements.videoFeed) {
            this.elements.videoFeed.classList.remove('active');
            this.elements.videoFeed.src = '';
        }
        const videoPlaceholder = document.querySelector('.video-placeholder');
        if (videoPlaceholder) {
            videoPlaceholder.style.display = 'flex';
        }
        if (this.elements.detectionInfo) {
            this.elements.detectionInfo.textContent = 'No Abnormalities Detected';
            this.elements.detectionInfo.className = 'detection-info success';
        }
        this.detections = [];
    }
    
    startScan() {
        if (!this.systemReady) return;
        
        console.log('Starting screening');
        // Initialize scan data
        this.currentScanData.startTime = new Date();
        this.currentScanData.referenceId = this.generateReferenceId();
        this.currentScanData.detections = [];
        
        this.sendCommand('START_SCAN');
        this.showScreen('scanning');
    }
    
    stopScan() {
        console.log('Stopping screening');
        this.currentScanData.endTime = new Date();
        if (this.currentScanData.startTime) {
            this.currentScanData.duration = Math.round(
                (this.currentScanData.endTime - this.currentScanData.startTime) / 1000
            );
        }
        
        this.sendCommand('STOP_SCAN');
        this.showScreen('welcome');
    }
    
    captureAndAnalyze() {
        console.log('Capturing and analyzing frame');
        this.sendCommand('ANALYZE_FRAME');
    }
    
    generateReferenceId() {
        const timestamp = Date.now();
        const random = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
        return `SOS-${timestamp}-${random}`;
    }
    
    showSummaryReport() {
        console.log('Showing summary report');
        
        // Store detections in scan data
        this.currentScanData.detections = [...this.detections];
        this.currentScanData.endTime = new Date();
        if (this.currentScanData.startTime) {
            this.currentScanData.duration = Math.round(
                (this.currentScanData.endTime - this.currentScanData.startTime) / 1000
            );
        }
        
        // Show summary screen
        this.showScreen('summary');
        
        // Populate summary data
        this.populateSummaryReport();
        
        // Generate QR code
        this.generateQRCode();
    }
    
    populateSummaryReport() {
        const data = this.currentScanData;
        
        // Reference ID (multiple places)
        document.getElementById('referenceId').textContent = data.referenceId || 'N/A';
        document.getElementById('summaryRefId').textContent = data.referenceId || 'N/A';
        
        // Date & Time
        const dateTime = data.startTime ? data.startTime.toLocaleString('en-US', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        }) : 'N/A';
        document.getElementById('summaryDateTime').textContent = dateTime;
        
        // Duration
        const minutes = Math.floor(data.duration / 60);
        const seconds = data.duration % 60;
        document.getElementById('summaryDuration').textContent = 
            `${minutes}m ${seconds}s`;
        
        // Detection counts
        const totalDetections = data.detections.length;
        const highPriority = data.detections.filter(d => (d.score || 0) > 0.7).length;
        
        document.getElementById('summaryTotalDetections').textContent = totalDetections;
        document.getElementById('summaryHighPriority').textContent = highPriority;
        
        // Overall status
        const statusElement = document.getElementById('summaryStatus');
        if (totalDetections === 0) {
            statusElement.textContent = 'Healthy';
            statusElement.className = 'info-value success-text';
        } else if (highPriority > 0) {
            statusElement.textContent = 'Requires Attention';
            statusElement.className = 'info-value error-text';
        } else {
            statusElement.textContent = 'Monitor';
            statusElement.className = 'info-value warning-text';
        }
        
        // Detailed findings
        const findingsContainer = document.getElementById('summaryFindings');
        findingsContainer.innerHTML = '';
        
        if (totalDetections === 0) {
            findingsContainer.innerHTML = '<p class="no-findings">No abnormalities detected during screening</p>';
        } else {
            data.detections.forEach((detection, index) => {
                const finding = document.createElement('div');
                finding.className = 'finding-item';
                const score = detection.score || 0;
                const scoreClass = score > 0.7 ? 'error-text' : 'warning-text';
                
                finding.innerHTML = `
                    <div class="finding-number">${index + 1}</div>
                    <div class="finding-content">
                        <div class="finding-title">Detection #${index + 1} - ${detection.class || 'Unknown'}</div>
                        <div class="finding-detail">Confidence Score: <span class="${scoreClass}">${(score * 100).toFixed(1)}%</span></div>
                        <div class="finding-detail">Location: X:${Math.round(detection.bbox[0])}, Y:${Math.round(detection.bbox[1])}</div>
                    </div>
                `;
                findingsContainer.appendChild(finding);
            });
        }
        
        // Recommendations
        const recommendationsContainer = document.getElementById('summaryRecommendations');
        recommendationsContainer.innerHTML = '';
        
        // Check if we have AI recommendations from OpenRouter
        if (this.aiRecommendations) {
            console.log('📋 Displaying AI-generated recommendations');
            
            // Create a formatted display of AI recommendations
            const aiRecBox = document.createElement('div');
            aiRecBox.className = 'ai-recommendations-box';
            aiRecBox.innerHTML = `
                <div class="ai-rec-header">
                    <span class="material-icons">auto_awesome</span>
                    <h3>AI-Powered Analysis</h3>
                    <span class="ai-model">${this.aiModel || 'AI Assistant'}</span>
                </div>
                <div class="ai-rec-content">
                    ${this.formatMarkdownToHTML(this.aiRecommendations)}
                </div>
            `;
            recommendationsContainer.appendChild(aiRecBox);
        } else {
            // Fallback to basic recommendations if no AI recommendations
            const recommendations = this.generateRecommendations(totalDetections, highPriority);
            recommendations.forEach((rec, index) => {
                const recItem = document.createElement('div');
                recItem.className = 'recommendation-item';
                recItem.innerHTML = `
                    <span class="material-icons">${rec.icon}</span>
                    <div class="recommendation-text">${rec.text}</div>
                `;
                recommendationsContainer.appendChild(recItem);
            });
        }
    }
    
    formatMarkdownToHTML(markdown) {
        // Simple markdown to HTML converter
        let html = markdown;
        
        // Headers
        html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
        html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
        html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
        
        // Bold
        html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        
        // Lists
        html = html.replace(/^\- (.*$)/gim, '<li>$1</li>');
        html = html.replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');
        
        // Line breaks
        html = html.replace(/\n/g, '<br>');
        
        return html;
    }
    
    generateRecommendations(totalDetections, highPriority) {
        const recommendations = [];
        
        if (totalDetections === 0) {
            recommendations.push({
                icon: 'check_circle',
                text: 'Continue maintaining good oral hygiene practices'
            });
            recommendations.push({
                icon: 'event',
                text: 'Schedule regular dental check-ups every 6 months'
            });
            recommendations.push({
                icon: 'restaurant',
                text: 'Maintain a balanced diet and limit sugary foods'
            });
        } else {
            if (highPriority > 0) {
                recommendations.push({
                    icon: 'warning',
                    text: 'Urgent: Consult with a dental specialist as soon as possible'
                });
                recommendations.push({
                    icon: 'medical_services',
                    text: 'Schedule comprehensive oral examination within 1 week'
                });
            } else {
                recommendations.push({
                    icon: 'info',
                    text: 'Schedule follow-up examination with your dentist'
                });
            }
            
            recommendations.push({
                icon: 'monitor_heart',
                text: 'Monitor detected areas for any changes or symptoms'
            });
            recommendations.push({
                icon: 'local_hospital',
                text: 'Seek immediate care if you experience pain or discomfort'
            });
        }
        
        return recommendations;
    }
    
    generateQRCode() {
        // Clear previous QR code
        const qrContainer = document.getElementById('qrcode');
        qrContainer.innerHTML = '';
        
        // Use server address from backend, or fallback to current origin
        const baseUrl = this.serverAddress || window.location.origin;
        const shareUrl = `${baseUrl}/results/${this.currentScanData.referenceId}`;
        
        console.log('📱 Generating QR code with URL:', shareUrl);
        
        // Update share URL input
        document.getElementById('shareUrl').value = shareUrl;
        
        // Generate QR code using qrcode.js library
        new QRCode(qrContainer, {
            text: shareUrl,
            width: 200,
            height: 200,
            colorDark: '#000000',
            colorLight: '#ffffff',
            correctLevel: QRCode.CorrectLevel.H
        });
    }
    
    exitSystem() {
        // Show confirmation dialog
        if (confirm('คุณต้องการออกจากระบบ Smart Oral Station หรือไม่?\n\nDo you want to exit Smart Oral Station?')) {
            // Stop scanning if active
            if (this.currentScreen === 'scanning') {
                this.stopScan();
            }
            
            // Close WebSocket connection
            if (this.ws && this.isConnected) {
                this.ws.close();
            }
            
            // Try multiple methods to close the window/tab
            // Method 1: Standard window.close()
            window.close();
            
            // Method 2: For kiosk mode or fullscreen
            setTimeout(() => {
                if (window.history.length > 1) {
                    window.history.back();
                } else {
                    // Method 3: Show exit message if cannot close
                    document.body.innerHTML = `
                        <div style="display: flex; justify-content: center; align-items: center; height: 100vh; background: #0174ef; color: white; font-family: Arial, sans-serif; text-align: center; padding: 20px;">
                            <div>
                                <div style="font-size: 72px; margin-bottom: 20px;">✓</div>
                                <h1 style="font-size: 36px; margin: 20px 0;">ระบบปิดแล้ว</h1>
                                <h2 style="font-size: 28px; margin: 20px 0;">System Closed</h2>
                                <p style="font-size: 20px; margin-top: 30px;">คุณสามารถปิดหน้าต่างนี้ได้แล้ว<br>You can close this window now</p>
                                <button onclick="location.reload()" style="margin-top: 40px; padding: 15px 30px; font-size: 18px; background: white; color: #0174ef; border: none; border-radius: 8px; cursor: pointer;">
                                    <span style="font-size: 24px; vertical-align: middle;">↻</span> เปิดใหม่ / Restart
                                </button>
                            </div>
                        </div>
                    `;
                }
            }, 100);
        }
    }
}

// Global functions for summary screen buttons
function copyShareUrl() {
    const shareUrlInput = document.getElementById('shareUrl');
    shareUrlInput.select();
    document.execCommand('copy');
    
    // Show feedback
    const button = event.target.closest('button');
    const icon = button.querySelector('.material-icons');
    const originalIcon = icon.textContent;
    icon.textContent = 'check';
    
    setTimeout(() => {
        icon.textContent = originalIcon;
    }, 2000);
}

function printReport() {
    window.print();
}

function downloadReport() {
    alert('Download PDF functionality will be implemented with a PDF generation library');
    // TODO: Implement PDF generation using jsPDF or similar
}

function startNewScreening() {
    if (window.app) {
        window.app.showScreen('welcome');
        window.app.resetScanningScreen();
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new SmartOralStationApp();
});
