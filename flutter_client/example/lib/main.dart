/// Feature Flag Manager — Example Flutter App
///
/// Shows all flags and configs fetched from the backend.
/// Toggles update instantly via WebSocket — no manual refresh needed.
///
/// Before running:
///   1. Start the backend:  cd backend && uvicorn main:app --port 8000
///   2. Run this app:       flutter run
///
/// Android emulator note:
///   Replace 'localhost' with '10.0.2.2' in the URLs below.

import 'package:flutter/material.dart';
import 'package:feature_flag_client/feature_flag_client.dart';

// ---------------------------------------------------------------------------
// Configuration — change these to match your backend
// ---------------------------------------------------------------------------
const String _baseUrl = 'http://localhost:8000/api/v1';
const String _wsUrl   = 'ws://localhost:8000/ws';
const String _userId  = 'demo-user-001';   // used for flag evaluation


void main() {
  runApp(const FeatureFlagExampleApp());
}


class FeatureFlagExampleApp extends StatelessWidget {
  const FeatureFlagExampleApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Feature Flag Manager',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: Colors.deepPurple,
        useMaterial3: true,
      ),
      home: const FlagDashboard(),
    );
  }
}


// ---------------------------------------------------------------------------
// Dashboard screen
// ---------------------------------------------------------------------------

class FlagDashboard extends StatefulWidget {
  const FlagDashboard({super.key});

  @override
  State<FlagDashboard> createState() => _FlagDashboardState();
}

class _FlagDashboardState extends State<FlagDashboard> {
  late final FeatureFlagClient _client;
  late final FeatureFlagListener _listener;

  List<FeatureFlag> _flags   = [];
  List<RemoteConfig> _configs = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _client   = FeatureFlagClient(baseUrl: _baseUrl, userId: _userId);
    _listener = FeatureFlagListener(wsUrl: _wsUrl);

    // Connect WebSocket and refresh tables on every server-side mutation
    _listener.connect();
    _listener.events.listen((event) {
      if (event.isFeatureFlagEvent || event.isRemoteConfigEvent) {
        _refresh();
      }
    });

    _refresh();
  }

  @override
  void dispose() {
    _listener.dispose();
    _client.dispose();
    super.dispose();
  }

  Future<void> _refresh() async {
    if (!mounted) return;
    setState(() { _loading = true; _error = null; });
    try {
      final flags   = await _client.listFlags();
      final configs = await _client.listConfigs();
      if (!mounted) return;
      setState(() {
        _flags   = flags;
        _configs = configs;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() { _loading = false; _error = e.toString(); });
    }
  }

  Future<void> _toggle(FeatureFlag flag) async {
    try {
      await _client.toggleFlag(flag.id);
      // WebSocket broadcast will call _refresh() automatically
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Toggle failed: $e'), backgroundColor: Colors.red),
      );
    }
  }

  // ---------------------------------------------------------------------------
  // Build
  // ---------------------------------------------------------------------------

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('🚀 Feature Flag Manager'),
          bottom: const TabBar(
            tabs: [
              Tab(icon: Icon(Icons.flag),    text: 'Feature Flags'),
              Tab(icon: Icon(Icons.settings), text: 'Remote Configs'),
            ],
          ),
          actions: [
            IconButton(
              icon: const Icon(Icons.refresh),
              tooltip: 'Refresh',
              onPressed: _refresh,
            ),
          ],
        ),
        body: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error != null
                ? _buildError()
                : TabBarView(
                    children: [
                      _buildFlagsTab(),
                      _buildConfigsTab(),
                    ],
                  ),
      ),
    );
  }

  Widget _buildError() => Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.error_outline, size: 48, color: Colors.red),
            const SizedBox(height: 12),
            Text('Could not reach backend', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 4),
            Text(_error!, style: Theme.of(context).textTheme.bodySmall),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: _refresh,
              icon: const Icon(Icons.refresh),
              label: const Text('Retry'),
            ),
          ],
        ),
      );

  // ------------------------------------------------------------------
  // Flags tab
  // ------------------------------------------------------------------

  Widget _buildFlagsTab() {
    if (_flags.isEmpty) {
      return const Center(
        child: Text(
          'No flags yet.\nCreate one via the REST API or TUI.',
          textAlign: TextAlign.center,
        ),
      );
    }
    return ListView.builder(
      padding: const EdgeInsets.all(12),
      itemCount: _flags.length,
      itemBuilder: (context, index) => _FlagCard(
        flag: _flags[index],
        onToggle: () => _toggle(_flags[index]),
      ),
    );
  }

  // ------------------------------------------------------------------
  // Configs tab
  // ------------------------------------------------------------------

  Widget _buildConfigsTab() {
    if (_configs.isEmpty) {
      return const Center(
        child: Text(
          'No configs yet.\nCreate one via the REST API.',
          textAlign: TextAlign.center,
        ),
      );
    }
    return ListView.builder(
      padding: const EdgeInsets.all(12),
      itemCount: _configs.length,
      itemBuilder: (context, index) => _ConfigCard(config: _configs[index]),
    );
  }
}


// ---------------------------------------------------------------------------
// Reusable card widgets
// ---------------------------------------------------------------------------

class _FlagCard extends StatelessWidget {
  const _FlagCard({required this.flag, required this.onToggle});

  final FeatureFlag flag;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: Icon(
          flag.enabled ? Icons.toggle_on_rounded : Icons.toggle_off_rounded,
          color: flag.enabled ? Colors.green : Colors.red,
          size: 44,
        ),
        title: Text(flag.key, style: const TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (flag.description.isNotEmpty)
              Text(flag.description),
            const SizedBox(height: 2),
            Row(
              children: [
                _Chip(
                  label: 'Rollout: ${flag.rolloutPercentage}%',
                  color: Colors.blue.shade100,
                ),
                const SizedBox(width: 6),
                _Chip(
                  label: flag.segmentLabel,
                  color: Colors.purple.shade100,
                ),
              ],
            ),
          ],
        ),
        trailing: Switch.adaptive(
          value: flag.enabled,
          onChanged: (_) => onToggle(),
          activeColor: Colors.green,
        ),
        isThreeLine: true,
      ),
    );
  }
}

class _ConfigCard extends StatelessWidget {
  const _ConfigCard({required this.config});

  final RemoteConfig config;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: const Icon(Icons.data_object, color: Colors.deepPurple, size: 36),
        title: Text(config.key, style: const TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Text('"${config.value}"'),
        trailing: _Chip(
          label: config.valueType,
          color: Colors.deepPurple.shade100,
        ),
      ),
    );
  }
}

class _Chip extends StatelessWidget {
  const _Chip({required this.label, required this.color});

  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(label, style: const TextStyle(fontSize: 11)),
    );
  }
}