import 'package:flutter/material.dart';
import '../constants/app_colors.dart';
import '../widgets/app_header.dart';

class AdvancedSearchScreen extends StatelessWidget {
  const AdvancedSearchScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: AppColors.cream,
        body: LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 850;

            return Column(
              children: [
                AppHeader(isWide: isWide),
                const Expanded(
                  child: Center(
                    child: Text(
                      'صفحه جست‌وجوی پیشرفته',
                      style: TextStyle(
                        fontSize: 20,
                        color: AppColors.darkGreen,
                      ),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}