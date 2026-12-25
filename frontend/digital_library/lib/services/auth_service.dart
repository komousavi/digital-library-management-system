import 'dart:convert';
import 'package:http/http.dart' as http;

import '../constants/api_constants.dart';
import 'token_storage.dart';

class AuthService {
  String _getErrorMessage(dynamic data) {
    if (data is Map) {
      if (data['detail'] != null) {
        return data['detail'].toString();
      }

      if (data['non_field_errors'] != null) {
        return data['non_field_errors'].toString();
      }

      if (data.isEmpty) {
        return 'پاسخ معتبری از سرور دریافت نشد';
      }

      final message = data.values
          .map((value) => value is List ? value.join(', ') : value.toString())
          .where((value) => value.isNotEmpty)
          .join('\n');

      return message.isNotEmpty ? message : 'خطایی رخ داده است';
    }

    return 'خطایی رخ داده است';
  }

  Map<String, dynamic> _decodeResponseBody(String body) {
    if (body.trim().isEmpty) {
      return {};
    }

    try {
      final decoded = jsonDecode(body);

      if (decoded is Map<String, dynamic>) {
        return decoded;
      }

      return {};
    } on FormatException {
      return {};
    }
  }

  Future<void> login({
    required String username,
    required String password,
  }) async {
    final url = Uri.parse('${ApiConstants.baseUrl}/api/auth/login/');

    final response = await http.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );

    final data = _decodeResponseBody(response.body);

    if (response.statusCode == 200) {
      await TokenStorage.saveTokens(
        access: data['access'],
        refresh: data['refresh'],
      );
      return;
    }

    if (response.statusCode == 401) {
      throw Exception('نام کاربری یا رمز عبور اشتباه است');
    }

    throw Exception(_getErrorMessage(data));
  }

  Future<bool> refreshAccessToken() async {
    final refreshToken = await TokenStorage.getRefreshToken();

    if (refreshToken == null || refreshToken.isEmpty) {
      await TokenStorage.deleteTokens();
      return false;
    }

    final url = Uri.parse('${ApiConstants.baseUrl}/api/auth/token/refresh/');

    try {
      final response = await http.post(
        url,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh': refreshToken}),
      );

      final data = _decodeResponseBody(response.body);

      if (response.statusCode == 200 &&
          data['access'] is String &&
          (data['access'] as String).isNotEmpty) {
        await TokenStorage.saveAccessToken(data['access']);

        if (data['refresh'] is String &&
            (data['refresh'] as String).isNotEmpty) {
          await TokenStorage.saveRefreshToken(data['refresh']);
        }

        return true;
      }

      if (response.statusCode == 400 || response.statusCode == 401) {
        await TokenStorage.deleteTokens();
      }
      return false;
    } catch (_) {
      return false;
    }
  }

  Future<String?> getValidAccessToken() async {
    final accessToken = await TokenStorage.getAccessToken();

    if (accessToken == null || accessToken.isEmpty) {
      return null;
    }

    final isExpired = await TokenStorage.isAccessTokenExpired();

    if (!isExpired) {
      return accessToken;
    }

    final refreshed = await refreshAccessToken();

    if (!refreshed) {
      return null;
    }

    return await TokenStorage.getAccessToken();
  }

  Future<Map<String, dynamic>> getProfile() async {
    final accessToken = await getValidAccessToken();

    if (accessToken == null) {
      throw Exception('لطفاً دوباره وارد حساب کاربری شوید');
    }

    final url = Uri.parse('${ApiConstants.baseUrl}/api/auth/profile/');

    final response = await http.get(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
    );

    final data = _decodeResponseBody(response.body);

    if (response.statusCode == 200) {
      return data;
    }

    if (response.statusCode == 401) {
      await TokenStorage.deleteTokens();
      throw Exception('نشست شما منقضی شده است. دوباره وارد شوید');
    }

    throw Exception(_getErrorMessage(data));
  }

  Future<void> register({
    required String username,
    required String email,
    required String password,
    required String passwordConfirm,
    String firstName = '',
    String lastName = '',
  }) async {
    final url = Uri.parse('${ApiConstants.baseUrl}/api/auth/register/');

    final response = await http.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'username': username,
        'email': email,
        'first_name': firstName,
        'last_name': lastName,
        'password': password,
        'password_confirm': passwordConfirm,
      }),
    );

    final data = _decodeResponseBody(response.body);

    if (response.statusCode != 201) {
      throw Exception(_getErrorMessage(data));
    }
  }
}
