#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EPD Socket Server - 电子纸网络测试服务端

用于 TuyaOpen e-Paper 示例项目的网络通信测试。
监听 18888 端口，接收客户端发送的命令并返回响应。

功能:
- 监听 TCP 连接
- 接收命令并返回响应
- 支持 "update" 命令返回下一张图片信息
- 支持扫描 bmp 图片目录并轮询
- 支持下载图片二进制数据
- 记录连接和通信日志

使用方法:
    python epd_socket_server.py [--host HOST] [--port PORT] [--image-dir DIR]

示例:
    python epd_socket_server.py                          # 使用默认配置
    python epd_socket_server.py --image-dir ./dist       # 指定图片目录
    python epd_socket_server.py --host 0.0.0.0 --port 8080

Copyright (c) 2025 Tuya Inc. All Rights Reserved.
"""

import socket
import argparse
import sys
import threading
import datetime
import json
import os
import struct
from typing import Optional, List

# 配置
DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 18888
DEFAULT_IMAGE_DIR = "./dist"
BUFFER_SIZE = 8192


def log_message(message: str, level: str = "INFO") -> None:
    """打印日志消息"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}")


def scan_bmp_images(image_dir: str) -> List[str]:
    """
    扫描目录下所有 bmp 图片并排序

    Args:
        image_dir: 图片目录路径

    Returns:
        排序后的 bmp 文件路径列表
    """
    if not os.path.isdir(image_dir):
        return []

    bmp_files = []
    for f in os.listdir(image_dir):
        if f.lower().endswith('.bmp'):
            full_path = os.path.join(image_dir, f)
            if os.path.isfile(full_path):
                bmp_files.append(full_path)

    # 按文件名排序（不包含路径）
    bmp_files.sort(key=lambda x: os.path.basename(x))
    return bmp_files


