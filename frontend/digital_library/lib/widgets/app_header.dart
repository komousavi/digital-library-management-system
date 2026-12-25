import 'package:flutter/material.dart';
import '../constants/app_colors.dart';
import '../services/token_storage.dart';
import '../services/auth_service.dart';
import 'search_dialog.dart';

class AppHeader extends StatefulWidget {
  final bool isWide;

  const AppHeader({super.key, required this.isWide});

  @override
  State<AppHeader> createState() => _AppHeaderState();
}

class _AppHeaderState extends State<AppHeader> {
  late Future<Map<String, dynamic>?> _profileFuture;

  final LayerLink _profileLayerLink = LayerLink();
  OverlayEntry? _profileMenuEntry;

  Future<Map<String, dynamic>?> _loadProfile() async {
    final isLoggedIn = await TokenStorage.hasTokens();
    if (!isLoggedIn) {
      return null;
    }
    return AuthService().getProfile();
  }


  void _showSearchDialog() {
    SearchDialog.show(context);
  }


  void _toggleProfileMenu() {
    if (_profileMenuEntry != null) {
      _hideProfileMenu();
      return;
    }
    _profileMenuEntry = OverlayEntry(
      builder: (context) {
        final screenWidth = MediaQuery.of(context).size.width;
        return Positioned.fill(
          child: Stack(
            children: [
              // Close menu when tapping outside
              GestureDetector(
                behavior: HitTestBehavior.translucent,
                onTap: _hideProfileMenu,
                child: Container(color: Colors.transparent),
              ),

              // Dropdown menu
              CompositedTransformFollower(
                link: _profileLayerLink,
                showWhenUnlinked: false,
                targetAnchor: Alignment.bottomRight,
                followerAnchor: Alignment.topRight,
                offset: const Offset(0, 8),
                child: Material(
                  color: Colors.transparent,
                  child: Container(
                    width: screenWidth < 234 ? screenWidth - 24 : 210,
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: AppColors.cardBackground,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: AppColors.border),
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withValues(alpha: 0.12),
                          blurRadius: 8,
                          offset: const Offset(0, 3),
                        ),
                      ],
                    ),
                    child: Directionality(
                      textDirection: TextDirection.rtl,
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          ListTile(
                            leading: const Icon(
                              Icons.person_outline,
                              color: AppColors.green,
                            ),
                            title: const Text('حساب من'),
                            onTap: _hideProfileMenu,
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(
                              Icons.logout,
                              color: Colors.red,
                            ),
                            title: const Text(
                              'خروج از حساب',
                              style: TextStyle(color: Colors.red),
                            ),
                            onTap: _logout,
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
    Overlay.of(context).insert(_profileMenuEntry!);
  }

  void _hideProfileMenu() {
    _profileMenuEntry?.remove();
    _profileMenuEntry = null;
  }

  @override
  void initState() {
    super.initState();
    _profileFuture = _loadProfile();
  }

  @override
  void dispose() {
    _hideProfileMenu();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Map<String, dynamic>?>(
      future: _profileFuture,
      builder: (context, snapshot) {
        final isLoggedIn =
            snapshot.connectionState == ConnectionState.done &&
            snapshot.data != null;

        final profile = snapshot.data;

        return _buildHeader(context, widget.isWide, isLoggedIn, profile);
      },
    );
  }

  Widget _buildHeader(
    BuildContext context,
    bool isWide,
    bool isLoggedIn,
    Map<String, dynamic>? profile,
  ) {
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
                    readOnly: true,
                    onTap: _showSearchDialog,
                    textAlign: TextAlign.right,
                    decoration: InputDecoration(
                      hintText: 'جست‌وجو',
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

                if (!isLoggedIn) ...[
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
                ] else ...[
                  Row(
                    children: [
                      // Profile dropdown
                      Stack(
                        clipBehavior: Clip.none,
                        children: [
                          // Profile button
                          CompositedTransformTarget(
                            link: _profileLayerLink,
                            child: InkWell(
                              onTap: _toggleProfileMenu,
                              child: Row(
                                children: [
                                  const CircleAvatar(
                                    radius: 21,
                                    backgroundColor: AppColors.iconBackground,
                                    child: Icon(
                                      Icons.person,
                                      color: AppColors.green,
                                      size: 25,
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        profile?['username']?.toString() ??
                                            'کاربر',
                                        style: const TextStyle(
                                          fontWeight: FontWeight.bold,
                                          fontSize: 14,
                                          color: AppColors.text,
                                        ),
                                      ),
                                      Text(
                                        _getRoleLabel(
                                          profile?['role']?.toString(),
                                        ),
                                        style: const TextStyle(
                                          fontSize: 12,
                                          color: AppColors.text,
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(width: 5),
                                  const Icon(
                                    Icons.keyboard_arrow_down,
                                    color: AppColors.text,
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      ),

                      const SizedBox(width: 12),

                      // Notifications
                      IconButton(
                        onPressed: () {},
                        tooltip: 'اعلان‌ها',
                        icon: const Icon(
                          Icons.notifications_none_rounded,
                          color: AppColors.green,
                          size: 27,
                        ),
                      ),
                    ],
                  ),
                ],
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

  String _getRoleLabel(String? role) {
    switch (role?.toUpperCase()) {
      case 'ADMIN':
        return 'مدیر';
      case 'LIBRARIAN':
        return 'کتابدار';
      case 'MEMBER':
        return 'عضو';
      default:
        return 'کاربر';
    }
  }

  Future<void> _logout() async {
    _hideProfileMenu();
    await TokenStorage.deleteTokens();
    if (!mounted) return;
    setState(() {
      _profileFuture = Future.value(null);
    });
  }
}
