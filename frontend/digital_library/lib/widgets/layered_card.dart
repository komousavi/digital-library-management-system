import 'package:flutter/material.dart';
import '../constants/app_colors.dart';

class LayeredCard extends StatelessWidget {
  final Widget child;
  final bool isWide;
  final bool showBackingLayer;
  final EdgeInsetsGeometry padding;

  final Color backgroundColor;
  final Color borderColor;
  final Color backingColor;

  final double borderRadius;
  final double backingOffset;

  const LayeredCard({
    super.key,
    required this.child,
    required this.isWide,
    this.padding = const EdgeInsets.all(28),
    this.showBackingLayer = true,
    this.backgroundColor = AppColors.cardBackground,
    this.borderColor = AppColors.darkGreen,
    this.backingColor = AppColors.illustrationGreen,
    this.borderRadius = 16,
    this.backingOffset = 14,
  });

  @override
  Widget build(BuildContext context) {
    final mainCard = Container(
      padding: padding,
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(borderRadius),
        border: Border.all(
          color: borderColor,
          width: 1,
        ),
        boxShadow: isWide
            ? []
            : [
          BoxShadow(
            color: AppColors.green.withValues(alpha: 0.10),
            blurRadius: 25,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: child,
    );

    if (!isWide || !showBackingLayer) {
      return mainCard;
    }

    return Padding(
      padding: EdgeInsets.only(
        right: backingOffset,
        bottom: backingOffset,
      ),
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned.fill(
            child: Transform.translate(
              offset: Offset(backingOffset, backingOffset),
              child: Container(
                decoration: BoxDecoration(
                  color: backingColor,
                  borderRadius: BorderRadius.circular(borderRadius),
                  border: Border.all(
                    color: borderColor,
                    width: 1,
                  ),
                ),
              ),
            ),
          ),

          mainCard,
        ],
      ),
    );
  }
}