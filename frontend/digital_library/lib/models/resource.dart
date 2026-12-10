class Resource {
  final int id;
  final String title;
  final String authors;
  final String? category;
  final String language;

  Resource({
    required this.id,
    required this.title,
    required this.authors,
    this.category,
    required this.language,
  });

  factory Resource.fromJson(Map<String, dynamic> json) {
    return Resource(
      id: json['id'],
      title: json['title'],
      authors: json['authors'] ?? '',
      category: json['category'],
      language: json['language'] ?? '',
    );
  }
}