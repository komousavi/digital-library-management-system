import 'dart:convert';
import 'package:http/http.dart' as http;

import '../constants/api_constants.dart';
import '../models/resource.dart';

class SearchService {
  Future<ResourceSearchResult> searchResources(String query) async {
    final uri = Uri.parse(ApiConstants.resourcesUrl).replace(
      queryParameters: {'search': query.trim()},
    );

    final response = await http
        .get(
      uri,
      headers: {'Content-Type': 'application/json'},
    )
        .timeout(const Duration(seconds: 15));

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);
      final List<dynamic> results = data['results'];

      return ResourceSearchResult(
        count: data['count'],
        resources: results
            .map((item) => Resource.fromJson(item))
            .toList(),
      );
    }

    throw Exception(
      'جست‌وجوی منابع ناموفق بود. (کد ${response.statusCode})',
    );
  }
}

class ResourceSearchResult {
  final int count;
  final List<Resource> resources;

  ResourceSearchResult({
    required this.count,
    required this.resources,
  });
}