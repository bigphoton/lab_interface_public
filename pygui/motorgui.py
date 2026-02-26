# -*- coding: utf-8 -*-
'''
Created on 13 Feb 2020

@author: lr15868
'''

import __init__
import sys, pyvisa, time
from PyQt5.QtWidgets import (QApplication, QLabel, QWidget, QPushButton, QVBoxLayout,\
							QComboBox, QMainWindow, QHBoxLayout, QGroupBox, QGridLayout, QTextEdit)
from PyQt5.QtCore import QTimer, QRect
from PyQt5.QtGui import QFont
from labpy3 import motor


class Window(QMainWindow):
	'''
	This is a PyQT5 GUI interface for controlling the Zaber motor and
	displaying the current position on the screen
	'''
	
	# Timeout in ms
	TIMEOUT = 100
	MIN_POSITION = 0
	MAX_POSITION = 1

	
	def __init__(self):
		super(Window, self).__init__()
		self.motor = None
		self.port = None
		
		self.initUI()
		
		
	def initUI(self):
		'''Set GUI interface parameters'''
		self.setGeometry(50, 50, 1000, 250)
		self.setWindowTitle("Zaber motor Interface")
		self.layout()
		
		# Initialise the app
		windowLayout = QVBoxLayout()
		windowLayout.addWidget(self.group_box) 
		self.setCentralWidget(QWidget(self))
		self.centralWidget().setLayout(windowLayout)
	
		
	def list_resources(self):
		'''List the available resources and generate a GUI list'''
		# Load our list of resources
		available_ports = QComboBox()
		available_ports.setGeometry(QRect(0, 0, 200, 10))
		for i in range(10):
			available_ports.addItem('/dev/ttyUSB{:}'.format(i))
		
		self.ports = available_ports
		return self.ports
	
	
	def layout(self):
		'''Create all of the different widgets for the layout'''
		self.group_box = QGroupBox()
		
		grid = QGridLayout()
		grid.setColumnStretch(1, 4)
		grid.setColumnStretch(2, 4)
		grid.setColumnStretch(3, 4)
		
		# Create connect and disconnect buttons
		self.connect = QPushButton("Connect")
		self.connect.setDefault(False)
		self.connect.clicked.connect(self.connect_state)
		
		self.disconnect = QPushButton("Disconnect")
		self.disconnect.setDefault(False)
		self.disconnect.clicked.connect(self.disconnect_state)
		
		# The position reading
		self.current_position = QLabel('-')
		self.current_position.setStyleSheet(" font-size: 55px; font-family: Roman; qproperty-alignment: 'AlignVCenter | AlignLeft';")
		
		# The position setter
		self.position = QTextEdit('0.5')
		self.position.setGeometry(QRect(0, 0, 400, 10))
		self.position.setFixedHeight(25)
		font = QFont()
		font.setPointSize(14)
		font.setBold(True)
		font.setWeight(75)
		self.position.setFont(font)
		
		self.set_position = QPushButton("Set position (rel.)")
		self.set_position.setDefault(False)
		self.set_position.clicked.connect(self.update_position)
		
		
		'''TODO: Generate the nudge buttons with setattr pythonically'''
		# Nudge position ± 0.1 nm
		self.nudge_plus_0p001 = QPushButton("+0.001")
		self.nudge_plus_0p001.setDefault(False)
		self.nudge_plus_0p001.clicked.connect(self.plus0p001)
		
		self.nudge_minus_0p001 = QPushButton("-0.001")
		self.nudge_minus_0p001.setDefault(False)
		self.nudge_minus_0p001.clicked.connect(self.minus0p001)
		
		# Nudge position ± 1 nm
		self.nudge_plus_0p01 = QPushButton("+0.01")
		self.nudge_plus_0p01.setDefault(False)
		self.nudge_plus_0p01.clicked.connect(self.plus0p01)
		
		self.nudge_minus_0p01 = QPushButton("-0.01")
		self.nudge_minus_0p01.setDefault(False)
		self.nudge_minus_0p01.clicked.connect(self.minus0p01)
		
		# Nudge position ± 5 nm
		self.nudge_plus_0p1 = QPushButton("+0.1")
		self.nudge_plus_0p1.setDefault(False)
		self.nudge_plus_0p1.clicked.connect(self.plus0p1)
		
		self.nudge_minus_0p1 = QPushButton("-0.1")
		self.nudge_minus_0p1.setDefault(False)
		self.nudge_minus_0p1.clicked.connect(self.minus0p1)
		
		
		
		# add our widgets
		grid.addWidget(self.list_resources(),0,0)
		grid.addWidget(self.connect,0,1)
		grid.addWidget(self.disconnect,0,2)
		grid.addWidget(self.position,0,3)
		grid.addWidget(self.set_position,0,4)
		grid.addWidget(self.current_position,1,0)
		grid.addWidget(self.nudge_minus_0p001,2,1)
		grid.addWidget(self.nudge_plus_0p001,2,2)
		grid.addWidget(self.nudge_minus_0p01,3,1)
		grid.addWidget(self.nudge_plus_0p01,3,2)
		grid.addWidget(self.nudge_minus_0p1,4,1)
		grid.addWidget(self.nudge_plus_0p1,4,2)
		
		self.group_box.setLayout(grid)

		
	def connect_state(self):
		'''Apply the connection if button is clicked'''
		if self.connect.isChecked():
			print ('Connect pressed!')
		else:
			if self.motor is None:
				try:
					self.port = self.ports.currentText()
					print ('Connecting to Zaber on:', self.port)
					self.motor = motor.Motor(port=self.port)
					self._is_connected = True
					self.get_position()
				except:
					print ('Connection failed')
			
	
	def disconnect_state(self):
		'''Close the connection if button is clicked'''
		if self.disconnect.isChecked():
			print ('Disconnect pressed!')
		else:
			print ('Disconnecting from:', self.port)
			self._is_connected = False
			
			if self.motor is not None:
				self.motor = None
				self.port = None
				self.current_position.setText('-')
				
				print ('OK')
			
	def update_position(self):
		'''Modify the position of the Zaber motor and update the GUI once new
		position setting achieved'''
		if self.motor is not None:
			try:
				p = float(self.position.toPlainText())
				if self.MIN_POSITION < p < self.MAX_POSITION:
					print ('moving to ', p)
					self.motor.move_fraction(p)
					print ('done.')
					self.current_position.setText('{:5.4f}'.format(p))
					print ('Position set to : {:}'.format(p))
			except:
				pass
	
	def get_position(self):
		'''Get the current position of the lion'''
		try:
			p = self.motor.get_position()/282624
			print ('Lion motor at : {:} nm'.format(p))
			self.current_position.setText('{:5.4f} nm'.format(p))
			self.position.setText('{:5.4f}'.format(p))
		except:
			pass
	
	def nudge_position(self, wl_delta):
		'''nudge the position by the wl_delta amount''' 
		wl = float(self.position.toPlainText()) + wl_delta
		if self.MIN_POSITION < wl < self.MAX_POSITION:
			self.position.setText('{:.3f}'.format(wl))
			self.update_position()
	
	def plus0p001(self):
		'''Increase by 0.001'''
		self.nudge_position(+0.001)
	
	def plus0p01(self):
		'''Increase by 0.01'''
		self.nudge_position(+0.01)
		
	def plus0p1(self):
		'''Increase by 0.1 nm'''
		self.nudge_position(+0.1)
	
		
	def minus0p001(self):
		'''Decrease by 0.001'''
		self.nudge_position(-0.001)
	
	def minus0p01(self):
		'''Decrease by 0.01'''
		self.nudge_position(-0.01)
		
	def minus0p1(self):
		'''Decrease by 0.1 nm'''
		self.nudge_position(-0.1)


def run():
	app = QApplication([])
	win = Window()
	win.show()
	sys.exit(app.exec_())

	

if __name__ == '__main__':
	run()