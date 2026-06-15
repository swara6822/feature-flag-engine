/// ShopNow — Mini E-Commerce Demo App
///
/// Demonstrates feature flags and remote configs in a real app context.
/// The admin controls everything from the Textual TUI — this app just reacts.
///
/// Two demo users show different experiences:
///   beta_user_001    → in beta_users segment → sees new checkout, may see AI recs
///   regular_user_001 → not in any segment    → sees old checkout, different rollout
///
/// Run backend first: cd backend && uvicorn main:app --port 8000
/// Then: flutter run -d chrome

import 'package:flutter/material.dart';
import 'package:feature_flag_client/feature_flag_client.dart';

const String _baseUrl = 'http://localhost:8000/api/v1';
const String _wsUrl   = 'ws://localhost:8000/ws';

const List<Map<String, String>> _demoUsers = [
  {'id': 'beta_user_001',    'label': '🧪 Beta User'},
  {'id': 'regular_user_001', 'label': '👤 Regular User'},
];

const List<Map<String, dynamic>> _allProducts = [
  {'name': 'Wireless Headphones', 'price': 2999, 'emoji': '🎧', 'rating': 4.5},
  {'name': 'Smart Watch',         'price': 4999, 'emoji': '⌚', 'rating': 4.3},
  {'name': 'Running Shoes',       'price': 1999, 'emoji': '👟', 'rating': 4.7},
  {'name': 'Backpack',            'price': 1499, 'emoji': '🎒', 'rating': 4.2},
  {'name': 'Sunglasses',          'price': 899,  'emoji': '🕶️',  'rating': 4.4},
  {'name': 'Water Bottle',        'price': 499,  'emoji': '🍶', 'rating': 4.6},
  {'name': 'Bluetooth Speaker',   'price': 1799, 'emoji': '🔊', 'rating': 4.1},
  {'name': 'Laptop Stand',        'price': 799,  'emoji': '💻', 'rating': 4.8},
];

const List<Map<String, dynamic>> _aiPicks = [
  {'name': 'ANC Earbuds',     'price': 3499, 'emoji': '🎵', 'rating': 4.9},
  {'name': 'Fitness Tracker', 'price': 2299, 'emoji': '💪', 'rating': 4.6},
  {'name': 'Desk Lamp',       'price': 699,  'emoji': '💡', 'rating': 4.7},
];

void main() => runApp(const ShopNowApp());

class ShopNowApp extends StatefulWidget {
  const ShopNowApp({super.key});
  @override
  State<ShopNowApp> createState() => _ShopNowAppState();
}

class _ShopNowAppState extends State<ShopNowApp> {
  bool   _darkMode          = false;
  bool   _newCheckout       = false;
  bool   _aiRecommendations = false;
  String _welcomeMessage    = 'Welcome to ShopNow!';
  int    _discountPct       = 0;
  int    _maxProducts       = 6;
  String _currentUserId     = _demoUsers[0]['id']!;
  bool   _loading           = true;
  bool   _wsConnected       = false;

  late final FeatureFlagClient   _client;
  late final FeatureFlagListener _listener;

