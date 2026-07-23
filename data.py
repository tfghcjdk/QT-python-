# 22 模型训练 
# 数据data+算法alg==>模型
import cv2 as cv
import os
import numpy as np


# 1 创建算法 
recognizer = cv.face.LBPHFaceRecognizer.create()

faceCascade = cv.CascadeClassifier("haar/haarcascade_frontalface_alt2.xml")
# print(recognizer)

# 2 训练模型 
"""
功能 模型训练的函数
参数 图片 array,人脸的标签 array
返回值 None
"""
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

path = "./data"

Images,labels = getImagesAndLabels(path)
recognizer.train(Images,np.array(labels))

if not os.path.exists("./model"):
    os.makedirs("./model")
recognizer.write("./model/trainer.yml")