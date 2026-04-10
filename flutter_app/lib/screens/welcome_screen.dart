import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_state_provider.dart';
import '../utils/app_theme.dart';

/// Welcome/Standby Screen
/// Initial screen showing system status and start button
class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Consumer<AppStateProvider>(
        builder: (context, appState, _) {
          return Container(
            width: double.infinity,
            height: double.infinity,
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [
                  AppTheme.white,
                  AppTheme.softGrey,
                ],
              ),
            ),
            child: SafeArea(
              child: Column(
                children: [
                  // Top Status Bar
                  _buildStatusBar(context, appState),
                  
                  const SizedBox(height: 60),
                  
                  // Logo and Title
                  _buildHeader(context),
                  
                  const Spacer(),
                  
                  // System Status Indicators
                  _buildSystemStatus(context, appState),
                  
                  const SizedBox(height: 60),
                  
                  // Start Button
                  _buildStartButton(context, appState),
                  
                  const SizedBox(height: 40),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  /// Top status bar with connection indicator
  Widget _buildStatusBar(BuildContext context, AppStateProvider appState) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          // Connection Status
          Row(
            children: [
              Container(
                width: 12,
                height: 12,
                decoration: BoxDecoration(
                  color: appState.isConnected 
                      ? AppTheme.successGreen 
                      : AppTheme.alertRed,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 8),
              Text(
                appState.isConnected ? 'Connected' : 'Disconnected',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: AppTheme.textSecondary,
                ),
              ),
            ],
          ),
          
          // Time Display
          Text(
            _getCurrentTime(),
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: AppTheme.textSecondary,
            ),
          ),
        ],
      ),
    );
  }

  /// Header with logo and title
  Widget _buildHeader(BuildContext context) {
    return Column(
      children: [
        // Logo placeholder (replace with actual logo)
        Container(
          width: 120,
          height: 120,
          decoration: BoxDecoration(
            color: AppTheme.primaryBlue.withOpacity(0.1),
            shape: BoxShape.circle,
          ),
          child: Icon(
            Icons.medical_services_rounded,
            size: 60,
            color: AppTheme.primaryBlue,
          ),
        ),
        
        const SizedBox(height: 24),
        
        Text(
          'Smart Oral Station',
          style: Theme.of(context).textTheme.headlineLarge?.copyWith(
            color: AppTheme.primaryBlue,
            fontWeight: FontWeight.bold,
          ),
        ),
        
        const SizedBox(height: 8),
        
        Text(
          'Automated Oral Cancer Screening',
          style: Theme.of(context).textTheme.bodyLarge?.copyWith(
            color: AppTheme.textSecondary,
          ),
        ),
      ],
    );
  }

  /// System status indicators
  Widget _buildSystemStatus(BuildContext context, AppStateProvider appState) {
    final systemStatus = appState.systemStatus;
    
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 40),
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: AppTheme.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.05),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        children: [
          Text(
            'System Status',
            style: Theme.of(context).textTheme.titleLarge?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          
          const SizedBox(height: 24),
          
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              _buildStatusIndicator(
                context,
                icon: Icons.check_circle_rounded,
                label: 'System Ready',
                isActive: systemStatus.systemReady,
                color: AppTheme.successGreen,
              ),
              
              _buildStatusIndicator(
                context,
                icon: Icons.cleaning_services_rounded,
                label: 'UV Sterilization',
                isActive: systemStatus.uvActive,
                color: AppTheme.warningOrange,
              ),
            ],
          ),
        ],
      ),
    );
  }

  /// Individual status indicator
  Widget _buildStatusIndicator(
    BuildContext context, {
    required IconData icon,
    required String label,
    required bool isActive,
    required Color color,
  }) {
    return Column(
      children: [
        Container(
          width: 60,
          height: 60,
          decoration: BoxDecoration(
            color: isActive ? color.withOpacity(0.1) : AppTheme.softGrey,
            shape: BoxShape.circle,
          ),
          child: Icon(
            icon,
            color: isActive ? color : AppTheme.mediumGrey,
            size: 32,
          ),
        ),
        
        const SizedBox(height: 12),
        
        Text(
          label,
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
            color: isActive ? color : AppTheme.textSecondary,
            fontWeight: isActive ? FontWeight.w600 : FontWeight.normal,
          ),
          textAlign: TextAlign.center,
        ),
      ],
    );
  }

  /// Start screening button
  Widget _buildStartButton(BuildContext context, AppStateProvider appState) {
    final canStart = appState.isConnected && 
                     appState.systemStatus.systemReady &&
                     appState.scanState.canStartScan;

    return SizedBox(
      width: 300,
      height: 70,
      child: ElevatedButton(
        onPressed: canStart
            ? () => _handleStartScreening(context, appState)
            : null,
        style: ElevatedButton.styleFrom(
          backgroundColor: AppTheme.primaryBlue,
          disabledBackgroundColor: AppTheme.mediumGrey,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          elevation: 4,
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              Icons.play_arrow_rounded,
              size: 32,
              color: canStart ? AppTheme.white : AppTheme.textLight,
            ),
            const SizedBox(width: 12),
            Text(
              'START SCREENING',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: canStart ? AppTheme.white : AppTheme.textLight,
              ),
            ),
          ],
        ),
      ),
    );
  }

  /// Handle start screening button press
  Future<void> _handleStartScreening(
    BuildContext context,
    AppStateProvider appState,
  ) async {
    await appState.startScan();
    
    // Navigate to scanning screen
    if (context.mounted) {
      Navigator.pushNamed(context, '/scanning');
    }
  }

  /// Get current time as string
  String _getCurrentTime() {
    final now = DateTime.now();
    return '${now.hour.toString().padLeft(2, '0')}:'
           '${now.minute.toString().padLeft(2, '0')}';
  }
}
