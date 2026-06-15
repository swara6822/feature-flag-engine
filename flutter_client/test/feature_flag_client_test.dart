import 'package:flutter_test/flutter_test.dart';
import 'package:feature_flag_client/feature_flag_client.dart';

void main() {
  // ---------------------------------------------------------------------------
  // FeatureFlag model
  // ---------------------------------------------------------------------------
  group('FeatureFlag', () {
    final sampleJson = {
      'id': 'bc1656ca-1951-44b7-8e04-563077f849bc',
      'key': 'dark_mode',
      'description': 'Dark mode beta',
      'enabled': true,
      'rollout_percentage': 50,
      'target_segments': ['beta_users', 'internal_qa'],
      'created_at': '2026-06-14T05:23:49.278490',
      'updated_at': '2026-06-14T05:41:20.900353',
    };

    test('fromJson parses all fields correctly', () {
      final flag = FeatureFlag.fromJson(sampleJson);

      expect(flag.id,                 equals('bc1656ca-1951-44b7-8e04-563077f849bc'));
      expect(flag.key,                equals('dark_mode'));
      expect(flag.description,        equals('Dark mode beta'));
      expect(flag.enabled,            isTrue);
      expect(flag.rolloutPercentage,  equals(50));
      expect(flag.targetSegments,     containsAll(['beta_users', 'internal_qa']));
    });

    test('segmentLabel returns joined segments when present', () {
      final flag = FeatureFlag.fromJson(sampleJson);
      expect(flag.segmentLabel, equals('beta_users, internal_qa'));
    });

    test('segmentLabel returns "Everyone" when segments are empty', () {
      final json = Map<String, dynamic>.from(sampleJson)
        ..['target_segments'] = <String>[];
      final flag = FeatureFlag.fromJson(json);
      expect(flag.segmentLabel, equals('Everyone'));
    });

    test('toJson round-trips correctly', () {
      final flag    = FeatureFlag.fromJson(sampleJson);
      final encoded = flag.toJson();
      final decoded = FeatureFlag.fromJson(encoded);
      expect(decoded.key,     equals(flag.key));
      expect(decoded.enabled, equals(flag.enabled));
    });
  });

  // ---------------------------------------------------------------------------
  // RemoteConfig model
  // ---------------------------------------------------------------------------
  group('RemoteConfig', () {
    test('parsedValue returns int for integer type', () {
      final config = RemoteConfig.fromJson({
        'id': 'abc',
        'key': 'max_login_attempts',
        'value': '5',
        'value_type': 'integer',
        'created_at': '2026-06-14T00:00:00',
        'updated_at': '2026-06-14T00:00:00',
      });
      expect(config.parsedValue, equals(5));
      expect(config.parsedValue, isA<int>());
    });

    test('parsedValue returns bool for boolean type', () {
      final config = RemoteConfig.fromJson({
        'id': 'abc',
        'key': 'feature_enabled',
        'value': 'true',
        'value_type': 'boolean',
        'created_at': '2026-06-14T00:00:00',
        'updated_at': '2026-06-14T00:00:00',
      });
      expect(config.parsedValue, isTrue);
    });

    test('parsedValue returns String for string type', () {
      final config = RemoteConfig.fromJson({
        'id': 'abc',
        'key': 'welcome_message',
        'value': 'Hello, World!',
        'value_type': 'string',
        'created_at': '2026-06-14T00:00:00',
        'updated_at': '2026-06-14T00:00:00',
      });
      expect(config.parsedValue, equals('Hello, World!'));
      expect(config.parsedValue, isA<String>());
    });
  });

  // ---------------------------------------------------------------------------
  // FlagEvent model
  // ---------------------------------------------------------------------------
  group('FlagEvent', () {
    test('isFeatureFlagEvent returns true for feature_flag entity', () {
      final event = FlagEvent.fromJson({
        'event': 'TOGGLE',
        'entity_type': 'feature_flag',
        'data': {'id': 'abc', 'enabled': true},
      });
      expect(event.isFeatureFlagEvent, isTrue);
      expect(event.isRemoteConfigEvent, isFalse);
    });

    test('isRemoteConfigEvent returns true for remote_config entity', () {
      final event = FlagEvent.fromJson({
        'event': 'UPDATE',
        'entity_type': 'remote_config',
        'data': {'id': 'abc', 'value': 'new'},
      });
      expect(event.isRemoteConfigEvent, isTrue);
      expect(event.isFeatureFlagEvent, isFalse);
    });
  });
}