class EPDSocketServer:
    """EPD Socket 服务器类"""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, image_dir: str = DEFAULT_IMAGE_DIR):
        self.host = host
        self.port = port
        self.image_dir = image_dir
        self.image_list: List[str] = []
        self.current_index = 0
        self.lock = threading.Lock()
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.client_threads = []

    def load_images(self) -> int:
        """加载图片列表"""
        self.image_list = scan_bmp_images(self.image_dir)
        self.current_index = 0
        log_message(f"Loaded {len(self.image_list)} BMP images from {self.image_dir}")
        for i, img in enumerate(self.image_list):
            log_message(f"  [{i+1}] {os.path.basename(img)}")
        return len(self.image_list)

    def get_next_image(self) -> Optional[dict]:
        """获取下一张图片信息（循环）- 先返回当前图片再推进索引"""
        if not self.image_list:
            return None

        with self.lock:
            image_path = self.image_list[self.current_index]
            image_name = os.path.basename(image_path)
            image_size = os.path.getsize(image_path)

            # 获取文件修改时间
            mtime = os.path.getmtime(image_path)
            mtime_str = datetime.datetime.fromtimestamp(mtime).isoformat()

            result = {
                "index": self.current_index + 1,
                "total": len(self.image_list),
                "filename": image_name,
                "path": image_path,
                "size_bytes": image_size,
                "modified": mtime_str
            }

            # 先返回当前图片，然后推进索引
            self.current_index = (self.current_index + 1) % len(self.image_list)

            return result

    def get_current_image_path(self) -> Optional[str]:
        """获取当前图片路径（不推进索引）- current_index 是 1-based"""
        if not self.image_list:
            return None

        with self.lock:
            if self.current_index <= 0 or self.current_index > len(self.image_list):
                self.current_index = 1
            return self.image_list[self.current_index - 1]

    def get_current_image_info(self) -> Optional[dict]:
        """获取当前图片信息（不推进索引）- current_index 是 1-based"""
        if not self.image_list:
            return None

        with self.lock:
            if self.current_index <= 0 or self.current_index > len(self.image_list):
                self.current_index = 1

            image_path = self.image_list[self.current_index - 1]
            image_name = os.path.basename(image_path)
            image_size = os.path.getsize(image_path)

            mtime = os.path.getmtime(image_path)
            mtime_str = datetime.datetime.fromtimestamp(mtime).isoformat()

            return {
                "index": self.current_index,
                "total": len(self.image_list),
                "filename": image_name,
                "path": image_path,
                "size_bytes": image_size,
                "modified": mtime_str
            }

    def send_image_data(self, client_socket: socket.socket) -> bool:
        """
        发送当前图片的二进制数据

        发送格式: 4字节长度(大端) + 二进制数据

        Args:
            client_socket: 客户端 socket

        Returns:
            True 表示成功
        """
        image_path = self.get_current_image_path()
        if not image_path:
            error_msg = json.dumps({
                "status": "error",
                "message": "No images available"
            }, ensure_ascii=False)
            client_socket.sendall(error_msg.encode('utf-8'))
            return False

        try:
            # 读取文件二进制数据
            with open(image_path, 'rb') as f:
                data = f.read()

            # 发送：4字节长度 + 二进制数据
            header = struct.pack('>I', len(data))
            client_socket.sendall(header + data)

            log_message(f"Sent image data: {os.path.basename(image_path)} ({len(data)} bytes)")
            return True

        except Exception as e:
            log_message(f"Failed to send image: {e}", "ERROR")
            error_msg = json.dumps({
                "status": "error",
                "message": str(e)
            }, ensure_ascii=False)
            client_socket.sendall(error_msg.encode('utf-8'))
            return False

    def bmp_to_c_array(self, image_path: str) -> bytes:
        """
        将 BMP 图片转换为 6 色 C 数组二进制数据

        格式: 每像素 4 位，每字节存储 2 像素
        高 4 位 = 第一个像素，低 4 位 = 第二个像素
        6 色: 黑(0), 白(1), 黄(2), 红(3), 蓝(4), 绿(5)

        Args:
            image_path: BMP 图片路径

        Returns:
            转换后的二进制数据
        """
        from PIL import Image

        # 6 色调色板
        PALETTE_6COLOR = [
            (0, 0, 0),         # 黑色
            (255, 255, 255),   # 白色
            (255, 255, 0),     # 黄色
            (255, 0, 0),       # 红色
            (0, 0, 255),       # 蓝色
            (0, 255, 0),       # 绿色
        ]

        def find_closest_color_index(pixel, palette):
            """找到最接近的调色板颜色，返回索引"""
            mindiff = float('inf')
            best_index = 0

            for idx, color in enumerate(palette):
                diffr = pixel[0] - color[0]
                diffg = pixel[1] - color[1]
                diffb = pixel[2] - color[2]
                diff = diffr * diffr + diffg * diffg + diffb * diffb

                if diff < mindiff:
                    mindiff = diff
                    best_index = idx

            return best_index

        # 打开图片
        image = Image.open(image_path)
        width, height = image.size

        # 转换为 RGB 模式
        if image.mode != 'RGB':
            image = image.convert('RGB')

        # 获取像素数据 (兼容新旧版本 Pillow)
        try:
            # 新版本 Pillow
            pixels = list(image.getdata())
        except AttributeError:
            # 旧版本 Pillow (fallback)
            pixels = list(image.get_data())

        # 转换数据
        output_data = bytearray()
        out_width = width // 2

        for y in range(height):
            for x_pair in range(out_width):
                # 获取 2 个像素
                pixel1 = pixels[y * width + x_pair * 2]
                pixel2 = pixels[y * width + x_pair * 2 + 1]

                # 查找最接近的颜色
                c1 = find_closest_color_index(pixel1, PALETTE_6COLOR)
                c2 = find_closest_color_index(pixel2, PALETTE_6COLOR)

                # 压缩到 1 字节：高 4 位 = c1，低 4 位 = c2
                byte_val = ((c1 & 0xF) << 4) | (c2 & 0xF)
                output_data.append(byte_val)

        log_message(f"Converted {os.path.basename(image_path)}: {width}x{height} -> {len(output_data)} bytes")
        return bytes(output_data)

    def send_c_array_data(self, client_socket: socket.socket) -> bool:
        """
        发送当前图片的 C 数组二进制数据

        发送格式: 4字节长度(大端) + 二进制数据

        Args:
            client_socket: 客户端 socket

        Returns:
            True 表示成功
        """
        image_path = self.get_current_image_path()
        if not image_path:
            error_msg = json.dumps({
                "status": "error",
                "message": "No images available"
            }, ensure_ascii=False)
            client_socket.sendall(error_msg.encode('utf-8'))
            return False

        try:
            # 转换为 C 数组二进制数据
            data = self.bmp_to_c_array(image_path)

            # 发送：4字节长度 + 二进制数据
            header = struct.pack('>I', len(data))
            client_socket.sendall(header + data)

            log_message(f"Sent C array data: {os.path.basename(image_path)} ({len(data)} bytes)")
            return True

        except Exception as e:
            log_message(f"Failed to convert/send C array: {e}", "ERROR")
            error_msg = json.dumps({
                "status": "error",
                "message": str(e)
            }, ensure_ascii=False)
            client_socket.sendall(error_msg.encode('utf-8'))
            return False

    def handle_client(self, client_socket: socket.socket, client_addr: tuple) -> None:
        """处理客户端连接"""
        log_message(f"Client connected: {client_addr[0]}:{client_addr[1]}")

        try:
            # 设置超时
            client_socket.settimeout(30.0)

            while True:
                # 接收数据
                try:
                    data = client_socket.recv(BUFFER_SIZE)
                    if not data:
                        log_message(f"Client disconnected: {client_addr[0]}:{client_addr[1]}")
                        break

                    # 解码命令
                    command = data.decode('utf-8').strip()
                    log_message(f"Received command: {command} from {client_addr[0]}:{client_addr[1]}")

                    # 处理命令
                    command_lower = command.lower()

                    # get 命令 - 发送当前图片二进制数据（不推进索引）
                    if command_lower == "get":
                        self.send_image_data(client_socket)
                        continue

                    # get_c 命令 - 发送当前图片的 C 数组二进制数据（不推进索引）
                    if command_lower == "get_c":
                        self.send_c_array_data(client_socket)
                        continue

                    # info 命令 - 获取当前图片信息（不推进索引）
                    if command_lower == "info":
                        image_info = self.get_current_image_info()
                        if image_info:
                            response = json.dumps({
                                "status": "success",
                                "message": "Current image",
                                "data": image_info
                            }, ensure_ascii=False)
                        else:
                            response = json.dumps({
                                "status": "error",
                                "message": f"No images found in {self.image_dir}",
                                "data": {}
                            }, ensure_ascii=False)
                        client_socket.sendall(response.encode('utf-8'))
                        log_message(f"Sent response to {client_addr[0]}:{client_addr[1]}")
                        continue

                    # 其他命令 - 返回 JSON 响应
                    response = self.process_command(command)
                    client_socket.sendall(response.encode('utf-8'))
                    log_message(f"Sent response to {client_addr[0]}:{client_addr[1]}")

                except socket.timeout:
                    log_message(f"Client timeout: {client_addr[0]}:{client_addr[1]}")
                    break

        except Exception as e:
            log_message(f"Error handling client: {e}", "ERROR")

        finally:
            try:
                client_socket.close()
            except Exception:
                pass
            log_message(f"Connection closed: {client_addr[0]}:{client_addr[1]}")

    def process_command(self, command: str) -> str:
        """
        处理接收到的命令

        Args:
            command: 收到的命令字符串

        Returns:
            响应字符串
        """
        command_lower = command.lower()

        # update 命令 - 设置当前图片索引（1-based，循环）
        if command_lower == "update":
            total = len(self.image_list)
            if total == 0:
                return json.dumps({
                    "status": "error",
                    "message": "No images available",
                    "data": {}
                }, ensure_ascii=False)

            # 设置 current_index 为 1-based，第一次调用后 index=1
            if self.current_index <= 0:
                self.current_index = 1
            else:
                self.current_index = self.current_index % total + 1

            return json.dumps({
                "status": "success",
                "message": "Image selected",
                "data": {
                    "current_index": self.current_index,
                    "total": total
                }
            }, ensure_ascii=False)

        # list 命令 - 返回所有图片列表
        if command_lower == "list":
            if self.image_list:
                images = []
                for i, img_path in enumerate(self.image_list):
                    images.append({
                        "index": i + 1,
                        "filename": os.path.basename(img_path),
                        "path": img_path
                    })
                # current_index 已经是 1-based
                display_index = max(1, self.current_index) if self.current_index <= 0 else self.current_index
                return json.dumps({
                    "status": "success",
                    "message": f"Found {len(images)} images",
                    "data": {
                        "total": len(images),
                        "current_index": display_index,
                        "images": images
                    }
                }, ensure_ascii=False)
            else:
                return json.dumps({
                    "status": "error",
                    "message": f"No images found in {self.image_dir}",
                    "data": {}
                }, ensure_ascii=False)

        # status 命令 - 返回设备状态
        if command_lower == "status":
            display_index = max(1, self.current_index) if self.current_index <= 0 else self.current_index
            return json.dumps({
                "status": "success",
                "message": "Device is online",
                "data": {
                    "uptime": "unknown",
                    "memory": "OK",
                    "display": "ready",
                    "image_count": len(self.image_list),
                    "image_dir": self.image_dir,
                    "current_index": display_index
                }
            }, ensure_ascii=False)

        # refresh 命令 - 返回刷新状态
        if command_lower == "refresh":
            return json.dumps({
                "status": "success",
                "message": "Display refresh scheduled",
                "data": {
                    "pending": True,
                    "duration_ms": 500
                }
            }, ensure_ascii=False)

        # reload 命令 - 重新扫描图片目录
        if command_lower == "reload":
            count = self.load_images()
            return json.dumps({
                "status": "success",
                "message": f"Reloaded {count} images",
                "data": {
                    "image_count": count,
                    "image_dir": self.image_dir
                }
            }, ensure_ascii=False)

        # reset 命令 - 重置图片索引
        if command_lower == "reset":
            with self.lock:
                self.current_index = 0
            return json.dumps({
                "status": "success",
                "message": "Image index reset to 0",
                "data": {
                    "current_index": 0
                }
            }, ensure_ascii=False)

        # 默认响应
        return json.dumps({
            "status": "unknown",
            "message": f"Unknown command: {command}",
            "received": command
        }, ensure_ascii=False)

    def start(self) -> bool:
        """
        启动服务器

        Returns:
            True 表示启动成功
        """
        try:
            # 加载图片
            self.load_images()

            # 创建 socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            # 绑定地址
            self.server_socket.bind((self.host, self.port))

            # 监听
            self.server_socket.listen(5)
            self.running = True

            log_message(f"EPD Socket Server started on {self.host}:{self.port}")
            log_message(f"Image directory: {self.image_dir}")
            log_message(f"Total images: {len(self.image_list)}")
            log_message("Waiting for connections...")

            return True

        except Exception as e:
            log_message(f"Failed to start server: {e}", "ERROR")
            return False

    def run(self) -> None:
        """主服务器循环"""
        if not self.start():
            return

        try:
            while self.running:
                # 接受连接
                try:
                    client_socket, client_addr = self.server_socket.accept()

                    # 创建新线程处理客户端
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_addr),
                        daemon=True
                    )
                    client_thread.start()
                    self.client_threads.append(client_thread)

                except socket.timeout:
                    continue

                except Exception as e:
                    if self.running:
                        log_message(f"Error accepting connection: {e}", "ERROR")

        except KeyboardInterrupt:
            log_message("Received interrupt signal", "WARNING")

        finally:
            self.stop()

    def stop(self) -> None:
        """停止服务器"""
        log_message("Stopping server...")
        self.running = False

        # 关闭服务器 socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass

        # 等待所有客户端线程结束
        for thread in self.client_threads:
            thread.join(timeout=1.0)

        log_message("Server stopped")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="EPD Socket Server - 电子纸网络测试服务端",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
