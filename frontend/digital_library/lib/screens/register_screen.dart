import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'login_screen.dart';
import '../widgets/app_header.dart';


class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();

  final _firstNameController = TextEditingController();
  final _lastNameController = TextEditingController();
  final _usernameController = TextEditingController();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();

  bool _showPassword = false;
  bool _showConfirmPassword = false;

  final Color green = const Color(0xFF315C46);
  final Color cream = const Color(0xFFF8F6EF);

  @override
  void dispose() {
    _firstNameController.dispose();
    _lastNameController.dispose();
    _usernameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    super.dispose();
  }

  String? _requiredValidator(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'این فیلد الزامی است';
    }
    return null;
  }

  Widget _buildField({
    required String label,
    required TextEditingController controller,
    required String hint,
    bool isPassword = false,
    bool isEmail = false,
    bool isRequired = true,
    bool obscureText = false,
    VoidCallback? onVisibilityPressed,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: Color(0xFF333333),
          ),
        ),
        const SizedBox(height: 8),
        TextFormField(
          controller: controller,
          obscureText: obscureText,
          textAlign: TextAlign.right,
          keyboardType: isEmail
              ? TextInputType.emailAddress
              : TextInputType.text,
          validator: (value) {
            if (isRequired) {
              final error = _requiredValidator(value);
              if (error != null) return error;
            }

            if (isEmail &&
                value != null &&
                value.isNotEmpty &&
                !RegExp(r'^[^@]+@[^@]+\.[^@]+$').hasMatch(value)) {
              return 'ایمیل معتبر وارد کنید';
            }

            return null;
          },
          decoration: InputDecoration(
            hintText: hint,
            hintStyle: const TextStyle(color: Colors.grey, fontSize: 13),
            filled: true,
            fillColor: Colors.white,
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 14,
              vertical: 15,
            ),
            suffixIcon: isPassword
                ? IconButton(
                    onPressed: onVisibilityPressed,
                    icon: Icon(
                      obscureText
                          ? Icons.visibility_off_outlined
                          : Icons.visibility_outlined,
                      color: Colors.grey,
                      size: 20,
                    ),
                  )
                : null,
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(9),
              borderSide: const BorderSide(color: Color(0xFFE0E0E0)),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(9),
              borderSide: const BorderSide(color: Color(0xFFE0E0E0)),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(9),
              borderSide: BorderSide(color: green, width: 1.5),
            ),
            errorBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(9),
              borderSide: const BorderSide(color: Colors.red),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildForm() {
    return Form(
      key: _formKey,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Align(
            alignment: Alignment.centerRight,
            child: Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(
                color: const Color(0xFFE9EEDC),
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Icon(
                Icons.menu_book_rounded,
                color: Color(0xFF234B36),
                size: 25,
              ),
            ),
          ),

          const SizedBox(height: 18),
          Text(
            'ایجاد حساب کاربری',
            textAlign: TextAlign.right,
            style: TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.bold,
              color: green,
            ),
          ),
          const SizedBox(height: 28),
          Row(
            children: [
              Expanded(
                child: _buildField(
                  label: 'نام',
                  controller: _firstNameController,
                  hint: 'نام خود را وارد کنید',
                  isRequired: false,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _buildField(
                  label: 'نام خانوادگی',
                  controller: _lastNameController,
                  hint: 'نام خانوادگی خود را وارد کنید',
                  isRequired: false,
                ),
              ),
            ],
          ),

          const SizedBox(height: 18),

          _buildField(
            label: 'نام کاربری',
            controller: _usernameController,
            hint: 'نام کاربری خود را وارد کنید',
          ),

          const SizedBox(height: 18),

          _buildField(
            label: 'آدرس ایمیل',
            controller: _emailController,
            hint: 'example@email.com',
            isEmail: true,
          ),

          const SizedBox(height: 18),

          _buildField(
            label: 'رمز عبور',
            controller: _passwordController,
            hint: 'رمز عبور خود را وارد کنید',
            isPassword: true,
            obscureText: !_showPassword,
            onVisibilityPressed: () {
              setState(() {
                _showPassword = !_showPassword;
              });
            },
          ),

          const SizedBox(height: 18),

          _buildField(
            label: 'تکرار رمز عبور',
            controller: _confirmPasswordController,
            hint: 'رمز عبور خود را مجدداً وارد کنید',
            isPassword: true,
            obscureText: !_showConfirmPassword,
            onVisibilityPressed: () {
              setState(() {
                _showConfirmPassword = !_showConfirmPassword;
              });
            },
          ),

          const SizedBox(height: 28),

          SizedBox(
            height: 52,
            child: ElevatedButton(
              onPressed: () {
                if (_formKey.currentState!.validate()) {
                  if (_passwordController.text !=
                      _confirmPasswordController.text) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(
                        content: Text('رمزهای عبور با یکدیگر مطابقت ندارند'),
                      ),
                    );
                    return;
                  }

                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text('فرم ثبت‌نام با موفقیت اعتبارسنجی شد'),
                    ),
                  );
                }
              },
              style: ElevatedButton.styleFrom(
                backgroundColor: green,
                foregroundColor: Colors.white,
                elevation: 0,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(9),
                ),
              ),
              child: const Text(
                'ایجاد حساب کاربری',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
              ),
            ),
          ),

          const SizedBox(height: 20),

          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                'حساب کابری دارید؟',
                style: TextStyle(color: Colors.grey[700]),
              ),
              TextButton(
                onPressed: () {
                  Navigator.pushReplacement(
                    context,
                    MaterialPageRoute(
                      builder: (context) => const LoginScreen(),
                    ),
                  );
                },
                child: Text(
                  'ورود',
                  style: TextStyle(color: green, fontWeight: FontWeight.bold),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildIllustration() {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        SvgPicture.asset(
          'assets/images/library_illustration.svg',
          height: 400,
          fit: BoxFit.contain,
        ),
        const SizedBox(height: 25),
        Text(
          'فصل تازه‌ای با حضور شما آغاز می‌شود',
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 23,
            fontWeight: FontWeight.bold,
            color: green,
          ),
        ),
        const SizedBox(height: 12),
        const Text(
          'به دنیای کتاب‌ها خوش آمدید؛\nاینجا هر صفحه، شروع یک ماجراجویی تازه است.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 15, height: 1.9, color: Color(0xFF666666)),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: cream,
        body: LayoutBuilder(
          builder: (context, constraints) {
            final isWide = constraints.maxWidth >= 850;

            return SingleChildScrollView(
              child: Column(
                children: [
                  AppHeader(isWide: isWide),
                  Container(
                    width: double.infinity,
                    constraints: const BoxConstraints(maxWidth: 1150),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 30,
                      vertical: 55,
                    ),
                    child: isWide
                        ? Row(
                            crossAxisAlignment: CrossAxisAlignment.center,
                            children: [
                              Expanded(
                                flex: 45,
                                child: Padding(
                                  padding: const EdgeInsets.only(
                                    right: 14,
                                    bottom: 14,
                                  ),
                                  child: Stack(
                                    clipBehavior: Clip.none,
                                    children: [
                                      // Green background layer
                                      Positioned.fill(
                                        child: Transform.translate(
                                          offset: const Offset(14, 14),
                                          child: Container(
                                            decoration: BoxDecoration(
                                              color: const Color(0xFFB6C79E),
                                              borderRadius:
                                                  BorderRadius.circular(16),
                                              border: Border.all(
                                                color: const Color(0xFF234B36),
                                                width: 1,
                                              ),
                                            ),
                                          ),
                                        ),
                                      ),

                                      // White form card
                                      Container(
                                        padding: const EdgeInsets.all(28),
                                        decoration: BoxDecoration(
                                          color: const Color(0xFFFFFDF8),
                                          borderRadius: BorderRadius.circular(
                                            16,
                                          ),
                                          border: Border.all(
                                            color: const Color(0xFF234B36),
                                            width: 1,
                                          ),
                                        ),
                                        child: _buildForm(),
                                      ),
                                    ],
                                  ),
                                ),
                              ),

                              const SizedBox(width: 105),

                              Expanded(flex: 55, child: _buildIllustration()),
                            ],
                          )
                        : Column(
                            children: [
                              Container(
                                padding: const EdgeInsets.all(25),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(20),
                                  border: Border.all(
                                    color: green.withValues(alpha: 0.25),
                                  ),
                                  boxShadow: [
                                    BoxShadow(
                                      color: green.withValues(alpha: 0.10),
                                      blurRadius: 25,
                                      offset: const Offset(0, 8),
                                    ),
                                  ],
                                ),
                                child: _buildForm(),
                              ),

                              const SizedBox(height: 50),

                              _buildIllustration(),
                            ],
                          ),
                  ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}
