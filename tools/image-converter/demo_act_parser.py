#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
演示ACT解析器修复效果
"""

import struct
import matplotlib
matplotlib.use('Agg')  # 非交互式后端
import matplotlib.pyplot as plt
import numpy as np

def parse_and_display_act(file_path):
    """解析并显示ACT文件"""
    
    # 读取文件
    with open(file_path, 'rb') as f:
        data = f.read()
    
    print("="*70)
    print("ACT文件解析器演示")
    print("="*70)
    print()
    
    # 解析颜色数（大端序）
    color_count = struct.unpack('>H', data[-4:][:2])[0]
    trans_index = struct.unpack('>H', data[-4:][2:])[0]
    
    print(f"文件: {file_path}")
    print(f"颜色数: {color_count}")
    print(f"透明色: {'无' if trans_index == 0xFFFF else trans_index}")
    print()
    
    # 读取颜色
    colors = []
    for i in range(color_count):
        r = data[i*3]
        g = data[i*3+1]
        b = data[i*3+2]
        colors.append((r, g, b))
    
    # 显示颜色
    print("Color Palette:")
    print("-"*70)
    color_names = ['Black', 'White', 'Yellow', 'Red', 'Blue', 'Green']
    for i, (r, g, b) in enumerate(colors):
        name = color_names[i] if i < len(color_names) else ''
        print(f"  Color {i:2d}: RGB({r:3d}, {g:3d}, {b:3d}) {name}")
    print("-"*70)
    
    # 生成颜色图表
    generate_color_chart(colors)
    
    print()
    print("✅ 解析完成！图表已保存为 act_colors.png")
    print("="*70)

def generate_color_chart(colors):
    """生成颜色图表"""
    
    # 计算布局：每行6个颜色
    colors_per_row = 6
    num_rows = (len(colors) + colors_per_row - 1) // colors_per_row
    
    # 创建颜色块矩阵
    block_size = 80  # 每个颜色块的大小
    color_blocks = np.zeros((num_rows * block_size, colors_per_row * block_size, 3), dtype=np.uint8)
    
    for idx, (r, g, b) in enumerate(colors):
        row = idx // colors_per_row
        col = idx % colors_per_row
        
        start_y = row * block_size
        end_y = start_y + block_size
        start_x = col * block_size
        end_x = start_x + block_size
        
        color_blocks[start_y:end_y, start_x:end_x] = [r, g, b]
    
    # 绘图
    fig_width = colors_per_row * 2.5
    fig_height = max(num_rows * 2, 3)
    
    plt.figure(figsize=(fig_width, fig_height))
    plt.imshow(color_blocks)
    plt.axis('off')
    
    # 添加标签
    for idx, (r, g, b) in enumerate(colors):
        row = idx // colors_per_row
        col = idx % colors_per_row
        
        text_x = col * block_size + block_size/2
        text_y = row * block_size + block_size/2
        
        text_color = 'white' if (r + g + b) < 384 else 'black'
        label = f'{idx}\n({r},{g},{b})'
        
        plt.text(text_x, text_y, label,
                 ha='center', va='center',
                 color=text_color, fontsize=12, weight='bold')

    # Add color names at the bottom of each block
    for idx, (r, g, b) in enumerate(colors):
        row = idx // colors_per_row
        col = idx % colors_per_row

        text_x = col * block_size + block_size/2
        text_y = row * block_size + block_size + 15

        color_names = ['Black', 'White', 'Yellow', 'Red', 'Blue', 'Green']
        name = color_names[idx] if idx < len(color_names) else f'Color {idx}'

        plt.text(text_x, text_y, name,
                 ha='center', va='center',
                 color='black', fontsize=10)
    
    plt.title('6-color.act Palette', fontsize=16, pad=20)
    plt.tight_layout()
    plt.savefig('act_colors.png', dpi=150, bbox_inches='tight')
    plt.close()

if __name__ == '__main__':
    parse_and_display_act('E-PAPER-ACT/6-color.act')
