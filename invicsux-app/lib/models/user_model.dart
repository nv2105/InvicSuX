/// User domain model.
class UserModel {
  final String id;
  final String name;
  final String email;
  String password; // plain-text for demo only
  final String role;
  final DateTime createdAt;

  UserModel({
    required this.id,
    required this.name,
    required this.email,
    required this.password,
    this.role = 'Staff',
    required this.createdAt,
  });

  UserModel copyWith({String? name, String? password, String? role}) =>
      UserModel(
        id:        id,
        name:      name      ?? this.name,
        email:     email,
        password:  password  ?? this.password,
        role:      role      ?? this.role,
        createdAt: createdAt,
      );
}
