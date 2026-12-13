import 'dart:convert';
import 'package:http/http.dart' as http;

import '../constants/api_constants.dart';
import '../models/home_response.dart';

class HomeService {
  Future<HomeResponse> getHomeData() async {
    final response = await http
        .get(
          Uri.parse(ApiConstants.homeUrl),
          headers: {'Content-Type': 'application/json'},
        )
        .timeout(const Duration(seconds: 15));

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);
      return HomeResponse.fromJson(data);
    } else {
      throw Exception(
        'دریافت اطلاعات صفحه اصلی ناموفق بود. (کد ${response.statusCode})',
      );
    }
  }
}