支持的命令:
    update   - 返回下一张图片信息（循环）
    info     - 返回当前图片信息（不推进索引）
    get      - 下载当前图片的二进制数据
    list     - 返回所有图片列表
    status   - 返回设备状态
    refresh  - 返回刷新状态
    reload   - 重新扫描图片目录
    reset    - 重置图片索引到开头

示例:
    python epd_socket_server.py                              # 使用默认配置
    python epd_socket_server.py --image-dir ./dist           # 指定图片目录
    python epd_socket_server.py --host 0.0.0.0 --port 8080   # 自定义地址端口
        """
    )

    parser.add_argument(
        "--host",
        type=str,
        default=DEFAULT_HOST,
        help=f"服务器监听地址 (默认: {DEFAULT_HOST})"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"服务器监听端口 (默认: {DEFAULT_PORT})"
    )

    parser.add_argument(
        "-i", "--image-dir",
        type=str,
        default=DEFAULT_IMAGE_DIR,
        help=f"BMP 图片目录 (默认: {DEFAULT_IMAGE_DIR})"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="启用详细输出"
    )

    args = parser.parse_args()

    if args.verbose:
        log_message(f"Server configuration: {args.host}:{args.port}")
        log_message(f"Image directory: {args.image_dir}")

    # 创建并运行服务器
    server = EPDSocketServer(host=args.host, port=args.port, image_dir=args.image_dir)
    server.run()


if __name__ == "__main__":
    main()
