#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建400x600测试图像
专为墨水屏屏幕尺寸设计
"""

from PIL import Image, ImageDraw

def create_400x600_test_image():
    """创建一个400x600的测试图像"""

    width, height = 400, 600
    image = Image.new('RGB', (width, height), color='black')
    draw = ImageDraw.Draw(image)

    # 绘制彩色条纹
    colors = [
        (255, 0, 0),      # 红色
        (255, 255, 0),    # 黄色
        (0, 255, 0),      # 绿色
        (0, 0, 255),      # 蓝色
        (255, 0, 255),    # 紫色
        (0, 255, 255),    # 青色
    ]

    stripe_height = height // len(colors)
    for i, color in enumerate(colors):
        y_start = i * stripe_height
        y_end = y_start + stripe_height
        draw.rectangle([(0, y_start), (width, y_end)], fill=color)

    # 添加一些图形
    draw.rectangle([(50, 50), (150, 200)], fill=(255, 255, 255))
    draw.ellipse([(200, 250), (350, 450)], fill=(255, 255, 255))

    # 保存图像
    output_path = 'test_400x600.png'
    image.save(output_path)
    print(f"400x600测试图像已创建: {output_path}")
    return output_path

if __name__ == '__main__':
    create_400x600_test_image()
