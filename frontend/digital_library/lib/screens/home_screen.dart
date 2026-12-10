import 'package:flutter/material.dart';
import '../constants/app_colors.dart';
import '../widgets/app_header.dart';
import '../widgets/layered_card.dart';
import '../widgets/book_card.dart';
import '../models/home_response.dart';
import '../services/home_services.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int selectedCategoryIndex = 0;

  final HomeService _homeService = HomeService();
  late Future<HomeResponse> _homeDataFuture;

  Widget _buildHomeContent(bool isWide) {
    return FutureBuilder<HomeResponse>(
      future: _homeDataFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(
            child: CircularProgressIndicator(color: AppColors.green),
          );
        }

        if (snapshot.hasError) {
          return Center(
            child: Column(
              children: [
                const Text('دریافت اطلاعات صفحه اصلی ناموفق بود.'),
                const SizedBox(height: 10),
                TextButton(
                  onPressed: () {
                    setState(() {
                      _homeDataFuture = _homeService.getHomeData();
                    });
                  },
                  child: const Text('تلاش مجدد'),
                ),
              ],
            ),
          );
        }

        final homeData = snapshot.data!;

        return Column(
          children: [
            _buildLatestBooksSection(),
            _buildCategoriesSection(isWide),
          ],
        );
      },
    );
  }

  Widget _buildSelectedCategoryPanel(bool isWide) {
    final categories = [
      {'title': 'ادبیات', 'color': const Color(0xFFB6C79E)},
      {'title': 'علوم کامپیوتر', 'color': const Color(0xFFA8C5C0)},
      {'title': 'تاریخ', 'color': const Color(0xFFD8B98C)},
      {'title': 'روان‌شناسی', 'color': const Color(0xFFC5B4D6)},
      {'title': 'هنر و معماری', 'color': const Color(0xFFD9B7A8)},
      {'title': 'فلسفه', 'color': const Color(0xFFB8B4D3)},
      {'title': 'کسب‌وکار و مدیریت', 'color': const Color(0xFFD5C58F)},
    ];

    final selectedCategory = categories[selectedCategoryIndex];

    return LayeredCard(
      isWide: isWide,
      backingColor: selectedCategory['color'] as Color,
      padding: const EdgeInsets.all(28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'کتاب‌های ${selectedCategory['title']}',
            style: const TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: AppColors.darkGreen,
            ),
          ),

          const SizedBox(height: 30),

          _buildCategoryCollectionRow('تازه‌ترین کتاب‌ها'),

          const SizedBox(height: 30),

          _buildCategoryCollectionRow('محبوب‌ترین کتاب‌ها'),

          const SizedBox(height: 30),

          _buildCategoryCollectionRow('مجموعه پیشنهادی'),
        ],
      ),
    );
  }

  Widget _buildCategoryCollectionRow(String title) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              title,
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: AppColors.darkGreen,
              ),
            ),
            TextButton(
              onPressed: () {},
              child: const Text(
                'مشاهده همه',
                style: TextStyle(color: AppColors.green),
              ),
            ),
          ],
        ),
        const SizedBox(height: 15),
        SizedBox(
          height: 210,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: 10,
            separatorBuilder: (context, index) => const SizedBox(width: 15),
            itemBuilder: (context, index) {
              return const BookCard(
                title: 'عنوان کتاب',
                author: 'نام نویسنده',
                language: 'فارسی',
                isPublic: true,
                width: 120,
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildHeroSection() {
    return Container(
      width: double.infinity,
      height: 420,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        image: const DecorationImage(
          //image: AssetImage('assets/images/hero_banner.png'),
          image: AssetImage('assets/images/hero-library.png'),
          fit: BoxFit.cover,
        ),
      ),
    );
  }

  Widget _buildQuickAccessCard({
    required String title,
    required String subtitle,
    required IconData icon,
    required bool isWide,
  }) {
    return LayeredCard(
      isWide: isWide,
      padding: const EdgeInsets.all(18),
      child: InkWell(
        onTap: () {},
        borderRadius: BorderRadius.circular(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Icon(icon, size: 36, color: AppColors.green),
                Icon(Icons.arrow_forward_rounded, color: AppColors.green),
              ],
            ),

            const SizedBox(height: 14),

            Text(
              title,
              style: const TextStyle(
                fontSize: 19,
                fontWeight: FontWeight.bold,
                color: AppColors.darkGreen,
              ),
            ),

            const SizedBox(height: 8),

            Text(
              subtitle,
              style: const TextStyle(
                fontSize: 13,
                color: AppColors.secondaryText,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildLatestBooksSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text(
              'تازه‌ترین کتاب‌ها',
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: AppColors.darkGreen,
              ),
            ),

            TextButton(
              onPressed: () {},
              child: const Text(
                'مشاهده همه',
                style: TextStyle(
                  color: AppColors.green,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ),
          ],
        ),

        const SizedBox(height: 20),

        SizedBox(
          height: 260,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: 10,
            separatorBuilder: (context, index) => const SizedBox(width: 20),
            itemBuilder: (context, index) {
              return const BookCard(
                title: 'عنوان کتاب',
                author: 'نام نویسنده',
                language: 'فارسی',
                isPublic: true,
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildBookCard() {
    return SizedBox(
      width: 150,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Container(
              width: double.infinity,
              decoration: BoxDecoration(
                color: AppColors.iconBackground,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.border),
              ),
              child: const Center(
                child: Icon(
                  Icons.menu_book_rounded,
                  size: 55,
                  color: AppColors.green,
                ),
              ),
            ),
          ),

          const SizedBox(height: 12),

          const Text(
            'عنوان کتاب',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.bold,
              color: AppColors.darkGreen,
            ),
          ),

          const SizedBox(height: 5),

          const Text(
            'نام نویسنده',
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontSize: 13, color: AppColors.secondaryText),
          ),
        ],
      ),
    );
  }

  Widget _buildCategoriesSection(bool isWide) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 45),

        const Text(
          'دسته‌بندی کتاب‌ها',
          style: TextStyle(
            fontSize: 24,
            fontWeight: FontWeight.bold,
            color: AppColors.darkGreen,
          ),
        ),

        const SizedBox(height: 20),

        SizedBox(
          height: 230,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: 7,
            separatorBuilder: (context, index) => const SizedBox(width: 16),
            itemBuilder: (context, index) {
              return _buildCategoryCard(index, isWide);
            },
          ),
        ),
        const SizedBox(height: 35),
        _buildSelectedCategoryPanel(isWide),
      ],
    );
  }

  Widget _buildCategoryCard(int index, bool isWide) {
    final categories = [
      {
        'title': 'ادبیات',
        'description': 'سفری به دنیای داستان‌ها و شعرها',
        'color': const Color(0xFFB6C79E),
      },
      {
        'title': 'علوم کامپیوتر',
        'description': 'دانش، فناوری و دنیای دیجیتال',
        'color': const Color(0xFFA8C5C0),
      },
      {
        'title': 'تاریخ',
        'description': 'روایت تمدن‌ها و گذشته انسان',
        'color': const Color(0xFFD8B98C),
      },
      {
        'title': 'روان‌شناسی',
        'description': 'شناخت ذهن و رفتار انسان',
        'color': const Color(0xFFC5B4D6),
      },
      {
        'title': 'هنر و معماری',
        'description': 'دنیای هنر، طراحی و خلاقیت',
        'color': Color(0xFFD9B7A8),
      },
      {
        'title': 'فلسفه',
        'description': 'اندیشه‌ها و پرسش‌های بنیادین',
        'color': Color(0xFFB8B4D3),
      },
      {
        'title': 'کسب‌وکار و مدیریت',
        'description': 'مهارت‌های حرفه‌ای و دنیای تجارت',
        'color': Color(0xFFD5C58F),
      },
    ];

    final category = categories[index];
    final color = category['color'] as Color;
    final isSelected = selectedCategoryIndex == index;

    return SizedBox(
      width: 250,
      child: InkWell(
        onTap: () {
          setState(() {
            selectedCategoryIndex = index;
          });
        },
        borderRadius: BorderRadius.circular(16),
        child: LayeredCard(
          isWide: isSelected,
          showBackingLayer: isSelected,
          padding: EdgeInsets.zero,
          backingColor: color,
          child: ClipRRect(
            borderRadius: BorderRadius.circular(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(18),
                  color: color,
                  child: Text(
                    category['title'] as String,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: AppColors.darkGreen,
                    ),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
                  child: Text(
                    category['description'] as String,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 13,
                      color: AppColors.secondaryText,
                    ),
                  ),
                ),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 8,
                    ),
                    child: Row(
                      children: List.generate(
                        3,
                        (index) => Expanded(
                          child: Container(
                            height: 75,
                            margin: const EdgeInsets.symmetric(horizontal: 4),
                            child: ClipRRect(
                              borderRadius: BorderRadius.circular(6),
                              child: category['title'] == 'ادبیات'
                                  ? Image.asset(
                                      'assets/images/literature_1.jpg',
                                      fit: BoxFit.cover,
                                      width: double.infinity,
                                    )
                                  : Container(
                                      width: double.infinity,
                                      color: color.withValues(alpha: 0.35),
                                      child: const Icon(
                                        Icons.menu_book_rounded,
                                        color: AppColors.darkGreen,
                                      ),
                                    ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  void initState() {
    super.initState();
    _homeDataFuture = _homeService.getHomeData();
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: AppColors.cream,
        body: LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 850;

            return SingleChildScrollView(
              child: Column(
                children: [
                  // Header
                  AppHeader(isWide: isWide),

                  // Hero Image
                  _buildHeroSection(),

                  // Main Content Panel
                  Transform.translate(
                    offset: const Offset(0, -35),
                    child: Container(
                      width: double.infinity,
                      decoration: const BoxDecoration(
                        color: AppColors.cream,
                        borderRadius: BorderRadius.vertical(
                          top: Radius.circular(30),
                        ),
                      ),
                      child: Center(
                        child: Container(
                          width: double.infinity,
                          constraints: const BoxConstraints(maxWidth: 1150),
                          padding: const EdgeInsets.symmetric(
                            horizontal: 30,
                            vertical: 55,
                          ),
                          child: Column(
                            children: [
                              // Quick Access Cards
                              isWide
                                  ? Row(
                                      mainAxisAlignment:
                                          MainAxisAlignment.center,
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        SizedBox(
                                          width: 350,
                                          child: _buildQuickAccessCard(
                                            title: 'کتاب‌های عمومی',
                                            subtitle:
                                                'کتاب‌های مورد علاقه‌ات را رایگان بخوان.',
                                            icon: Icons.menu_book_rounded,
                                            isWide: isWide,
                                          ),
                                        ),
                                        const SizedBox(width: 30),
                                        SizedBox(
                                          width: 350,
                                          child: _buildQuickAccessCard(
                                            title: 'جست و جوی پیشرفته',
                                            subtitle:
                                                'محبوب‌ترین کتاب‌های کتابخانه را کشف کن.',
                                            icon: Icons.manage_search_rounded,
                                            isWide: isWide,
                                          ),
                                        ),
                                      ],
                                    )
                                  : Column(
                                      children: [
                                        _buildQuickAccessCard(
                                          title: 'کتاب‌های رایگان',
                                          subtitle:
                                              'کتاب‌های مورد علاقه‌ات را رایگان بخوان.',
                                          icon: Icons.menu_book_rounded,
                                          isWide: isWide,
                                        ),
                                        const SizedBox(height: 20),
                                        _buildQuickAccessCard(
                                          title: 'کتاب‌های پرفروش',
                                          subtitle:
                                              'محبوب‌ترین کتاب‌های کتابخانه را کشف کن.',
                                          icon: Icons.trending_up_rounded,
                                          isWide: isWide,
                                        ),
                                      ],
                                    ),

                              const SizedBox(height: 45),

                              // Latest Books
                              _buildLatestBooksSection(),

                              // Categories
                              _buildCategoriesSection(isWide),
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
        ),
      ),
    );
  }
}
