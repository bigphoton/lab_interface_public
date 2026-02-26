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
from labpy3 import lion


class Window(QMainWindow):
	'''
	This is a PyQT5 GUI interface for controlling the Sacher Lion and
	displaying the current wavelength on the screen
	'''
	
	# Timeout in ms
	TIMEOUT = 100
	A = None
	B = None
	C = None
	MIN_WAVELENGTH = None
	MAX_WAVELENGTH = None
	
	
	def __init__(self):
		super(Window, self).__init__()
		self.laser = None
		self.port = None
		
		self.initUI()
		
		
	def initUI(self):
		'''Set GUI interface parameters'''
		self.setGeometry(50, 50, 1000, 250)
		self.setWindowTitle("Sacher Lion Interface")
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
			available_ports.addItem('USB{:}'.format(i))
		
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
		
		# The wavelength reading
		self.current_wavelength = QLabel('-')
		self.current_wavelength.setStyleSheet(" font-size: 55px; font-family: Roman; qproperty-alignment: 'AlignVCenter | AlignLeft';")
		
		# The wavelength setter
		self.wavelength = QTextEdit('2050')
		self.wavelength.setGeometry(QRect(0, 0, 400, 10))
		self.wavelength.setFixedHeight(25)
		font = QFont()
		font.setPointSize(14)
		font.setBold(True)
		font.setWeight(75)
		self.wavelength.setFont(font)
		
		self.set_wavelength = QPushButton("Set wavelength (nm)")
		self.set_wavelength.setDefault(False)
		self.set_wavelength.clicked.connect(self.update_wavelength)
		
		
		'''TODO: Generate the nudge buttons with setattr pythonically'''
		# Nudge wavelength ± 0.1 nm
		self.nudge_plus_0p1nm = QPushButton("+0.1 nm")
		self.nudge_plus_0p1nm.setDefault(False)
		self.nudge_plus_0p1nm.clicked.connect(self.plus0p1)
		
		self.nudge_minus_0p1nm = QPushButton("-0.1 nm")
		self.nudge_minus_0p1nm.setDefault(False)
		self.nudge_minus_0p1nm.clicked.connect(self.minus0p1)
		
		# Nudge wavelength ± 1 nm
		self.nudge_plus_1nm = QPushButton("+1 nm")
		self.nudge_plus_1nm.setDefault(False)
		self.nudge_plus_1nm.clicked.connect(self.plus1)
		
		self.nudge_minus_1nm = QPushButton("-1 nm")
		self.nudge_minus_1nm.setDefault(False)
		self.nudge_minus_1nm.clicked.connect(self.minus1)
		
		# Nudge wavelength ± 5 nm
		self.nudge_plus_5nm = QPushButton("+5 nm")
		self.nudge_plus_5nm.setDefault(False)
		self.nudge_plus_5nm.clicked.connect(self.plus5)
		
		self.nudge_minus_5nm = QPushButton("-5 nm")
		self.nudge_minus_5nm.setDefault(False)
		self.nudge_minus_5nm.clicked.connect(self.minus5)
		
		# Nudge wavelength ± 10 nm
		self.nudge_plus_10nm = QPushButton("+10 nm")
		self.nudge_plus_10nm.setDefault(False)
		self.nudge_plus_10nm.clicked.connect(self.plus10)
		
		self.nudge_minus_10nm = QPushButton("-10 nm")
		self.nudge_minus_10nm.setDefault(False)
		self.nudge_minus_10nm.clicked.connect(self.minus10)
		
		
		# add our widgets
		grid.addWidget(self.list_resources(),0,0)
		grid.addWidget(self.connect,0,1)
		grid.addWidget(self.disconnect,0,2)
		grid.addWidget(self.wavelength,0,3)
		grid.addWidget(self.set_wavelength,0,4)
		grid.addWidget(self.current_wavelength,1,0)
		grid.addWidget(self.nudge_minus_0p1nm,2,1)
		grid.addWidget(self.nudge_plus_0p1nm,2,2)
		grid.addWidget(self.nudge_minus_1nm,3,1)
		grid.addWidget(self.nudge_plus_1nm,3,2)
		grid.addWidget(self.nudge_minus_5nm,4,1)
		grid.addWidget(self.nudge_plus_5nm,4,2)
		grid.addWidget(self.nudge_minus_10nm,5,1)
		grid.addWidget(self.nudge_plus_10nm,5,2)
		
		self.group_box.setLayout(grid)

		
	def connect_state(self):
		'''Apply the connection to powermeter if button is clicked'''
		if self.connect.isChecked():
			print ('Connect pressed!')
		else:
			if self.laser is None:
				try:
					self.port = self.ports.currentText()
					print ('Connecting to Lion on:', self.port)
					self.laser = lion.LionMotor(port=self.port.encode())
					self._is_connected = True
					self.get_wavelength()
					self.A, self.B, self.C, self.MIN_WAVELENGTH, \
					 		self.MAX_WAVELENGTH = self.laser.read_calc_parameters()
				except:
					print ('Connection failed')
			
	
	def disconnect_state(self):
		'''Close the connection to powermeter if button is clicked'''
		if self.disconnect.isChecked():
			print ('Disconnect pressed!')
		else:
			print ('Disconnecting from:', self.port)
			self._is_connected = False
			
			if self.laser is not None:
				self.laser.__del__()
				self.laser = None
				self.port = None
				self.current_wavelength.setText('-')
				
				print ('OK')
			
	def update_wavelength(self):
		'''Modify the wavelenght of the Lion laser and update the GUI once new
		wavelength setting achieved'''
		if self.laser is not None:
			try:
				wl = float(self.wavelength.toPlainText())
				if self.MIN_WAVELENGTH < wl < self.MAX_WAVELENGTH:
					print ('moving to ', wl, 'nm')
					self.laser.wavelength = wl
					print ('done.')
					self.current_wavelength.setText('{:8.3f} nm'.format(wl))
					print ('Wavelength set to : {:} nm'.format(wl))
			except:
				pass
	
	def get_wavelength(self):
		'''Get the current wavelength of the lion'''
		try:
			wl = self.laser.wavelength
			print ('Lion motor at : {:} nm'.format(wl))
			self.current_wavelength.setText('{:8.3f} nm'.format(wl))
			self.wavelength.setText('{:.3f}'.format(self.laser.wavelength))
		except:
			pass
	
	def nudge_wavelength(self, wl_delta):
		'''nudge the wavelength by the wl_delta amount''' 
		wl = float(self.wavelength.toPlainText()) + wl_delta
		if self.MIN_WAVELENGTH < wl < self.MAX_WAVELENGTH:
			self.wavelength.setText('{:.3f}'.format(wl))
			self.update_wavelength()
	
	def plus0p1(self):
		'''Increase by 0.1 nm'''
		self.nudge_wavelength(+0.1)
	
	def plus1(self):
		'''Increase by 1 nm'''
		self.nudge_wavelength(+1)
		
	def plus5(self):
		'''Increase by 5 nm'''
		self.nudge_wavelength(+5)
	
	def plus10(self):
		'''Increase by 5 nm'''
		self.nudge_wavelength(+10)
		
	def minus0p1(self):
		'''Increase by 0.1 nm'''
		self.nudge_wavelength(-0.1)
	
	def minus1(self):
		'''Increase by 1 nm'''
		self.nudge_wavelength(-1)
		
	def minus5(self):
		'''Increase by 5 nm'''
		self.nudge_wavelength(-5)
	
	def minus10(self):
		'''Increase by 5 nm'''
		self.nudge_wavelength(-10)


def run():
	app = QApplication([])
	win = Window()
	win.show()
	sys.exit(app.exec_())

	

if __name__ == '__main__':
	run()