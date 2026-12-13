import 'dart:async';
import 'package:http/http.dart' as http;
import 'auth_service.dart';

class ApiClient {
  final AuthService _authService = AuthService();

  static const Duration _requestTimeout = Duration(seconds: 15);
  static const int _maxRetries = 2;

  Future<Map<String, String>> _getHeaders() async {
    final accessToken = await _authService.getValidAccessToken();

    if (accessToken == null) {
      throw Exception('لطفاً دوباره وارد حساب کاربری خود شوید.');
    }

    return {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer $accessToken',
    };
  }

  // GET request with retry for temporary network errors and 5xx responses.
  Future<http.Response> _getWithRetry(
      Uri url,
      Map<String, String> headers,
      ) async {
    for (int attempt = 0; attempt <= _maxRetries; attempt++) {
      try {
        final response = await http
            .get(url, headers: headers)
            .timeout(_requestTimeout);

        // Retry only for server errors (5xx).
        if (response.statusCode >= 500 &&
            response.statusCode <= 599 &&
            attempt < _maxRetries) {
          await Future.delayed(
            Duration(seconds: attempt + 1),
          );
          continue;
        }

        return response;
      } on http.ClientException {
        if (attempt == _maxRetries) rethrow;

        await Future.delayed(
          Duration(seconds: attempt + 1),
        );
      } on TimeoutException {
        if (attempt == _maxRetries) rethrow;

        await Future.delayed(
          Duration(seconds: attempt + 1),
        );
      }
    }

    throw Exception('دریافت اطلاعات از سرور ناموفق بود.');
  }

  // GET request with automatic token refresh on 401.
  Future<http.Response> get(Uri url) async {
    var headers = await _getHeaders();

    var response = await _getWithRetry(url, headers);

    if (response.statusCode == 401) {
      final refreshed = await _authService.refreshAccessToken();

      if (!refreshed) {
        return response;
      }

      headers = await _getHeaders();

      // Retry the request once after refreshing the access token.
      response = await _getWithRetry(url, headers);
    }

    return response;
  }

  // POST request with token refresh on 401.
  // No automatic retry for network errors or 5xx responses.
  Future<http.Response> post(
      Uri url, {
        Object? body,
      }) async {
    var headers = await _getHeaders();

    var response = await http
        .post(
      url,
      headers: headers,
      body: body,
    )
        .timeout(_requestTimeout);

    if (response.statusCode == 401) {
      final refreshed = await _authService.refreshAccessToken();

      if (!refreshed) {
        return response;
      }

      headers = await _getHeaders();

      // Retry the POST once after refreshing the access token.
      response = await http
          .post(
        url,
        headers: headers,
        body: body,
      )
          .timeout(_requestTimeout);
    }

    return response;
  }
}