import win32gui
import win32con
import pyautogui
import time
import sys
import ctypes
import os
import argparse

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

# 模板图片路径
TEMPLATE_PATH = "c:/Users/tao/WorkBuddy/20260324221634/file_transfer_icon.png"

# 支持的图片格式
IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp'}
# 支持的文件类型（所有文件都可以发送）
ALL_EXTENSIONS = set()  # 空集合表示接受所有文件

def find_wechat_window():
    for cls in ["Qt51514QWindowIcon", "WeChatMainWndForPC"]:
        hwnd = win32gui.FindWindow(cls, None)
        if hwnd:
            return hwnd
    result = []
    def cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd) == "微信":
            result.append(hwnd)
    win32gui.EnumWindows(cb, None)
    return result[0] if result else None

def bring_to_front(hwnd):
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    else:
        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
    try:
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except Exception:
        pass
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(0.8)

def find_file_transfer_by_image():
    """使用图像识别查找文件传输助手图标"""
    if not os.path.exists(TEMPLATE_PATH):
        print(f"[ERROR] 模板图片不存在: {TEMPLATE_PATH}")
        return None
    
    try:
        # 在全屏查找模板图片（不使用 confidence，改用灰度匹配）
        location = pyautogui.locateOnScreen(TEMPLATE_PATH, grayscale=True)
        if location:
            # 获取中心点
            center = pyautogui.center(location)
            print(f"[INFO] 找到文件传输助手图标: {location}, 中心点: {center}")
            return center
        else:
            print("[INFO] 未找到文件传输助手图标")
            return None
    except Exception as e:
        print(f"[ERROR] 图像识别失败: {e}")
        return None

def is_file_transfer_selected():
    """
    检查当前是否已选中文件传输助手。
    方法：截图左侧面板第一条联系人区域，检查背景色。
    已选中时背景是灰色/绿色，未选中时是白色。
    """
    hwnd = find_wechat_window()
    if not hwnd:
        return False
    
    try:
        rect = win32gui.GetWindowRect(hwnd)
        l, t, r, b = rect
        w, h = r - l, b - t
        
        # 截取第一条联系人区域（左侧面板，y≈60-120px，文件传输助手图标位置）
        region_x = l + int(w * 0.05)  # 更靠左，避开头像
        region_y = t + 60  # 更靠上，第一条联系人
        region_w = int(w * 0.20)  # 窄一些，聚焦在背景
        region_h = 50
        
        screenshot = pyautogui.screenshot(region=(region_x, region_y, region_w, region_h))
        
        # 计算平均颜色
        pixels = list(screenshot.getdata())
        avg_r = sum(p[0] for p in pixels) // len(pixels)
        avg_g = sum(p[1] for p in pixels) // len(pixels)
        avg_b = sum(p[2] for p in pixels) // len(pixels)
        
        # 判断逻辑：
        # - 绿色背景（选中）：G值明显大于R和B，比如 RGB(100, 190, 150) 这种
        # - 白色/浅灰背景（未选中）：RGB都接近255
        # - 浅灰色（未选中）：RGB都在200左右且相近
        
        # 绿色特征：G明显大于R和B（放宽阈值）
        is_green = (avg_g > avg_r + 25) and (avg_g > avg_b + 10)
        
        # 或者整体颜色偏绿（选中状态）
        is_selected = is_green
        
        print(f"[DEBUG] 第一条联系人区域平均颜色: RGB({avg_r},{avg_g},{avg_b}), 是否绿色(已选中): {is_selected}")
        return is_selected
        
    except Exception as e:
        print(f"[DEBUG] 检查选中状态失败: {e}")
        return False

def send_chars(hwnd, text):
    for ch in text:
        win32gui.SendMessage(hwnd, win32con.WM_CHAR, ord(ch), 0)
        time.sleep(0.03)

def open_file_transfer():
    hwnd = find_wechat_window()
    if not hwnd:
        print("[ERROR] 未找到微信窗口")
        return False
    
    print(f"[INFO] 找到微信窗口 hwnd={hwnd}")
    bring_to_front(hwnd)
    time.sleep(0.5)
    
    # 先滚动到顶部（确保文件传输助手在第一条）
    scroll_contact_list_to_top(hwnd)
    time.sleep(0.8)  # 等待界面稳定
    
    # 再检查是否已选中文件传输助手
    if is_file_transfer_selected():
        print("[INFO] 文件传输助手已选中，跳过点击")
        return True
    
    # 未选中，点击文件传输助手
    return open_file_transfer_fallback(hwnd)

