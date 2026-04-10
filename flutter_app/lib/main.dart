import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'providers/app_state_provider.dart';
import 'screens/welcome_screen.dart';
import 'screens/scanning_screen.dart';
import 'screens/result_screen.dart';
import 'utils/app_theme.dart';

void main() {
  runApp(const SmartOralStationApp());
}

/// Smart Oral Station Application
/// Main entry point for the Flutter application
class SmartOralStationApp extends StatelessWidget {
  const SmartOralStationApp({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => AppStateProvider(
        host: 'localhost', // Change to Raspberry Pi IP for deployment
        port: 8000,
      )..connect(), // Auto-connect on startup
      child: MaterialApp(
        title: 'Smart Oral Station',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        
        // Initial route
        initialRoute: '/',
        
        // Route definitions
        routes: {
          '/': (context) => const WelcomeScreen(),
          '/scanning': (context) => const ScanningScreen(),
          '/result': (context) => const ResultScreen(),
        },
        
        // Error handling
        builder: (context, child) {
          return MediaQuery(
            // Force text scale to 1.0 for medical device consistency
            data: MediaQuery.of(context).copyWith(textScaleFactor: 1.0),
            child: child!,
          );
        },
      ),
    );
  }
}
