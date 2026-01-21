#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片预处理程序
将任意尺寸图片转换为400x600规格的JPG图片
"""

import sys
import os
from PIL import Image
import argparse

# 目标尺寸
TARGET_WIDTH = 400
TARGET_HEIGHT = 600

def prepare_image(input_path, output_path=None, rotation=0):
    """
    将图片预处理为400x600规格

    Args:
        input_path: 输入图片路径
        output_path: 输出图片路径（可选）
        rotation: 旋转角度（0/90/180/270），默认0

    Returns:
        tuple: (output_path, original_size, final_size)
    """

    # 确定输出文件名
    if output_path is None:
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = f"{base_name}_400x600.jpg"

    # 打开图片
    print(f"正在打开图片: {input_path}")
    image = Image.open(input_path)

    original_width, original_height = image.size
    print(f"原始尺寸: {original_width}x{original_height}")

    # 应用旋转
    if rotation != 0:
        print(f"按指定角度旋转: {rotation}度")
        # expand=True确保旋转后完整显示图片
        image = image.rotate(-rotation, expand=True)  # 负号表示顺时针旋转
        rotated_width, rotated_height = image.size
        print(f"旋转后尺寸: {rotated_width}x{rotated_height}")

    # 计算缩放比例
    current_width, current_height = image.size
    scale = min(TARGET_WIDTH / current_width, TARGET_HEIGHT / current_height)

    # 计算缩放后的尺寸
    new_width = int(current_width * scale)
    new_height = int(current_height * scale)

    print(f"缩放比例: {scale:.3f}")
    print(f"缩放后尺寸: {new_width}x{new_height}")

    # 等比缩放
    image = image.resize((new_width, new_height), Image.LANCZOS)
    print(f"等比缩放完成")

    # 如果缩放后尺寸小于目标尺寸，需要填充
    if new_width < TARGET_WIDTH or new_height < TARGET_HEIGHT:
        print(f"检测到缩放后尺寸小于目标，创建画布填充")
        # 创建400x600画布
        canvas = Image.new('RGB', (TARGET_WIDTH, TARGET_HEIGHT), color='white')

        # 计算居中位置
        paste_x = (TARGET_WIDTH - new_width) // 2
        paste_y = (TARGET_HEIGHT - new_height) // 2

        print(f"居中粘贴到画布: 偏移({paste_x}, {paste_y})")

        # 粘贴图片到画布中心
        canvas.paste(image, (paste_x, paste_y))
        image = canvas

        final_width, final_height = TARGET_WIDTH, TARGET_HEIGHT
    else:
        final_width, final_height = new_width, new_height

    # 转换为RGB模式（确保是JPG兼容格式）
    if image.mode != 'RGB':
        print(f"转换图片模式: {image.mode} -> RGB")
        image = image.convert('RGB')

    # 保存图片
    print(f"保存图片到: {output_path}")
    image.save(output_path, format='JPEG', quality=95)

    print(f"✅ 预处理完成!")
    print(f"最终尺寸: {final_width}x{final_height}")
    print(f"输出文件: {output_path}")

    return output_path, (original_width, original_height), (final_width, final_height)

def main():
    parser = argparse.ArgumentParser(
        description='图片预处理程序 - 转换为400x600规格JPG',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s -i input.jpg                    # 转换为400x600.jpg
  %(prog)s -i input.png -o output.jpg -r 90 # 指定输出文件名并旋转90度

说明:
  - 输出格式：JPG，质量95
  - 支持任意尺寸输入
  - 等比缩放保持宽高比
  - 小图片自动填充白色背景
        """
    )

    parser.add_argument('-i', '--input', required=True, help='输入图片文件路径')
    parser.add_argument('-o', '--output', default=None,
                      help='输出JPG文件路径（默认：input_400x600.jpg）')
    parser.add_argument('-r', '--rotation', type=int, default=0,
                      choices=[0, 90, 180, 270],
                      help='旋转角度（0/90/180/270，默认0）')

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.input):
        print(f"错误：输入文件 '{args.input}' 不存在")
        sys.exit(1)

    try:
        # 执行预处理
        output_path, original_size, final_size = prepare_image(
            args.input,
            args.output,
            args.rotation
        )

        print(f"\n📊 转换总结:")
        print(f"  原始尺寸: {original_size[0]}x{original_size[1]}")
        print(f"  旋转角度: {args.rotation}度")
        print(f"  最终尺寸: {final_size[0]}x{final_size[1]}")
        print(f"  输出文件: {output_path}")

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()