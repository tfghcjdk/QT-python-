import sys
import os
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

#  PySide6 (Qt) UI 组件
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QPushButton, QLabel, QInputDialog, QMessageBox)
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QImage, QPixmap


class FaceSystem(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("智能人脸活体检测与识别系统")
        self.resize(800, 600)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # 画面显示标签 (替代 cv.imshow)
        self.display_label = QLabel("摄像头未开启")
        self.display_label.setAlignment(Qt.AlignCenter)
        self.display_label.setStyleSheet("background-color: #222; color: white; font-size: 24px;")
        layout.addWidget(self.display_label, stretch=1)
        
        # 操作按钮区
        btn_layout = QHBoxLayout()
        self.btn_open = QPushButton("1. 打开摄像头")
        self.btn_save = QPushButton("2. 录入人脸(保存)")
        self.btn_recognize = QPushButton("3. 开启活体与识别")
        
        for btn in [self.btn_open, self.btn_save, self.btn_recognize]:
            btn.setMinimumHeight(45)
            btn.setStyleSheet("font-size: 16px; font-weight: bold;")
            btn_layout.addWidget(btn)
            
        layout.addLayout(btn_layout)
        
        # 按钮事件绑定
        self.btn_open.clicked.connect(self.start_camera)
        self.btn_save.clicked.connect(self.collect_data)
        self.btn_recognize.clicked.connect(self.enable_recognition)

        # ---------------- 1.核心算法初始化 ----------------
        self.cap = None
        self.timer = QTimer()
        self.timer.timeout.connect(self.process_frame) # 使用定时器替代 while True
        
        # 加载 Haar 级联模型
        self.face_detector = cv.CascadeClassifier('haarcascade_frontalface_alt2.xml')
        if self.face_detector.empty():
            self.face_detector = cv.CascadeClassifier(cv.data.haarcascades + 'haarcascade_frontalface_alt2.xml')
            
        # 初始化 LBPH 识别器
        self.recognizer = cv.face.LBPHFaceRecognizer.create()
        
        self.status = 'idle' # 状态机：idle, detecting, recognizing
        self.current_frame = None
        self.current_gray = None
        self.face_rects = []
        
        # 确保目录存在
        os.makedirs('./data', exist_ok=True)
        os.makedirs('./model', exist_ok=True)

    # ================= UI 交互逻辑与定时器 =================
    def start_camera(self):
        """对应：打开按钮"""
        if self.cap is None:
            self.cap = cv.VideoCapture(0)
        self.status = 'detecting'
        self.timer.start(30) # 每 30ms 获取一帧 (约 33 FPS)

    def enable_recognition(self):
        """对应：识别按钮，先训练后识别"""
        self.timer.stop() # 暂停画面，分配算力给模型训练
        if self.train_lbph_model():
            self.recognizer.read('./model/trainer.yml')
            self.status = 'recognizing'
            QMessageBox.information(self, "系统提示", "模型加载成功，活体检测与识别已开启！")
        else:
            QMessageBox.warning(self, "系统提示", "未找到人脸数据，请先点击'保存'录入数据！")
        self.timer.start(30)

    # ================= 核心算法逻辑 =================
    def process_frame(self):
        """替代 6.py 中的 while True 循环内逻辑"""
        ret, frame = self.cap.read()
        if not ret: return
        
        frame = cv.flip(frame, 1) # 镜像翻转，符合直觉
        self.current_frame = frame.copy()
        self.current_gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        
        # 1. 人脸定位
        self.face_rects = self.face_detector.detectMultiScale(self.current_gray, 1.1, 4)
        
        for (x, y, w, h) in self.face_rects:
            if self.status == 'detecting':
                cv.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                
            elif self.status == 'recognizing':
                roi_gray = self.current_gray[y:y+h, x:x+w]
                
                # 2. 活体检测 (拉普拉斯方差)
                laplacian_var = cv.Laplacian(roi_gray, cv.CV_64F).var()
                
                if laplacian_var < 100: # 假体/照片攻击
                    cv.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 2)
                    frame = self.add_chinese_text(frame, "⚠️非活体/照片", x, y - 35, (0, 0, 255))
                else:
                    # 3. 身份预测
                    uid, conf = self.recognizer.predict(roi_gray)
                    
                    if conf > 80: # 阈值拦截：陌生人
                        cv.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
                        frame = self.add_chinese_text(frame, "未知人员", x, y - 35, (0, 255, 255))
                    else:         # 识别成功
                        cv.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                        acc = round(100 - conf, 1)
                        frame = self.add_chinese_text(frame, f"已授权 ID:{uid} [{acc}%]", x, y - 35, (0, 255, 0))

        # 将 OpenCV 的图像渲染到 Qt 的 QLabel 上
        rgb_image = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        qt_img = QImage(rgb_image.data, w, h, ch * w, QImage.Format_RGB888)
        self.display_label.setPixmap(QPixmap.fromImage(qt_img).scaled(
            self.display_label.width(), self.display_label.height(), Qt.KeepAspectRatio))

    def collect_data(self):
        """对应：保存按钮，裁剪并保存人脸"""
        if self.current_gray is None or len(self.face_rects) == 0:
            QMessageBox.warning(self, "警告", "未检测到人脸，无法保存！")
            return
            
        self.timer.stop()
        uid_str, ok = QInputDialog.getText(self, "信息录入", "请输入用户纯数字ID (如 1, 2):")
        if ok and uid_str.isdigit():
            x, y, w, h = self.face_rects[0]
            face_roi = self.current_gray[y:y+h, x:x+w]
            
            count = len([f for f in os.listdir('./data') if f.endswith('.jpg')]) + 1
            save_path = f'./data/user.{uid_str}.{count}.jpg'
            cv.imwrite(save_path, face_roi)
            QMessageBox.information(self, "成功", f"数据已采集: {save_path}")
        self.timer.start(30)

    def train_lbph_model(self):
        """遍历 data 目录进行训练"""
        faces, ids = [], []
        for filename in os.listdir('./data'):
            if filename.endswith('.jpg'):
                path = os.path.join('./data', filename)
                img = cv.imread(path, cv.IMREAD_GRAYSCALE)
                
                if img is not None:
                    try:
                        # 尝试按照 user.ID.count.jpg 格式解析，提取 ID
                        user_id = int(filename.split('.')[1])
                        faces.append(img)
                        ids.append(user_id)
                    except (IndexError, ValueError):
                        # 如果文件名格式不对（如拆分后越界或无法转为数字），则在控制台提示并跳过
                        print(f"⚠️ 跳过命名格式不符的图片: {filename}")
                        continue
                        
        if faces:
            self.recognizer.train(faces, np.array(ids))
            self.recognizer.save('./model/trainer.yml')
            return True
        return False

    def add_chinese_text(self, img, text, left, top, text_color):
        """6.py 中的 PIL 中文渲染函数"""
        img_pil = Image.fromarray(cv.cvtColor(img, cv.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(img_pil)
        try:
            # 尝试加载中文字体
            font = ImageFont.truetype("simhei.ttf", 22, encoding="utf-8")
        except IOError:
            font = ImageFont.load_default()
            
        # 兼容旧版本 PIL
        if hasattr(font, 'getbbox'):
            bbox = font.getbbox(text)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
        else:
            text_w, text_h = draw.textsize(text, font=font)
            
        # 绘制半透明黑色背景框增强文字可读性
        draw.rectangle(((left, top), (left + text_w + 5, top + text_h + 5)), fill=(0, 0, 0, 150))
        draw.text((left + 2, top + 2), text, font=font, fill=text_color)
        
        return cv.cvtColor(np.asarray(img_pil), cv.COLOR_RGB2BGR)

    def closeEvent(self, event):
        if self.cap is not None:
            self.cap.release()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = FaceSystem()
    window.show()
    sys.exit(app.exec())