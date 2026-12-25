import 'dart:convert';
import 'package:http/http.dart' as http;

import '../constants/api_constants.dart';
import '../models/resource.dart';

class ResourceService {
  Future<List<Resource>> getResources() async {
    final response = await http
        .get(
      Uri.parse(ApiConstants.resourcesUrl),
      headers: {'Content-Type': 'application/json'},
    )
        .timeout(const Duration(seconds: 15));

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);
      final List<dynamic> results = data['results'];

      return results
          .map((item) => Resource.fromJson(item))
          .toList();
    } else {
      throw Exception(
        'دریافت منابع ناموفق بود. (کد ${response.statusCode})',
      );
    }
  }
}