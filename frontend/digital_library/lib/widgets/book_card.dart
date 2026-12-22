import 'package:flutter/material.dart';

class BookCard extends StatelessWidget {
  final String title;
  final String author;
  final String? imageUrl;
  final String language;
  final bool isPublic;
  final double width;

  const BookCard({
    super.key,
    required this.title,
    required this.author,
    this.imageUrl,
    required this.language,
    required this.isPublic,
    this.width = 150,
  });

  Widget _buildPlaceholder() {
    return Container(
      color: const Color(0xFFE9DFCE),
      child: const Center(
        child: Icon(
          Icons.menu_book_rounded,
          size: 55,
          color: Color(0xFF315C46),
        ),
      ),
    );
  }

  Widget _buildLabel(String text, Color backgroundColor) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        text,
        style: const TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w600,
          color: Color(0xFF234B36),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      width: width,
      decoration: BoxDecoration(
        color: const Color(0xFFFFFDF8),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: const Color(0xFFE0E0E0),
          width: 1,
        ),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 9,vertical: 5),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Book Cover and Labels
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: Stack(
                children: [
                  AspectRatio(
                    aspectRatio: 3 / 4,
                    child: imageUrl != null && imageUrl!.isNotEmpty
                        ? Image.network(
                            imageUrl!,
                            fit: BoxFit.cover,
                            errorBuilder: (context, error, stackTrace) {
                              return _buildPlaceholder();
                            },
                          )
                        : _buildPlaceholder(),
                  ),
                  // Access Label
                  Positioned(
                    top: 8,
                    right: 8,
                    child: _buildLabel(
                      isPublic ? 'عمومی' : 'اشتراکی',
                      isPublic
                          ? const Color(0xFFDCE9D5)
                          : const Color(0xFFE9DFCE),
                    ),
                  ),
                  // Language Label
                  Positioned(
                    top: 8,
                    left: 8,
                    child: _buildLabel(language, const Color(0xFFFFFDF8)),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
            // Book Title
            Text(
              title,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.bold,
                color: Color(0xFF234B36),
              ),
            ),
            const SizedBox(height: 5),
            // Author
            Text(
              author,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 13, color: Color(0xFF77736B)),
            ),
          ],
        ),
      ),
    );
  }
}
