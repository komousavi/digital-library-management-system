import 'category.dart';
import 'resource.dart';

class HomeResponse {
  final List<Category> categories;
  final List<Resource> featured;
  final List<Resource> latest;

  HomeResponse({
    required this.categories,
    required this.featured,
    required this.latest,
  });

  factory HomeResponse.fromJson(Map<String, dynamic> json) {
    return HomeResponse(
      categories: (json['categories'] as List)
          .map((item) => Category.fromJson(item))
          .toList(),
      featured: (json['featured'] as List)
          .map((item) => Resource.fromJson(item))
          .toList(),
      latest: (json['latest'] as List)
          .map((item) => Resource.fromJson(item))
          .toList(),
    );
  }
}
