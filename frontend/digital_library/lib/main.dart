import 'package:flutter/material.dart';
import 'screens/register_screen.dart';
import 'screens/login_screen.dart';
import 'screens/home_screen.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'کتابخانه دیجیتال',
      theme: ThemeData(
        fontFamily: 'DigiHamishe',
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF315C46),
        ),
      ),
      //home: const RegisterScreen(),
      //home: const LoginScreen(),
     // home: const HomeScreen(),
      initialRoute: '/',
      routes: {
        '/': (context) => const HomeScreen(),
        '/login': (context) => const LoginScreen(),
        '/register': (context) => const RegisterScreen(),
      },
    );
  }
}