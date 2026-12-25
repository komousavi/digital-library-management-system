import '../models/category.dart';
import 'package:flutter/material.dart';
import '../constants/app_colors.dart';
import '../widgets/app_header.dart';
import '../widgets/layered_card.dart';
import '../widgets/book_card.dart';
import '../models/home_response.dart';
import '../services/home_services.dart';
import '../models/resource.dart';
import 'advanced_search_screen.dart';
import 'resource_list_screen.dart';
import 'subscription_plans_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int selectedCategoryIndex = 0;

  final HomeService _homeService = HomeService();
  late Future<HomeResponse> _homeDataFuture;
  final List<Color> categoryColors = [
    const Color(0xFFB6C79E),
    const Color(0xFFA8C5C0),
    const Color(0xFFD8B98C),
    const Color(0xFFC5B4D6),
    const Color(0xFFD9B7A8),
    const Color(0xFFB8B4D3),
    const Color(0xFFD5C58F),
  ];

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
                Text(
                  snapshot.error.toString().replaceFirst('Exception: ', ''),
                  textDirection: TextDirection.ltr,
                ),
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
            _buildLatestBooksSection(homeData.latest),
            _buildCategoriesSection(
              homeData.categories,
              isWide,
              homeData.latest,
              homeData.featured,
            ),
          ],
        );
      },
    );
  }

  Widget _buildSelectedCategoryPanel(
    List<Category> categories,
    bool isWide,
    List<Resource> latest,
    List<Resource> featured,
  ) {
    if (categories.isEmpty) {
      return const Center(
        child: Text('هنوز دسته‌بندی‌ای برای نمایش وجود ندارد.'),
      );
    }

    final selectedCategory = categories[selectedCategoryIndex];
    return LayeredCard(
      isWide: isWide,
      backingColor:
          categoryColors[selectedCategoryIndex % categoryColors.length],
      padding: const EdgeInsets.all(28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'کتاب‌های ${selectedCategory.name}',
            style: const TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.bold,
              color: AppColors.darkGreen,
            ),
          ),

          const SizedBox(height: 30),
          _buildCategoryCollectionRow('تازه‌ترین کتاب‌ها', latest),
          const SizedBox(height: 30),
          _buildCategoryCollectionRow('محبوب‌ترین کتاب‌ها', []),
          const SizedBox(height: 30),
          _buildCategoryCollectionRow('مجموعه پیشنهادی', featured),
        ],
      ),
    );
  }

  Widget _buildCategoryCollectionRow(String title, List<Resource> books) {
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
        if (books.isEmpty)
          const Padding(
            padding: EdgeInsets.all(20),
            child: Text('هنوز کتابی برای نمایش وجود ندارد.'),
          )
        else
          SizedBox(
            height: 240,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: books.length,
              separatorBuilder: (context, index) => const SizedBox(width: 15),
              itemBuilder: (context, index) {
                final book = books[index];
                return BookCard(
                  title: book.title,
                  author: book.authors.isEmpty
                      ? 'نام نویسنده ثبت نشده'
                      : book.authors,
                  language: book.language.isEmpty ? 'نامشخص' : book.language,
                  isPublic: book.accessType == 'public',
                  width: 145,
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
    required VoidCallback onTap,
  }) {
    return LayeredCard(
      isWide: isWide,
      padding: const EdgeInsets.all(18),
      child: InkWell(
        onTap: onTap,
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

  Widget _buildLatestBooksSection(List<Resource> books) {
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
        if (books.isEmpty)
          const Center(
            child: Padding(
              padding: EdgeInsets.all(20),
              child: Text('هنوز کتابی برای نمایش وجود ندارد.'),
            ),
          )
        else
          SizedBox(
            height: 260,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: books.length,
              separatorBuilder: (context, index) => const SizedBox(width: 20),
              itemBuilder: (context, index) {
                final book = books[index];

                return BookCard(
                  title: book.title,
                  author: book.authors.isEmpty
                      ? 'نام نویسنده ثبت نشده'
                      : book.authors,
                  language: book.language.isEmpty ? 'نامشخص' : book.language,
                  isPublic: true,
                );
              },
            ),
          ),
      ],
    );
  }

  Widget _buildCategoriesSection(
    List<Category> categories,
    bool isWide,
    List<Resource> latest,
    List<Resource> featured,
  ) {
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
            itemCount: categories.length,
            separatorBuilder: (context, index) => const SizedBox(width: 16),
            itemBuilder: (context, index) {
              return _buildCategoryCard(categories[index], index, isWide);
            },
          ),
        ),
        const SizedBox(height: 35),
        _buildSelectedCategoryPanel(categories, isWide, latest, featured),
      ],
    );
  }

  Widget _buildCategoryCard(Category category, int index, bool isWide) {
    final color = categoryColors[index % categoryColors.length];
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
                    category.name,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: AppColors.darkGreen,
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
                              child: category.name == 'ادبیات'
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
                              GridView.count(
                                crossAxisCount: 2,
                                shrinkWrap: true,
                                physics: const NeverScrollableScrollPhysics(),
                                crossAxisSpacing: 20,
                                mainAxisSpacing: 20,
                                childAspectRatio: 2.9,
                                children: [
                                  _buildQuickAccessCard(
                                    title: 'کتاب‌های عمومی',
                                    subtitle:
                                        'کتاب‌های مورد علاقه‌ات را رایگان بخوان.',
                                    icon: Icons.menu_book_rounded,
                                    isWide: true,
                                    onTap: () {
                                      Navigator.push(
                                        context,
                                        MaterialPageRoute(
                                          builder: (context) =>
                                              const ResourceListScreen(
                                                onlyPublic: true,
                                              ),
                                        ),
                                      );
                                    },
                                  ),
                                  _buildQuickAccessCard(
                                    title: 'جست‌وجوی پیشرفته',
                                    subtitle:
                                        'کتاب مورد نظرت را با فیلترها پیدا کن.',
                                    icon: Icons.manage_search_rounded,
                                    isWide: true,
                                    onTap: () {
                                      Navigator.push(
                                        context,
                                        MaterialPageRoute(
                                          builder: (context) =>
                                              const AdvancedSearchScreen(),
                                        ),
                                      );
                                    },
                                  ),
                                  _buildQuickAccessCard(
                                    title: 'همه منابع',
                                    subtitle:
                                        'تمام منابع کتابخانه را مشاهده کن.',
                                    icon: Icons.library_books_rounded,
                                    isWide: true,
                                    onTap: () {
                                      Navigator.push(
                                        context,
                                        MaterialPageRoute(
                                          builder: (context) =>
                                              const ResourceListScreen(),
                                        ),
                                      );
                                    },
                                  ),
                                  _buildQuickAccessCard(
                                    title: 'خرید اشتراک',
                                    subtitle:
                                        'طرح‌های اشتراک کتابخانه را ببین.',
                                    icon: Icons.card_membership_rounded,
                                    isWide: true,
                                    onTap: () {
                                      Navigator.push(
                                        context,
                                        MaterialPageRoute(
                                          builder: (context) =>
                                              const SubscriptionPlansScreen(),
                                        ),
                                      );
                                    },
                                  ),
                                ],
                              ),
                              const SizedBox(height: 45),

                              // Home API Content
                              _buildHomeContent(isWide),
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
