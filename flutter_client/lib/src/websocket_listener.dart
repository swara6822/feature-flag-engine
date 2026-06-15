import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'models.dart';

/// Connects to the backend WebSocket and emits a [FlagEvent] every time
/// a flag, config, or segment is mutated on the server.
///
/// ```dart
/// final listener = FeatureFlagListener(wsUrl: 'ws://localhost:8000/ws');
/// listener.connect();
///
/// listener.events.listen((event) {
///   if (event.isFeatureFlagEvent) refreshFlags();
///   if (event.isRemoteConfigEvent) refreshConfigs();
/// });
///
/// // Always disconnect when done (e.g. in dispose())
/// listener.disconnect();
/// ```
class FeatureFlagListener {
  final String wsUrl;

  /// How long to wait before reconnecting after a dropped connection.
  final Duration reconnectDelay;

  final StreamController<FlagEvent> _controller =
      StreamController<FlagEvent>.broadcast();

  bool _shouldConnect = false;
  WebSocketChannel? _channel;

  FeatureFlagListener({
    required this.wsUrl,
    this.reconnectDelay = const Duration(seconds: 3),
  });

  /// Broadcasts every server-side mutation as a [FlagEvent].
  Stream<FlagEvent> get events => _controller.stream;

  /// Opens the WebSocket and starts listening. Reconnects automatically
  /// if the connection drops.
  void connect() {
    if (_shouldConnect) return; // already running
    _shouldConnect = true;
    _loop();
  }

  /// Closes the WebSocket and stops all reconnect attempts.
  void disconnect() {
    _shouldConnect = false;
    _channel?.sink.close();
    _channel = null;
  }

  /// Releases resources. Call this when the listener is no longer needed.
  void dispose() {
    disconnect();
    _controller.close();
  }

  // ---------------------------------------------------------------------------
  // Internal
  // ---------------------------------------------------------------------------

  Future<void> _loop() async {
    while (_shouldConnect) {
      try {
        final uri = Uri.parse(wsUrl);
        _channel = WebSocketChannel.connect(uri);

        // Wait until the handshake completes (throws if it fails)
        await _channel!.ready;

        await for (final raw in _channel!.stream) {
          if (!_shouldConnect) break;
          final json = jsonDecode(raw as String) as Map<String, dynamic>;
          final event = FlagEvent.fromJson(json);

          // Skip the connection-ack message
          if (event.event == 'CONNECTED') continue;

          _controller.add(event);
        }
      } catch (_) {
        // Connection failed or dropped — fall through to reconnect delay
      }

      if (_shouldConnect) {
        await Future.delayed(reconnectDelay);
      }
    }
  }
}