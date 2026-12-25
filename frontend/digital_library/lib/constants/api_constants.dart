class ApiConstants {
  static const String baseUrl = 'http://127.0.0.1:8000';

  static const String homeEndpoint = '/api/home/';

  static String get homeUrl => '$baseUrl$homeEndpoint';
  static const String resourcesEndpoint = '/api/resources/';

  static String get resourcesUrl => '$baseUrl$resourcesEndpoint';
}
