import cv2 as cv
import time
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import os

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTimer, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QLabel, QPushButton, QSizePolicy,
    QWidget,QMessageBox)

from rljc import Ui_Form
#初始化
ui = None
cap = None
timer = None
roi_gray = 0

path = "./data"
os.makedirs(path,exist_ok=True)
os.makedirs("./model",exist_ok=True)
faceCascade = cv.CascadeClassifier("haar/haarcascade_frontalface_alt2.xml") #[cite: 1, 3, 4, 5]
recognizer = cv.face.LBPHFaceRecognizer.create() 
#算法函数
def cv2AddChineseText(img, position, text, textColor=(200, 0, 0), fontSize=10):
    """在 OpenCV 图像上添加中文文本"""
    # 将 BGR 转换为 RGB 并创建 PIL 图像[cite: 1]
    PILImg = Image.fromarray(cv.cvtColor(img, cv.COLOR_BGR2RGB)) #[cite: 1]
    draw = ImageDraw.Draw(PILImg) #[cite: 1]
    # 请确保您的系统中有此字体文件[cite: 1]
    fontStyle = ImageFont.truetype("C:/Windows/Fonts/simhei.ttf", fontSize, encoding="utf-8") #[cite: 1]
    draw.text(position, text, textColor, fontStyle) #[cite: 1]
    # 转换回 OpenCV 格式[cite: 1]
    return cv.cvtColor(np.asarray(PILImg), cv.COLOR_RGB2BGR) #[cite: 1]

def check_liveness(roi_gray, threshold=60.0):
    """
    活体检测 (防照片欺骗) 算法:
    计算人脸区域的拉普拉斯方差。平面照片通常由于重采样或屏幕显示原因，
    其纹理方差低于真实的 3D 面部。
    """
    # 计算图像的拉普拉斯方差，方差越小，图像越平滑/模糊
    variance = cv.Laplacian(roi_gray, cv.CV_64F).var()
    # 如果方差低于阈值，判定为照片/非活体
    if variance < threshold:
        return False, variance
    return True, variance

def  getImagesAndLabels(path):
    Sample  = []
    ids = []

    filenames = [os.path.join(path,filename) for filename in os.listdir(path) if os.path.isfile(os.path.join(path,filename))]
    for filename in filenames:
        # print(filename)
        img = cv.imread(filename)
        gray = cv.cvtColor(img,cv.COLOR_BGR2GRAY)
        faces = faceCascade.detectMultiScale(gray)
        id = int(os.path.split(filename)[1].split(".")[0])
        for face in faces:
            x,y,w,h = face
            Sample.append(gray[y:y+h,x:x+w])
            ids.append(id)
    return Sample,ids

def faceTrain(path):
    Image,IabeLs=getImagesAndLabels(path)
    if len(Image)>0:
        recognizer.train(Image, np.array(IabeLs))
        os.makedirs("./model", exist_ok=True)
        recognizer.write("./model/trainer.yml")

def update_frame():
    global cap
    if cap is not None:
        res,frame = cap.read() 
        gray = cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        faces = faceCascade.detectMultiScale(gray)
        
        for face in faces:
            x,y,w,h = face
            cv.rectangle(frame,(x,y),(x+w,y+h),(0,200,0),2)
        # 转换图像格式并显示在cam上
        height, width, channel = frame.shape
        bytesPerLine = 3 * width
        qImg = QImage(frame.data, width, height, bytesPerLine, QImage.Format_RGB888).rgbSwapped()
        ui.cam.setPixmap(QPixmap.fromImage(qImg))

# 12 打开画面刷新
def update_frame2():
    global cap,recognizer
    if os.path.exists("./model/trainer.yml"):
        recognizer.read("./model/trainer.yml")
    if cap is not None:
        res,frame = cap.read() 
        if res:
            perTime = curTime #[cite: 1]
            curTime = time.time() #[cite: 1]
            fps = 1 / (curTime - perTime) if (curTime - perTime) > 0 else 0 #[cite: 1]
            cv.putText(frame, f"FPS:{fps:.2f}", (10, 30), cv.FONT_HERSHEY_COMPLEX, 1.2, (0, 0, 200), 2) #[cite: 1]
            gray = cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
            faces = faceCascade.detectMultiScale(gray)
            for face in faces:
                x, y, w, h = face #[cite: 1, 3, 4, 5]
                roi_gray = gray[y:y+h, x:x+w] #[cite: 4, 5]
        
        # 步骤 A：进行活体检测
                is_live, score = check_liveness(roi_gray, threshold=50.0) # 阈值需根据摄像头质量进行微调
        
                if not is_live:
            # 活体检测失败 (疑似照片)
                    frame = cv2AddChineseText(frame, (x, y - 40), f"拒绝: 非活体/照片 (得分:{score:.1f})", textColor=(0, 0, 200), fontSize=10)
                    cv.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 200), 2) # 红色边框表示危险
                    continue
                id,conf = recognizer.predict(gray[y:y+h,x:x+w])
            # print(id,conf)
                if conf>80:
                    frame = cv2AddChineseText(frame, (x, y - 30), "unknow", textColor=(0, 0, 200), fontSize=16)
                    cv.putText(frame,"unknow",(x,y-20),cv.FONT_HERSHEY_COMPLEX,1.2,(0,0,200),2)
                else:
                    info_text = f"ID:{id}, conf:{(100-conf):.2f}%"
                    frame = cv2AddChineseText(frame, (x, y - 30), info_text, textColor=(0, 200, 0), fontSize=16)
                    cv.rectangle(frame,(x,y),(x+w,y+h),(0,200,0),2)
        # 转换图像格式并显示在cam上
            height, width, channel = frame.shape
            bytesPerLine = 3 * width
            qImg = QImage(frame.data, width, height, bytesPerLine, QImage.Format_RGB888).rgbSwapped()
            ui.cam.setPixmap(QPixmap.fromImage(qImg))

