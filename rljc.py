# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'rljc.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QLabel, QPushButton, QSizePolicy,
    QWidget)

class Ui_Form(object):
    def setupUi(self, Form):
        if not Form.objectName():
            Form.setObjectName(u"Form")
        Form.resize(717, 523)
        self.openButton = QPushButton(Form)
        self.openButton.setObjectName(u"openButton")
        self.openButton.setGeometry(QRect(610, 105, 83, 51))
        self.saveButton = QPushButton(Form)
        self.saveButton.setObjectName(u"saveButton")
        self.saveButton.setGeometry(QRect(610, 160, 83, 51))
        self.recogButton = QPushButton(Form)
        self.recogButton.setObjectName(u"recogButton")
        self.recogButton.setGeometry(QRect(610, 220, 83, 51))
        self.From = QLabel(Form)
        self.From.setObjectName(u"From")
        self.From.setGeometry(QRect(150, 10, 471, 51))
        self.cam = QLabel(Form)
        self.cam.setObjectName(u"cam")
        self.cam.setGeometry(QRect(110, 90, 451, 281))
        self.cam.setStyleSheet(u"background-color: rgb(10, 214, 255);")

        self.retranslateUi(Form)

        QMetaObject.connectSlotsByName(Form)
    # setupUi

    def retranslateUi(self, Form):
        Form.setWindowTitle(QCoreApplication.translate("Form", u"Form", None))
        self.openButton.setText(QCoreApplication.translate("Form", u"\u6253\u5f00", None))
        self.saveButton.setText(QCoreApplication.translate("Form", u"\u4fdd\u5b58", None))
        self.recogButton.setText(QCoreApplication.translate("Form", u"\u8bc6\u522b", None))
        self.From.setText(QCoreApplication.translate("Form", u"<html><head/><body><p align=\"center\"><span style=\" font-size:20pt; font-weight:700;\">\u4eba\u8138\u68c0\u6d4b</span></p></body></html>", None))
        self.cam.setText("")
    # retranslateUi