def scroll_contact_list_to_top(hwnd):
    """滚动左侧联系人列表到最上方 - 中键点击+Ctrl+Home"""
    rect = win32gui.GetWindowRect(hwnd)
    l, t, r, b = rect
    w, h = r - l, b - t
    
    # 左侧面板中间位置
    scroll_x = l + int(w * 0.15)
    scroll_y = t + 200
    
    print(f"[INFO] 滚动联系人列表到顶部...")
    # 中键点击左侧列表
    pyautogui.click(scroll_x, scroll_y, button='middle')
    time.sleep(0.3)
    
    # 按 Ctrl+Home 跳到顶部
    pyautogui.keyDown('ctrl')
    pyautogui.keyDown('home')
    pyautogui.keyUp('home')
    pyautogui.keyUp('ctrl')
    time.sleep(0.5)
    
    print("[INFO] 已滚动到顶部")
    return True


def open_file_transfer_fallback(hwnd):
    """点击文件传输助手"""
    rect = win32gui.GetWindowRect(hwnd)
    l, t, r, b = rect
    w, h = r - l, b - t
    
    click_x = l + int(w * 0.15)
    click_y = t + 110
    
    print(f"[INFO] 点击文件传输助手: ({click_x}, {click_y})")
    pyautogui.click(click_x, click_y)
    time.sleep(1.5)
    print("[INFO] 已进入文件传输助手")
    return True

def send_text(text):
    """发送文本消息"""
    hwnd = find_wechat_window()
    if not hwnd:
        print("[ERROR] 未找到微信窗口")
        return False
    bring_to_front(hwnd)
    time.sleep(0.3)

    rect = win32gui.GetWindowRect(hwnd)
    l, t, r, b = rect
    w, h = r - l, b - t

    # 点击聊天输入框
    cx = l + int(w * 0.6)
    cy = b - 80
    print(f"[INFO] 点击输入框: ({cx}, {cy})")
    pyautogui.click(cx, cy)
    time.sleep(0.5)

    send_chars(hwnd, text)
    time.sleep(0.3)
    pyautogui.press("enter")
    time.sleep(0.5)
    print(f"[OK] 已发送文本: {text}")
    return True

def send_image(image_path):
    """发送图片文件"""
    if not os.path.exists(image_path):
        print(f"[ERROR] 图片不存在: {image_path}")
        return False
    
    hwnd = find_wechat_window()
    if not hwnd:
        print("[ERROR] 未找到微信窗口")
        return False
    
    bring_to_front(hwnd)
    time.sleep(0.3)
    
    # 使用剪贴板粘贴图片
    try:
        from PIL import Image
        import win32clipboard
        
        # 打开图片并复制到剪贴板
        image = Image.open(image_path)
        
        # 转换为DIB格式以便粘贴到微信
        output = io.BytesIO()
        image.convert("RGB").save(output, "BMP")
        data = output.getvalue()[14:]  # 移除BMP文件头
        output.close()
        
        # 设置剪贴板
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
        win32clipboard.CloseClipboard()
        
        print(f"[INFO] 图片已复制到剪贴板: {image_path}")
        
        # 点击输入框并粘贴
        rect = win32gui.GetWindowRect(hwnd)
        l, t, r, b = rect
        w, h = r - l, b - t
        
        cx = l + int(w * 0.6)
        cy = b - 80
        pyautogui.click(cx, cy)
        time.sleep(0.3)
        
        # 粘贴
        pyautogui.keyDown('ctrl')
        pyautogui.keyDown('v')
        pyautogui.keyUp('v')
        pyautogui.keyUp('ctrl')
        time.sleep(0.5)
        
        # 发送
        pyautogui.press("enter")
        time.sleep(0.5)
        
        print(f"[OK] 已发送图片: {os.path.basename(image_path)}")
        return True
        
    except Exception as e:
        print(f"[ERROR] 发送图片失败: {e}")
        return False

