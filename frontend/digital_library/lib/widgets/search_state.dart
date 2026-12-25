import 'package:flutter/material.dart';
import '../models/resource.dart';

class SearchState {
  static final TextEditingController controller =
  TextEditingController();

  static List<Resource> results = [];
  static bool isSearching = false;
  static String error = '';
  static String scope = 'books';
  static int resultCount = 0;
}