# 13 打开按钮
def on_open_click():
    global ui,cap,timer 
    print("打开摄像头")
    if cap is None:
        cap = cv.VideoCapture(0)
        timer = QTimer()# 创建一个定时器对象
        timer.timeout.connect(update_frame) # 连接定时器超时信号到更新帧函数
        timer.start(10) # 启动定时器，每10毫秒触发一次 #带循环 while不需要了   
        ui.openButton.setText("关闭")
    else:
        print("关闭摄像头")
        timer.stop()
        cap.release()
        cap = None
        ui.cam.clear()
        ui.openButton.setText("打开")
# 14 保存按钮
def on_save_click():
    global roi_gray, cap, timer
    # 暂停视频流
    if timer is not None and timer.isActive():
        timer.stop()
    if cap is not None and cap.isOpened():
        ret, frame = cap.read()
        if ret:
            gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
            faces = faceCascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=3, minSize=(20, 20)) 
            if len(faces) > 0:
                (x, y, w, h) = faces[0]
                roi_gray = gray[y:y+h, x:x+w] 
                # 弹出输入对话框
                from PySide6.QtWidgets import QInputDialog, QMessageBox
                text, ok = QInputDialog.getText(None, '输入编号', '请输入编号:')
                if ok and text:
                    n = text.strip() # 
                    # 验证输入是否为纯数字
                    if not n.isdigit(): # 
                        # 输入不是纯数字，显示错误提示
                        msg = QMessageBox()
                        msg.setIcon(QMessageBox.Warning)
                        msg.setWindowTitle("输入错误")
                        msg.setText("请输入纯数字编号！")
                        msg.setStandardButtons(QMessageBox.Ok)
                        msg.exec()
                        # 恢复视频流
                        if timer is not None and not timer.isActive():
                            timer.start(10)
                        return
                    
                    # 如果是纯数字，则保存图片
                    save_dir = './data/'
                    os.makedirs(save_dir, exist_ok=True) #如果存在就不去创建 文件夹 
                    
                    try:
                        cv.imwrite(f'./data/{n}.jpg', roi_gray)
                        print(f"人脸已保存为: ./data/{n}.jpg")
                        
                        # 显示成功提示
                        QMessageBox.information(None, "保存成功", f"人脸图片已成功保存为: {n}.jpg")
                        
                    except Exception as e: #lasterror 
                        print(f"保存失败: {e}")
                        QMessageBox.critical(None, "保存失败", f"保存图片时出现错误: {str(e)}")
            else:
                QMessageBox.warning(None, "保存失败", "未检测到人脸，无法保存图片")
    
    # 恢复视频流
    if timer is not None and not timer.isActive():
        timer.start(10)

# 15 识别按钮
def on_recog_click():
    global ui,cap,timer,recognizer 
    #print("识别")
    faceTrain(path)

    if cap is None:
        print("识别成功")
        cap = cv.VideoCapture(0)
        timer = QTimer()# 创建一个定时器对象
        timer.timeout.connect(update_frame2) # 连接定时器超时信号到更新帧函数
        timer.start(10) # 启动定时器，每10毫秒触发一次 #带循环 while不需要了     
    else:
        print("识别失败")
        timer.stop()
        cap.release()
        cap = None
        ui.cam.clear()

# 31 主Ui显示 
def showUi():
    global ui
    # 1 创建窗体 
    app = QApplication([])
    win = QWidget()

    # 2 处理窗体
    # 2.1 添加组件
    ui = Ui_Form()
    ui.setupUi(win)

    
    # 2.2 绑定槽函数 
    ui.openButton.clicked.connect(on_open_click)  
    ui.saveButton.clicked.connect(on_save_click)  
    ui.recogButton.clicked.connect(on_recog_click)  

    # 3 显示窗体 
    win.show()
    app.exec()

'''
30 Ui界面结束
'''
if __name__ == "__main__":
    showUi()