  @override
  void initState() {
    super.initState();
    _client   = FeatureFlagClient(baseUrl: _baseUrl, userId: _currentUserId);
    _listener = FeatureFlagListener(wsUrl: _wsUrl);
    _listener.connect();
    _listener.events.listen((event) {
      if (event.event == 'CONNECTED') {
        if (mounted) setState(() => _wsConnected = true);
        return;
      }
      _refresh();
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
    try {
      final darkMode    = await _client.evaluate('dark_mode',          userId: _currentUserId);
      final newCheckout = await _client.evaluate('new_checkout_flow',  userId: _currentUserId);
      final aiRecs      = await _client.evaluate('ai_recommendations', userId: _currentUserId);

      String welcomeMsg = 'Welcome to ShopNow!';
      int    discount   = 0;
      int    maxProd    = 6;

      try { welcomeMsg = await _client.getConfigValue<String>('welcome_message');  } catch (_) {}
      try { discount   = await _client.getConfigValue<int>('discount_percentage'); } catch (_) {}
      try { maxProd    = await _client.getConfigValue<int>('max_products_shown');  } catch (_) {}

      if (!mounted) return;
      setState(() {
        _darkMode          = darkMode;
        _newCheckout       = newCheckout;
        _aiRecommendations = aiRecs;
        _welcomeMessage    = welcomeMsg;
        _discountPct       = discount;
        _maxProducts       = maxProd;
        _loading           = false;
        _wsConnected       = true;
      });
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _switchUser(String id) async {
    setState(() { _currentUserId = id; _loading = true; });
    await _refresh();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ShopNow',
      debugShowCheckedModeBanner: false,
      themeMode: _darkMode ? ThemeMode.dark : ThemeMode.light,
      theme:     ThemeData(colorSchemeSeed: Colors.deepPurple, useMaterial3: true),
      darkTheme: ThemeData(colorSchemeSeed: Colors.deepPurple, brightness: Brightness.dark, useMaterial3: true),
      home: _ShopHomePage(
        loading:          _loading,
        darkMode:         _darkMode,
        newCheckout:      _newCheckout,
        aiRecs:           _aiRecommendations,
        welcomeMessage:   _welcomeMessage,
        discountPct:      _discountPct,
        maxProducts:      _maxProducts,
        currentUserId:    _currentUserId,
        wsConnected:      _wsConnected,
        onUserSwitch:     _switchUser,
        onRefresh:        _refresh,
      ),
    );
  }
}

class _ShopHomePage extends StatelessWidget {
  const _ShopHomePage({
    required this.loading,
    required this.darkMode,
    required this.newCheckout,
    required this.aiRecs,
    required this.welcomeMessage,
    required this.discountPct,
    required this.maxProducts,
    required this.currentUserId,
    required this.wsConnected,
    required this.onUserSwitch,
    required this.onRefresh,
  });

  final bool   loading, darkMode, newCheckout, aiRecs, wsConnected;
  final String welcomeMessage, currentUserId;
  final int    discountPct, maxProducts;
  final Future<void> Function(String) onUserSwitch;
  final Future<void> Function()       onRefresh;

  @override
  Widget build(BuildContext context) {
    final products = _allProducts.take(maxProducts).toList();

    return Scaffold(
      appBar: AppBar(
        title: Row(children: [
          const Text('🛍️ ShopNow', style: TextStyle(fontWeight: FontWeight.bold)),
          const Spacer(),
          AnimatedSwitcher(
            duration: const Duration(milliseconds: 400),
            child: Icon(
              darkMode ? Icons.dark_mode : Icons.light_mode,
              key: ValueKey(darkMode),
              color: darkMode ? Colors.amber : Colors.orange,
            ),
          ),
        ]),
        actions: [IconButton(icon: const Icon(Icons.refresh), onPressed: onRefresh)],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(44),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            child: Row(children: [
              const Text('Viewing as:', style: TextStyle(fontSize: 12)),
              const SizedBox(width: 8),
              DropdownButton<String>(
                value: currentUserId,
                isDense: true,
                underline: const SizedBox(),
                items: _demoUsers.map((u) => DropdownMenuItem(
                  value: u['id'],
                  child: Text(u['label']!, style: const TextStyle(fontSize: 12)),
                )).toList(),
                onChanged: (id) { if (id != null) onUserSwitch(id); },
              ),
            ]),
          ),
        ),
      ),

      body: loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: onRefresh,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  // Welcome banner
                  _WelcomeBanner(message: welcomeMessage, discount: discountPct),
                  const SizedBox(height: 16),

                  // Flag status chips
                  Text('Active features for $currentUserId',
                      style: const TextStyle(fontSize: 11, color: Colors.grey)),
                  const SizedBox(height: 6),
                  Wrap(spacing: 8, runSpacing: 6, children: [
                    _FlagChip(label: 'Dark Mode',          active: darkMode),
                    _FlagChip(label: 'New Checkout',       active: newCheckout),
                    _FlagChip(label: 'AI Recommendations', active: aiRecs),
                  ]),
                  const SizedBox(height: 20),

                  // AI recommendations (flag-gated)
                  if (aiRecs) ...[
                    _SectionTitle(icon: '🤖', title: 'AI Picks For You', color: Colors.purple),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 160,
                      child: ListView.builder(
                        scrollDirection: Axis.horizontal,
                        itemCount: _aiPicks.length,
                        itemBuilder: (_, i) => _ProductCard(
                          product: _aiPicks[i], discount: discountPct, compact: true),
                      ),
                    ),
                    const SizedBox(height: 20),
                  ],

                  // Products grid
                  _SectionTitle(
                    icon: '🛒',
                    title: 'Products  (showing $maxProducts)',
                    color: Colors.deepPurple,
                  ),
                  const SizedBox(height: 8),
                  GridView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                      crossAxisCount: 2, mainAxisSpacing: 12,
                      crossAxisSpacing: 12, childAspectRatio: 0.85,
                    ),
                    itemCount: products.length,
                    itemBuilder: (_, i) => _ProductCard(
                      product: products[i], discount: discountPct),
                  ),
                  const SizedBox(height: 24),

