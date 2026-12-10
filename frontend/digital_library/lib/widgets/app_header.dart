import 'package:flutter/material.dart';
import '../constants/app_colors.dart';

class AppHeader extends StatelessWidget {
  final bool isWide;

  const AppHeader({super.key, required this.isWide});

  @override
  Widget build(BuildContext context) {
    return _buildHeader(context, isWide);
  }

  Widget _buildHeader(BuildContext context, bool isWide) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 30, vertical: 18),
      decoration: BoxDecoration(
        color: AppColors.cardBackground,
        border: Border(bottom: BorderSide(color: AppColors.border)),
      ),
      child: isWide
          ? Row(
              children: [
                // Logo
                InkWell(
                  onTap: () {
                    Navigator.pushNamedAndRemoveUntil(
                      context,
                      '/',
                      (route) => false,
                    );
                  },
                  child: Row(
                    children: [
                      Icon(
                        Icons.menu_book_rounded,
                        color: AppColors.green,
                        size: 36,
                      ),
                      const SizedBox(width: 10),
                      Text(
                        'کتابخانه دیجیتال',
                        style: TextStyle(
                          color: AppColors.green,
                          fontSize: 21,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ),
                //const Spacer(),
                const SizedBox(width: 30),

                // Navigation links
                Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _headerLink(context, 'خانه'),
                    const SizedBox(width: 20),
                    _headerLink(context, 'مرور کتاب‌ها'),
                  ],
                ),

                //const Spacer(),
                const SizedBox(width: 40),

                // Search
                SizedBox(
                  width: 220,
                  height: 42,
                  child: TextField(
                    textAlign: TextAlign.right,
                    decoration: InputDecoration(
                      hintText: 'جست‌وجو ',
                      prefixIcon: Icon(Icons.search, color: AppColors.green),
                      filled: true,
                      fillColor: AppColors.cardBackground,
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 12,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide.none,
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide(color: AppColors.iconBackground),
                      ),
                    ),
                  ),
                ),

                //const SizedBox(width: 60),
                const Spacer(),

                OutlinedButton(
                  onPressed: () {
                    Navigator.pushNamed(context, '/login');
                  },
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppColors.green,
                    side: BorderSide(color: AppColors.green),
                    padding: const EdgeInsets.symmetric(horizontal: 18),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: const Text('ورود'),
                ),

                const SizedBox(width: 8),
                // Sign up
                ElevatedButton(
                  onPressed: () {
                    Navigator.pushNamed(context, '/register');
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppColors.green,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 18),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: const Text('ثبت‌نام'),
                ),

                const SizedBox(width: 25),

                // Subscription
                OutlinedButton(
                  onPressed: () {},
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.white,
                    backgroundColor: AppColors.subscriptionButton,
                    side: BorderSide(color: AppColors.green),
                    padding: const EdgeInsets.symmetric(horizontal: 18),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  child: const Text('خرید اشتراک'),
                ),

                const SizedBox(width: 20),
              ],
            )
          : Row(
              children: [
                Icon(Icons.menu, color: AppColors.green, size: 28),
                const Spacer(),
                Text(
                  'کتابخانه دیجیتال',
                  style: TextStyle(
                    color: AppColors.green,
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(width: 8),
                Icon(Icons.menu_book_rounded, color: AppColors.green, size: 28),
              ],
            ),
    );
  }

  Widget _headerLink(BuildContext context, String title) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10),
      child: title == 'خانه'
          ? InkWell(
              onTap: () {
                Navigator.pushNamedAndRemoveUntil(
                  context,
                  '/',
                  (route) => false,
                );
              },
              child: Text(
                title,
                style: const TextStyle(fontSize: 16, color: AppColors.text),
              ),
            )
          : Text(
              title,
              style: const TextStyle(fontSize: 16, color: AppColors.text),
            ),
    );
  }
}
