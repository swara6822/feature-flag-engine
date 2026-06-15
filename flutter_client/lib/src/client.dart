import 'dart:convert';
import 'package:http/http.dart' as http;
import 'models.dart';

/// HTTP client for the Feature Flag & Remote Config REST API.
///
/// ```dart
/// final client = FeatureFlagClient(
///   baseUrl: 'http://localhost:8000/api/v1',
///   userId: 'user-abc',   // used for flag evaluation
/// );
///
/// // Check if a flag is on for the current user
/// final on = await client.evaluate('dark_mode');
///
/// // Get a typed config value
/// final msg = await client.getConfigValue<String>('welcome_message');
/// ```
class FeatureFlagClient {
  final String baseUrl;

  /// Default user ID used in [evaluate] when none is supplied.
  final String? userId;

  final http.Client _http;

  FeatureFlagClient({
    required this.baseUrl,
    this.userId,
    http.Client? httpClient,
  }) : _http = httpClient ?? http.Client();

  // ---------------------------------------------------------------------------
  // Feature Flags
  // ---------------------------------------------------------------------------

  /// Returns all feature flags ordered by creation date.
  Future<List<FeatureFlag>> listFlags() async {
    final response = await _get('/flags/');
    final list = jsonDecode(response.body) as List<dynamic>;
    return list
        .map((e) => FeatureFlag.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Returns a single flag by its UUID.
  Future<FeatureFlag> getFlag(String id) async {
    final response = await _get('/flags/$id');
    return FeatureFlag.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  /// Returns a single flag by its string key.
  Future<FeatureFlag> getFlagByKey(String key) async {
    final response = await _get('/flags/key/$key');
    return FeatureFlag.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  /// Evaluates whether [flagKey] is active for [userId].
  ///
  /// This is the primary method to call inside your app at feature boundaries:
  /// ```dart
  /// if (await client.evaluate('new_checkout_flow', userId: currentUser.id)) {
  ///   showNewCheckout();
  /// } else {
  ///   showLegacyCheckout();
  /// }
  /// ```
  Future<bool> evaluate(String flagKey, {String? userId}) async {
    final uid = userId ?? this.userId;
    if (uid == null) throw ArgumentError('userId is required for evaluate()');
    final response = await _get('/flags/key/$flagKey/evaluate?user_id=${Uri.encodeQueryComponent(uid)}');
    final body = jsonDecode(response.body) as Map<String, dynamic>;
    return body['enabled'] as bool;
  }

  /// Flips the enabled state of the flag and returns the updated flag.
  Future<FeatureFlag> toggleFlag(String id) async {
    final response = await _post('/flags/$id/toggle');
    return FeatureFlag.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  // ---------------------------------------------------------------------------
  // Remote Configs
  // ---------------------------------------------------------------------------

  /// Returns all remote config entries ordered by creation date.
  Future<List<RemoteConfig>> listConfigs() async {
    final response = await _get('/configs/');
    final list = jsonDecode(response.body) as List<dynamic>;
    return list
        .map((e) => RemoteConfig.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Returns a config entry by its string key.
  Future<RemoteConfig> getConfigByKey(String key) async {
    final response = await _get('/configs/key/$key');
    return RemoteConfig.fromJson(jsonDecode(response.body) as Map<String, dynamic>);
  }

  /// Returns the parsed value of a config entry cast to [T].
  ///
  /// ```dart
  /// final attempts = await client.getConfigValue<int>('max_login_attempts');
  /// final message  = await client.getConfigValue<String>('welcome_message');
  /// ```
  Future<T> getConfigValue<T>(String key) async {
    final config = await getConfigByKey(key);
    return config.parsedValue as T;
  }

  // ---------------------------------------------------------------------------
  // Dispose
  // ---------------------------------------------------------------------------

  void dispose() => _http.close();

  // ---------------------------------------------------------------------------
  // Private helpers
  // ---------------------------------------------------------------------------

  Future<http.Response> _get(String path) async {
    final uri = Uri.parse('$baseUrl$path');
    final response = await _http.get(uri);
    _assertOk(response);
    return response;
  }

  Future<http.Response> _post(String path, {Object? body}) async {
    final uri = Uri.parse('$baseUrl$path');
    final response = await _http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: body != null ? jsonEncode(body) : null,
    );
    _assertOk(response);
    return response;
  }

  void _assertOk(http.Response response) {
    if (response.statusCode >= 400) {
      throw FeatureFlagException(
        statusCode: response.statusCode,
        message: response.body,
      );
    }
  }
}


class FeatureFlagException implements Exception {
  final int statusCode;
  final String message;
  const FeatureFlagException({required this.statusCode, required this.message});

  @override
  String toString() => 'FeatureFlagException($statusCode): $message';
}