                  // Checkout button (flag-gated)
                  _CheckoutButton(isNewFlow: newCheckout),
                  const SizedBox(height: 16),
                ],
              ),
            ),

      bottomNavigationBar: Container(
        height: 28,
        color: wsConnected ? Colors.green.shade700 : Colors.red.shade700,
        alignment: Alignment.center,
        child: Text(
          wsConnected
              ? '● Connected — changes from admin TUI appear instantly'
              : '● Disconnected — retrying...',
          style: const TextStyle(color: Colors.white, fontSize: 11),
        ),
      ),
    );
  }
}

class _WelcomeBanner extends StatelessWidget {
  const _WelcomeBanner({required this.message, required this.discount});
  final String message;
  final int    discount;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 500),
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [Colors.deepPurple.shade400, Colors.deepPurple.shade800],
        ),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(message, style: const TextStyle(
          color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold)),
        if (discount > 0) ...[
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            decoration: BoxDecoration(
              color: Colors.amber, borderRadius: BorderRadius.circular(20)),
            child: Text('🏷️ $discount% OFF today!',
              style: const TextStyle(
                color: Colors.black, fontWeight: FontWeight.bold, fontSize: 13)),
          ),
        ],
      ]),
    );
  }
}

class _FlagChip extends StatelessWidget {
  const _FlagChip({required this.label, required this.active});
  final String label;
  final bool   active;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 300),
      child: Chip(
        avatar: Icon(
          active ? Icons.check_circle : Icons.cancel,
          size: 16,
          color: active ? Colors.green : Colors.red,
        ),
        label: Text(label, style: const TextStyle(fontSize: 11)),
        backgroundColor: active
            ? Colors.green.withOpacity(0.15)
            : Colors.red.withOpacity(0.1),
        side: BorderSide(
          color: active ? Colors.green.shade300 : Colors.red.shade200),
        padding: const EdgeInsets.symmetric(horizontal: 4),
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle({required this.icon, required this.title, required this.color});
  final String icon, title;
  final Color  color;

  @override
  Widget build(BuildContext context) => Row(children: [
    Text(icon, style: const TextStyle(fontSize: 20)),
    const SizedBox(width: 8),
    Text(title, style: TextStyle(fontWeight: FontWeight.bold, color: color)),
  ]);
}

class _ProductCard extends StatelessWidget {
  const _ProductCard({required this.product, required this.discount, this.compact = false});
  final Map<String, dynamic> product;
  final int  discount;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final price      = product['price'] as int;
    final discounted = discount > 0 ? (price * (100 - discount) / 100).round() : price;

    return Card(
      elevation: 2,
      child: Padding(
        padding: const EdgeInsets.all(10),
        child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
          Text(product['emoji'] as String,
              style: TextStyle(fontSize: compact ? 28 : 36)),
          const SizedBox(height: 6),
          Text(product['name'] as String,
            textAlign: TextAlign.center,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: compact ? 11 : 13)),
          const SizedBox(height: 4),
          Text('⭐ ${product['rating']}',
              style: const TextStyle(fontSize: 11, color: Colors.orange)),
          const SizedBox(height: 4),
          if (discount > 0) ...[
            Text('₹$price', style: const TextStyle(
              fontSize: 11, decoration: TextDecoration.lineThrough, color: Colors.grey)),
            Text('₹$discounted', style: const TextStyle(
              fontWeight: FontWeight.bold, color: Colors.green, fontSize: 13)),
          ] else
            Text('₹$price', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
        ]),
      ),
    );
  }
}

class _CheckoutButton extends StatelessWidget {
  const _CheckoutButton({required this.isNewFlow});
  final bool isNewFlow;

  @override
  Widget build(BuildContext context) {
    if (isNewFlow) {
      return Column(children: [
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: Colors.green.shade50,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.green.shade200),
          ),
          child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            const Icon(Icons.new_releases, color: Colors.green, size: 14),
            const SizedBox(width: 6),
            Text('✨ New Checkout Experience (Beta)',
              style: TextStyle(color: Colors.green.shade700, fontSize: 12)),
          ]),
        ),
        const SizedBox(height: 8),
        SizedBox(
          width: double.infinity,
          child: FilledButton.icon(
            onPressed: () {},
            icon: const Icon(Icons.rocket_launch),
            label: const Text('Checkout with One Tap →'),
            style: FilledButton.styleFrom(
              backgroundColor: Colors.green,
              padding: const EdgeInsets.symmetric(vertical: 16)),
          ),
        ),
      ]);
    }

    return SizedBox(
      width: double.infinity,
      child: OutlinedButton.icon(
        onPressed: () {},
        icon: const Icon(Icons.shopping_cart_checkout),
        label: const Text('Proceed to Checkout'),
        style: OutlinedButton.styleFrom(
          padding: const EdgeInsets.symmetric(vertical: 16)),
      ),
    );
  }
}