def send_file(file_path):
    """发送任意文件（使用拖拽方式）"""
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {file_path}")
        return False
    
    hwnd = find_wechat_window()
    if not hwnd:
        print("[ERROR] 未找到微信窗口")
        return False
    
    bring_to_front(hwnd)
    time.sleep(0.5)
    
    try:
        # 获取窗口位置
        rect = win32gui.GetWindowRect(hwnd)
        l, t, r, b = rect
        w, h = r - l, b - t
        
        # 计算聊天区域中心（拖拽目标位置）
        target_x = l + int(w * 0.6)
        target_y = t + int(h * 0.5)
        
        # 获取文件的绝对路径
        abs_path = os.path.abspath(file_path)
        
        # 使用Windows的拖拽API
        # 先移动鼠标到文件（这里需要文件资源管理器，改用另一种方式）
        
        # 更简单的方法：使用剪贴板复制文件，然后粘贴
        import win32clipboard
        import win32con
        
        # 设置文件到剪贴板
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        
        # 使用CF_HDROP格式
        # 构造DROPFILES结构
        file_list = [abs_path]
        
        # 使用pyperclip或直接用Explorer复制
        # 这里使用一种更简单的方法：直接模拟文件拖拽
        
        win32clipboard.CloseClipboard()
        
        # 使用Explorer选择文件并复制
        # 打开文件所在文件夹并选中文件
        folder = os.path.dirname(abs_path)
        filename = os.path.basename(abs_path)
        
        # 使用Windows Shell执行复制
        os.system(f'explorer /select,"{abs_path}"')
        time.sleep(1)
        
        # 复制选中的文件
        pyautogui.keyDown('ctrl')
        pyautogui.keyDown('c')
        pyautogui.keyUp('c')
        pyautogui.keyUp('ctrl')
        time.sleep(0.5)
        
        # 切回微信窗口
        bring_to_front(hwnd)
        time.sleep(0.3)
        
        # 点击输入框区域并粘贴
        cx = l + int(w * 0.6)
        cy = b - 80
        pyautogui.click(cx, cy)
        time.sleep(0.3)
        
        pyautogui.keyDown('ctrl')
        pyautogui.keyDown('v')
        pyautogui.keyUp('v')
        pyautogui.keyUp('ctrl')
        time.sleep(0.8)
        
        # 发送
        pyautogui.press("enter")
        time.sleep(0.5)
        
        print(f"[OK] 已发送文件: {filename}")
        return True
        
    except Exception as e:
        print(f"[ERROR] 发送文件失败: {e}")
        return False

def send_file(file_path):
    """发送任意文件：使用PowerShell将文件复制到剪贴板，然后粘贴发送"""
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {file_path}")
        return False
    
    hwnd = find_wechat_window()
    if not hwnd:
        print("[ERROR] 未找到微信窗口")
        return False
    
    bring_to_front(hwnd)
    time.sleep(0.3)
    
    try:
        import subprocess
        abs_path = os.path.abspath(file_path)
        
        # 使用 PowerShell 将文件复制到剪贴板
        ps_script = f'''
        Add-Type -AssemblyName System.Windows.Forms
        $fileList = New-Object System.Collections.Specialized.StringCollection
        $fileList.Add("{abs_path}")
        [System.Windows.Forms.Clipboard]::SetFileDropList($fileList)
        '''
        
        result = subprocess.run(['powershell', '-Command', ps_script], capture_output=True, text=True)
        if result.returncode != 0:
            print(f"[ERROR] PowerShell 复制文件失败: {result.stderr}")
            return False
        
        print(f"[INFO] 文件已复制到剪贴板: {abs_path}")
        time.sleep(0.3)
        
        # 点击输入框并粘贴
        rect = win32gui.GetWindowRect(hwnd)
        l, t, r, b = rect
        w, h = r - l, b - t
        
        cx = l + int(w * 0.6)
        cy = b - 80
        pyautogui.click(cx, cy)
        time.sleep(0.3)
        
        # 粘贴
        pyautogui.keyDown('ctrl')
        pyautogui.keyDown('v')
        pyautogui.keyUp('v')
        pyautogui.keyUp('ctrl')
        time.sleep(0.8)
        
        # 发送
        pyautogui.press("enter")
        time.sleep(0.5)
        
        print(f"[OK] 已发送文件: {os.path.basename(file_path)}")
        return True
        
    except Exception as e:
        print(f"[ERROR] 发送文件失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def is_image_file(file_path):
    """检查是否为图片文件"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in IMAGE_EXTENSIONS

def main():
    parser = argparse.ArgumentParser(description='通过微信文件传输助手发送消息')
    parser.add_argument('content', nargs='?', default='你好，涛哥', help='要发送的内容（文本或文件路径）')
    parser.add_argument('--type', '-t', choices=['text', 'image', 'file', 'auto'], default='auto',
                        help='发送类型：text(文本), image(图片), file(文件), auto(自动检测)')
    
    args = parser.parse_args()
    
    content = args.content
    send_type = args.type
    
    # 自动检测类型
    if send_type == 'auto':
        if os.path.exists(content):
            # 是文件路径
            if is_image_file(content):
                send_type = 'image'
            else:
                send_type = 'file'
        else:
            send_type = 'text'
    
    print(f"[START] 准备发送 [{send_type}]: {content}")
    
    # 打开文件传输助手
    if not open_file_transfer():
        sys.exit(1)
    
    time.sleep(0.5)
    
    # 根据类型发送
    success = False
    if send_type == 'text':
        success = send_text(content)
    elif send_type == 'image':
        success = send_image(content)
    elif send_type == 'file':
        success = send_file(content)
    
    if success:
        print("[DONE] 完成！")
        sys.exit(0)
    else:
        print("[FAILED] 发送失败！")
        sys.exit(1)

if __name__ == "__main__":
    import io
    main()
