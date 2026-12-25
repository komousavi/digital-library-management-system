import 'package:flutter/material.dart';
import '../models/resource.dart';
import '../services/resource_service.dart';
import '../widgets/app_header.dart';
import '../widgets/book_card.dart';

class ResourceListScreen extends StatefulWidget {
  final bool onlyPublic;

  const ResourceListScreen({super.key, this.onlyPublic = false});

  @override
  State<ResourceListScreen> createState() => _ResourceListScreenState();
}

class _ResourceListScreenState extends State<ResourceListScreen> {
  final ResourceService _resourceService = ResourceService();

  late Future<List<Resource>> _resourcesFuture;

  @override
  void initState() {
    super.initState();
    _loadResources();
  }

  void _loadResources() {
    _resourcesFuture = _resourceService.getResources();
  }

  void _retry() {
    setState(() {
      _loadResources();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: const Color(0xFFF8F6EF),
        body: LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 900;

            return Column(
              children: [
                AppHeader(isWide: isWide),
                Expanded(
                  child: FutureBuilder<List<Resource>>(
                    future: _resourcesFuture,
                    builder: (context, snapshot) {
                      if (snapshot.connectionState == ConnectionState.waiting) {
                        return const Center(
                          child: CircularProgressIndicator(
                            color: Color(0xFF315C46),
                          ),
                        );
                      }

                      if (snapshot.hasError) {
                        return Center(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Text(
                                'دریافت منابع با مشکل مواجه شد.',
                                style: TextStyle(fontSize: 16),
                              ),
                              const SizedBox(height: 12),
                              ElevatedButton(
                                onPressed: _retry,
                                child: const Text('تلاش مجدد'),
                              ),
                            ],
                          ),
                        );
                      }

                      final resources = snapshot.data ?? [];
                      final displayedResources = widget.onlyPublic
                          ? resources
                                .where(
                                  (resource) => resource.accessType == 'public',
                                )
                                .toList()
                          : resources;

                      if (displayedResources.isEmpty) {
                        return const Center(
                          child: Text(
                            'هنوز منبعی برای نمایش وجود ندارد.',
                            style: TextStyle(fontSize: 16),
                          ),
                        );
                      }

                      return SingleChildScrollView(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 24,
                          vertical: 30,
                        ),
                        child: Center(
                          child: ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 1150),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  widget.onlyPublic
                                      ? 'کتاب‌های عمومی'
                                      : 'همه منابع',
                                  style: const TextStyle(
                                    fontSize: 24,
                                    fontWeight: FontWeight.bold,
                                    color: Color(0xFF234B36),
                                  ),
                                ),
                                const SizedBox(height: 24),
                                LayoutBuilder(
                                  builder: (context, gridConstraints) {
                                    final width = gridConstraints.maxWidth;

                                    final crossAxisCount = width >= 900
                                        ? 4
                                        : width >= 600
                                        ? 3
                                        : 2;

                                    return GridView.builder(
                                      shrinkWrap: true,
                                      physics:
                                          const NeverScrollableScrollPhysics(),
                                      itemCount: displayedResources.length,
                                      gridDelegate:
                                          SliverGridDelegateWithFixedCrossAxisCount(
                                            crossAxisCount: crossAxisCount,
                                            crossAxisSpacing: 20,
                                            mainAxisSpacing: 24,
                                            childAspectRatio: 0.62,
                                          ),
                                      itemBuilder: (context, index) {
                                        final resource = displayedResources[index];

                                        return BookCard(
                                          title: resource.title,
                                          author: resource.authors,
                                          language: resource.language,
                                          isPublic:
                                              resource.accessType == 'public',
                                          width: double.infinity,
                                        );
                                      },
                                    );
                                  },
                                ),
                              ],
                            ),
                          ),
                        ),
                      );
                    },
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
