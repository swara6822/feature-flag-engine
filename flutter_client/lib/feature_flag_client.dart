/// Flutter/Dart client SDK for the self-hosted Feature Flag & Remote Config Engine.
///
/// ## Quick start
///
/// ```dart
/// import 'package:feature_flag_client/feature_flag_client.dart';
///
/// // 1. Create the HTTP client
/// final client = FeatureFlagClient(
///   baseUrl: 'http://localhost:8000/api/v1',
///   userId: 'user-abc',
/// );
///
/// // 2. Evaluate a flag for the current user
/// final showNewUI = await client.evaluate('new_checkout_flow');
///
/// // 3. Read a remote config value
/// final welcome = await client.getConfigValue<String>('welcome_message');
///
/// // 4. Subscribe to real-time updates
/// final listener = FeatureFlagListener(wsUrl: 'ws://localhost:8000/ws');
/// listener.connect();
/// listener.events.listen((event) {
///   if (event.isFeatureFlagEvent) refreshMyFlags();
/// });
/// ```
library feature_flag_client;

export 'src/models.dart';
export 'src/client.dart';
export 'src/websocket_listener.dart';