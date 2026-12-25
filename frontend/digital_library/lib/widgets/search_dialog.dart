import 'dart:async';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import '../constants/app_colors.dart';
import '../models/resource.dart';
import '../services/search_service.dart';
import 'search_state.dart';

class SearchDialog extends StatefulWidget {
  const SearchDialog({super.key});

  static void show(BuildContext context) {
    showGeneralDialog(
      context: context,
      barrierDismissible: true,
      barrierLabel: 'Search',
      barrierColor: Colors.black.withValues(alpha: 0.25),
      transitionDuration: const Duration(milliseconds: 200),
      pageBuilder: (context, animation, secondaryAnimation) {
        return const SearchDialog();
      },
    );
  }

  @override
  State<SearchDialog> createState() => _SearchDialogState();
}

class _SearchDialogState extends State<SearchDialog> {
  Timer? _searchDebounce;

  void _handleSearchChanged(String value) {
    _searchDebounce?.cancel();

    final query = value.trim();

    if (query.length < 3) {
      setState(() {
        SearchState.resultCount = 0;
        SearchState.results = [];
        SearchState.error = '';
        SearchState.isSearching = false;
      });
      return;
    }

    _searchDebounce = Timer(const Duration(milliseconds: 400), () async {
      if (!mounted) return;

      setState(() {
        SearchState.isSearching = true;
        SearchState.error = '';
      });

      try {
        final result = await SearchService().searchResources(query);

        if (!mounted) return;

        setState(() {
          SearchState.results = result.resources;
          SearchState.resultCount = result.count;
          SearchState.isSearching = false;
        });
      } catch (e) {
        if (!mounted) return;

        setState(() {
          SearchState.results = [];
          SearchState.error = 'خطا در دریافت نتایج جست‌وجو';
          SearchState.isSearching = false;
        });
      }
    });
  }

  void _clearSearch() {
    _searchDebounce?.cancel();
    SearchState.controller.clear();

    setState(() {
      SearchState.resultCount = 0;
      SearchState.results = [];
      SearchState.error = '';
      SearchState.isSearching = false;
    });
  }

  @override
  void dispose() {
    _searchDebounce?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return BackdropFilter(
      filter: ui.ImageFilter.blur(sigmaX: 5, sigmaY: 5),
      child: Center(
        child: Material(
          color: Colors.transparent,
          child: Directionality(
            textDirection: TextDirection.rtl,
            child: Container(
              width: MediaQuery.of(context).size.width * 0.85,
              constraints: const BoxConstraints(maxWidth: 600),
              padding: const EdgeInsets.all(24),
              decoration: BoxDecoration(
                color: AppColors.cardBackground,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(
                    children: [
                      const Text(
                        'جست‌وجوی کتاب',
                        style: TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.bold,
                          color: AppColors.darkGreen,
                        ),
                      ),
                      const Spacer(),
                      IconButton(
                        onPressed: () => Navigator.pop(context),
                        icon: const Icon(Icons.close),
                      ),
                    ],
                  ),

                  const SizedBox(height: 16),
                  TextField(
                    controller: SearchState.controller,
                    autofocus: true,
                    onChanged: _handleSearchChanged,
                    textAlign: TextAlign.right,
                    decoration: InputDecoration(
                      hintText: 'جست‌وجوی نام کتاب یا نویسنده',
                      prefixIcon: const Icon(Icons.search),
                      suffixIcon: IconButton(
                        icon: Icon(Icons.close, color: Colors.grey.shade400),
                        onPressed: _clearSearch,
                      ),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                  ),

                  const SizedBox(height: 16),

                  Row(
                    children: [
                      const Text('جست‌وجو در :'),
                      const SizedBox(width: 12),
                      Wrap(
                        spacing: 8,
                        children: [
                          ChoiceChip(
                            label: const Text('کتاب‌ها'),
                            showCheckmark: false,
                            selected: SearchState.scope == 'books',
                            onSelected: (selected) {
                              if (selected) {
                                setState(() {
                                  SearchState.scope = 'books';
                                });
                              }
                            },
                          ),
                          ChoiceChip(
                            label: const Text('متن کتاب‌ها'),
                            showCheckmark: false,
                            selected: SearchState.scope == 'text',
                            onSelected: (selected) {
                              if (selected) {
                                setState(() {
                                  SearchState.scope = 'text';
                                });
                              }
                            },
                          ),
                        ],
                      ),
                    ],
                  ),

                  const SizedBox(height: 16),

                  Row(
                    children: [
                      const Text(
                        'تعداد نتایج :',
                        style: TextStyle(
                          fontFamily: 'DigiHamishe',
                          fontSize: 14,
                        ),
                      ),
                      const SizedBox(width: 22),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 18,
                          vertical: 8,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.cream,
                          borderRadius: BorderRadius.circular(10),
                          border: Border.all(color: AppColors.border),
                        ),
                        child: Text(
                          '${SearchState.resultCount}',
                          style: const TextStyle(
                            fontFamily: 'DigiHamishe',
                            fontSize: 13,
                            color: AppColors.darkGreen,
                          ),
                        ),
                      ),
                    ],
                  ),

                  const SizedBox(height: 22),

                  Center(
                    child: FractionallySizedBox(
                      widthFactor: 0.9,
                      child: Divider(
                        height: 1,
                        thickness: 1,
                        color: Colors.grey.shade300,
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),

                  if (SearchState.isSearching)
                    const Padding(
                      padding: EdgeInsets.all(16),
                      child: CircularProgressIndicator(),
                    )
                  else if (SearchState.error.isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text(
                        SearchState.error,
                        style: const TextStyle(color: Colors.red),
                      ),
                    )
                  else if (SearchState.controller.text.trim().length >= 3 &&
                      SearchState.results.isEmpty)
                    const Padding(
                      padding: EdgeInsets.all(12),
                      child: Text('نتیجه‌ای پیدا نشد'),
                    ),

                  ConstrainedBox(
                    constraints: const BoxConstraints(maxHeight: 250),
                    child: ListView.separated(
                      shrinkWrap: true,
                      itemCount: SearchState.results.length,
                      separatorBuilder: (_, __) => const Divider(height: 1),
                      itemBuilder: (context, index) {
                        final Resource resource = SearchState.results[index];

                        return ListTile(
                          title: Text(resource.title),
                          subtitle: Text(
                            resource.authors.isEmpty
                                ? 'نویسنده نامشخص'
                                : resource.authors,
                          ),
                          onTap: () {
                            // اتصال به صفحه جزئیات در مرحله بعد
                          },
                        );
                      },
                    ),
                  ),

                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(8),
                        ),
                      ),
                      onPressed: () {
                        Navigator.pop(context);
                        Navigator.pushNamed(context, '/advanced-search');
                      },
                      child: const Text('مشاهده همه نتایج'),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
