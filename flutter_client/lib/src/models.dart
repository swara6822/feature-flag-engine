/// Domain models that mirror the FastAPI response schemas.

class FeatureFlag {
  final String id;
  final String key;
  final String description;
  final bool enabled;
  final int rolloutPercentage;
  final List<String> targetSegments;
  final DateTime createdAt;
  final DateTime updatedAt;

  const FeatureFlag({
    required this.id,
    required this.key,
    required this.description,
    required this.enabled,
    required this.rolloutPercentage,
    required this.targetSegments,
    required this.createdAt,
    required this.updatedAt,
  });

  factory FeatureFlag.fromJson(Map<String, dynamic> json) => FeatureFlag(
        id: json['id'] as String,
        key: json['key'] as String,
        description: json['description'] as String? ?? '',
        enabled: json['enabled'] as bool,
        rolloutPercentage: json['rollout_percentage'] as int,
        targetSegments:
            (json['target_segments'] as List<dynamic>).cast<String>(),
        createdAt: DateTime.parse(json['created_at'] as String),
        updatedAt: DateTime.parse(json['updated_at'] as String),
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'key': key,
        'description': description,
        'enabled': enabled,
        'rollout_percentage': rolloutPercentage,
        'target_segments': targetSegments,
        'created_at': createdAt.toIso8601String(),
        'updated_at': updatedAt.toIso8601String(),
      };

  /// Convenience: human-readable segment label for display.
  String get segmentLabel =>
      targetSegments.isEmpty ? 'Everyone' : targetSegments.join(', ');

  @override
  String toString() =>
      'FeatureFlag(key: $key, enabled: $enabled, rollout: $rolloutPercentage%)';
}


class RemoteConfig {
  final String id;
  final String key;
  final String value;

  /// 'string' | 'integer' | 'float' | 'boolean' | 'json'
  final String valueType;
  final DateTime createdAt;
  final DateTime updatedAt;

  const RemoteConfig({
    required this.id,
    required this.key,
    required this.value,
    required this.valueType,
    required this.createdAt,
    required this.updatedAt,
  });

  factory RemoteConfig.fromJson(Map<String, dynamic> json) => RemoteConfig(
        id: json['id'] as String,
        key: json['key'] as String,
        value: json['value'] as String,
        valueType: json['value_type'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
        updatedAt: DateTime.parse(json['updated_at'] as String),
      );

  /// Parse the raw string value into the correct Dart type.
  dynamic get parsedValue {
    switch (valueType) {
      case 'integer':
        return int.parse(value);
      case 'float':
        return double.parse(value);
      case 'boolean':
        return value.toLowerCase() == 'true';
      default:
        return value; // 'string' and 'json' returned as-is
    }
  }

  @override
  String toString() => 'RemoteConfig(key: $key, value: $value, type: $valueType)';
}


/// Payload received over the WebSocket on every server-side mutation.
class FlagEvent {
  /// e.g. 'TOGGLE', 'CREATE', 'UPDATE', 'DELETE'
  final String event;

  /// e.g. 'feature_flag', 'remote_config', 'segment'
  final String entityType;

  /// The serialised entity (empty map for DELETE events).
  final Map<String, dynamic> data;

  const FlagEvent({
    required this.event,
    required this.entityType,
    required this.data,
  });

  factory FlagEvent.fromJson(Map<String, dynamic> json) => FlagEvent(
        event: json['event'] as String,
        entityType: json['entity_type'] as String? ?? '',
        data: (json['data'] as Map<String, dynamic>?) ?? {},
      );

  bool get isFeatureFlagEvent => entityType == 'feature_flag';
  bool get isRemoteConfigEvent => entityType == 'remote_config';
}