class Category {
  final int id;
  final String name;
  final String? color;

  Category({required this.id, required this.name, this.color});

  factory Category.fromJson(Map<String, dynamic> json) {
    return Category(id: json['id'], name: json['name'], color: json['color']);
  }
}
