---
name: wechat-sender
description: 自动通过微信文件传输助手发送文字、图片和文件。支持智能检测文件传输助手选中状态，自动滚动联系人列表到顶部，稳定可靠。
---

# WeChat Sender Skill

自动通过微信文件传输助手发送消息（文字、图片、文件）。

## 功能

- 发送文字消息
- 发送图片（支持 png, jpg, jpeg, gif, bmp, webp）
- 发送任意文件（通过剪贴板复制粘贴）
- 智能检测文件传输助手是否已选中，避免重复点击
- 自动滚动左侧联系人列表到顶部
- 支持窗口移动，使用相对坐标

## 使用方法

### 发送文字

```bash
python scripts/wechat_sender.py "要发送的文字消息"
```

### 发送图片

```bash
python scripts/wechat_sender.py "C:/Users/xxx/Desktop/image.png"
```

### 发送文件

```bash
python scripts/wechat_sender.py "C:/Users/xxx/Desktop/document.docx" -t file
```

### 自动检测类型

根据文件扩展名自动判断是图片还是文件：

```bash
python scripts/wechat_sender.py "C:/Users/xxx/Desktop/image.png"      # 自动识别为图片
python scripts/wechat_sender.py "C:/Users/xxx/Desktop/document.pdf"   # 自动识别为文件
```

## 依赖

- Python 3.x
- pyautogui
- pywin32 (win32gui, win32con, win32clipboard)
- Pillow (PIL)

## 注意事项

1. 微信窗口必须处于打开状态
2. 文件传输助手必须置顶或可在列表顶部找到
3. 脚本会自动将左侧联系人列表滚动到顶部
4. 使用颜色检测判断文件传输助手是否已选中（绿色背景）

## 工作原理

1. 查找微信窗口（支持 Qt51514QWindowIcon 类名）
2. 滚动左侧联系人列表到顶部（中键点击 + Ctrl+Home）
3. 检测第一条联系人是否为绿色背景（已选中）
4. 如未选中，点击文件传输助手
5. 根据类型发送内容：
   - 文字：直接输入到输入框
   - 图片：复制到剪贴板（CF_DIB格式）后粘贴
   - 文件：使用 PowerShell 复制到剪贴板后粘贴
