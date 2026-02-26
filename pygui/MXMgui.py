# -*- coding: utf-8 -*-
'''
Created on 14 July 2021
        
@author: Dominic Sulway
'''

import sys
import qontrol
import pyvisa
from PyQt5.QtWidgets import QTextEdit, QComboBox, QMainWindow, QApplication, QWidget, QPushButton, QGridLayout, QVBoxLayout, QHBoxLayout, QLabel, QMessageBox, QLineEdit, QScrollBar
from PyQt5.QtCore import QRect
from PyQt5.QtGui import QDoubleValidator, QIntValidator
from PyQt5.Qt import Qt


class Window(QWidget):
	def __init__(self):
		super().__init__()

		self.qontrol_system = None
		self.port = None

		self.initUI()

	def initUI(self):  

		self.setWindowTitle('Qontrol MXMotor GUI')
		self.layout()

	def list_resources(self):
		available_ports = QComboBox()
		available_ports.setGeometry(QRect(0, 0, 200, 10))
		rm = pyvisa.ResourceManager()
		res = rm.list_resources()
		r_stripped = []
		for r in res:
			r_strip = r.lstrip('ASRL')
			r_strip = r_strip.rstrip('::INSTR')
			r_stripped.append(r_strip)
		for i in range(len(r_stripped)):
		    available_ports.addItem('{}'.format(r_stripped[i]))

		self.ports = available_ports
		return self.ports

	def layout(self):

		# Initialise grid layout for our GUI
		grid = QGridLayout()
		self.setLayout(grid)
		self.int_mode = QIntValidator(0, 32)
		self.int_ustep = QIntValidator(0, 8)
		self.double = QDoubleValidator()

        # Create connect and disconnect buttons
		self.connect = QPushButton("Connect")
		self.connect.setDefault(False)
		self.connect.clicked.connect(self.connect_state)

		self.disconnect = QPushButton("Disconnect")
		self.disconnect.setDefault(False)
		self.disconnect.clicked.connect(self.disconnect_state)

		# Global settings
		self.current_MODE = QLabel('{} = ?'.format('MODE'))
		self.MODE = QLineEdit()
		self.MODE.setValidator(self.int_mode)
		self.MODE.setFocusPolicy(Qt.ClickFocus)
		self.set_MODE = QPushButton('Set {}'.format('MODE'))
		self.set_MODE.setFocusPolicy(Qt.ClickFocus)
		self.set_MODE.setDefault(False)
		self.set_MODE.clicked.connect(self.update_MODE)

		self.current_USTEP = QLabel('{} = ?'.format('USTEP'))
		self.USTEP = QLineEdit()
		self.USTEP.setValidator(self.int_ustep)
		self.USTEP.setFocusPolicy(Qt.ClickFocus)
		self.set_USTEP = QPushButton('Set {}'.format('USTEP'))
		self.set_USTEP.setFocusPolicy(Qt.ClickFocus)
		self.set_USTEP.setDefault(False)
		self.set_USTEP.clicked.connect(self.update_USTEP)

		self.current_VMAX = QLabel('{} = ?'.format('VMAX'))
		self.VMAX = QLineEdit()
		self.VMAX.setValidator(self.double)
		self.VMAX.setFocusPolicy(Qt.ClickFocus)
		self.set_VMAX = QPushButton('Set {}'.format('VMAX'))
		self.set_VMAX.setFocusPolicy(Qt.ClickFocus)
		self.set_VMAX.setDefault(False)
		self.set_VMAX.clicked.connect(self.update_VMAX)

		self.current_IMAX = QLabel('{} = ?'.format('IMAX'))
		self.IMAX = QLineEdit()
		self.IMAX.setValidator(self.double)
		self.IMAX.setFocusPolicy(Qt.ClickFocus)
		self.set_IMAX = QPushButton('Set {}'.format('IMAX'))
		self.set_IMAX.setFocusPolicy(Qt.ClickFocus)
		self.set_IMAX.setDefault(False)
		self.set_IMAX.clicked.connect(self.update_IMAX)

		# Angular settings
		self.current_THETAX = QLabel('{} = ?'.format('ROLL'))
		self.THETAX = QLineEdit()
		self.THETAX.setValidator(self.double)
		self.THETAX.setFocusPolicy(Qt.ClickFocus)
		self.set_THETAX = QPushButton('Set {}'.format('ROLL'))
		self.set_THETAX.setFocusPolicy(Qt.ClickFocus)
		self.set_THETAX.setDefault(False)
		self.set_THETAX.clicked.connect(self.update_THETAX)

		self.current_THETAY = QLabel('{} = ?'.format('PITCH'))
		self.THETAY = QLineEdit()
		self.THETAY.setValidator(self.double)
		self.THETAY.setFocusPolicy(Qt.ClickFocus)
		self.set_THETAY = QPushButton('Set {}'.format('PITCH'))
		self.set_THETAY.setFocusPolicy(Qt.ClickFocus)
		self.set_THETAY.setDefault(False)
		self.set_THETAY.clicked.connect(self.update_THETAY)

		self.current_THETAZ = QLabel('{} = ?'.format('YAW'))
		self.THETAZ= QLineEdit()
		self.THETAZ.setValidator(self.double)
		self.THETAZ.setFocusPolicy(Qt.ClickFocus)
		self.set_THETAZ = QPushButton('Set {}'.format('YAW'))
		self.set_THETAZ.setFocusPolicy(Qt.ClickFocus)
		self.set_THETAZ.setDefault(False)
		self.set_THETAZ.clicked.connect(self.update_THETAZ)

		# XYZ settings
		self.current_X = QLabel('{} = ?'.format('X'))
		self.X = QLineEdit()
		self.X.setValidator(self.double)
		self.X.setFocusPolicy(Qt.ClickFocus)
		self.set_X = QPushButton('Set {}'.format('X'))
		self.set_X.setFocusPolicy(Qt.ClickFocus)
		self.set_X.setDefault(False)
		self.set_X.clicked.connect(self.update_X)

		self.current_Y = QLabel('{} = ?'.format('Y'))
		self.Y = QLineEdit()
		self.Y.setValidator(self.double)
		self.Y.setFocusPolicy(Qt.ClickFocus)
		self.set_Y = QPushButton('Set {}'.format('Y'))
		self.set_Y.setFocusPolicy(Qt.ClickFocus)
		self.set_Y.setDefault(False)
		self.set_Y.clicked.connect(self.update_Y)

		self.current_Z = QLabel('{} = ?'.format('Z'))
		self.Z = QLineEdit()
		self.Z.setValidator(self.double)
		self.Z.setFocusPolicy(Qt.ClickFocus)
		self.set_Z = QPushButton('Set {}'.format('Z'))
		self.set_Z.setFocusPolicy(Qt.ClickFocus)
		self.set_Z.setDefault(False)
		self.set_Z.clicked.connect(self.update_Z)

		self.current_X_step = QLabel('{} = ?'.format('X step'))
		self.X_step = QLineEdit()
		self.X_step.setValidator(self.double)
		self.X_step.setFocusPolicy(Qt.ClickFocus)
		self.set_X_step = QPushButton('Set {}'.format('X step'))
		self.set_X_step.setFocusPolicy(Qt.ClickFocus)
		self.set_X_step.setDefault(False)
		self.set_X_step.clicked.connect(self.update_X_step)

		self.current_Y_step = QLabel('{} = ?'.format('Y step'))
		self.Y_step = QLineEdit()
		self.Y_step.setValidator(self.double)
		self.Y_step.setFocusPolicy(Qt.ClickFocus)
		self.set_Y_step = QPushButton('Set {}'.format('Y step'))
		self.set_Y_step.setFocusPolicy(Qt.ClickFocus)
		self.set_Y_step.setDefault(False)
		self.set_Y_step.clicked.connect(self.update_Y_step)

		self.current_Z_step = QLabel('{} = ?'.format('Z step'))
		self.Z_step = QLineEdit()
		self.Z_step.setValidator(self.double)
		self.Z_step.setFocusPolicy(Qt.ClickFocus)
		self.set_Z_step = QPushButton('Set {}'.format('Z step'))
		self.set_Z_step.setFocusPolicy(Qt.ClickFocus)
		self.set_Z_step.setDefault(False)
		self.set_Z_step.clicked.connect(self.update_Z_step)

		# Add all widgets to our grid layout
		grid.addWidget(self.list_resources(), 0, 0)
		grid.addWidget(self.connect, 0, 1)
		grid.addWidget(self.disconnect, 0, 2)

		grid.addWidget(QLabel('Global Settings'), 1, 0)

		grid.addWidget(self.current_MODE, 2, 0)
		grid.addWidget(self.MODE, 2, 1)
		grid.addWidget(self.set_MODE, 2, 2)

		grid.addWidget(self.current_USTEP, 3, 0)
		grid.addWidget(self.USTEP, 3, 1)
		grid.addWidget(self.set_USTEP, 3, 2)

		grid.addWidget(self.current_VMAX, 4, 0)
		grid.addWidget(self.VMAX, 4, 1)
		grid.addWidget(self.set_VMAX, 4, 2)

		grid.addWidget(self.current_IMAX, 5, 0)
		grid.addWidget(self.IMAX, 5, 1)
		grid.addWidget(self.set_IMAX, 5, 2)

		grid.addWidget(QLabel('Angle Settings'), 1, 3)		

		grid.addWidget(self.current_THETAX, 2, 3)
		grid.addWidget(self.THETAX, 2, 4)
		grid.addWidget(self.set_THETAX, 2, 5)

		grid.addWidget(self.current_THETAY, 3, 3)
		grid.addWidget(self.THETAY, 3, 4)
		grid.addWidget(self.set_THETAY, 3, 5)

		grid.addWidget(self.current_THETAZ, 4, 3)
		grid.addWidget(self.THETAZ, 4, 4)
		grid.addWidget(self.set_THETAZ, 4, 5)

		grid.addWidget(QLabel('XYZ Settings'), 6, 0)

		grid.addWidget(self.current_X, 7, 0)
		grid.addWidget(self.X, 7, 1)
		grid.addWidget(self.set_X, 7, 2)

		grid.addWidget(self.current_Y, 8, 0)
		grid.addWidget(self.Y, 8, 1)
		grid.addWidget(self.set_Y, 8, 2)

		grid.addWidget(self.current_Z, 9, 0)
		grid.addWidget(self.Z, 9, 1)
		grid.addWidget(self.set_Z, 9, 2)

		grid.addWidget(self.current_X_step, 7, 3)
		grid.addWidget(self.X_step, 7, 4)
		grid.addWidget(self.set_X_step, 7, 5)

		grid.addWidget(self.current_Y_step, 8, 3)
		grid.addWidget(self.Y_step, 8, 4)
		grid.addWidget(self.set_Y_step, 8, 5)
 
		grid.addWidget(self.current_Z_step, 9, 3)
		grid.addWidget(self.Z_step, 9, 4)
		grid.addWidget(self.set_Z_step, 9, 5)
 
		self.show()

	def connect_state(self):
		if self.connect.isChecked():
			print ('Connect pressed!')
		else:
			if self.qontrol_system is None:
				try:
					self.port = self.ports.currentText()
					print(self.port)
					print ('Connecting to Qontrol System on:', self.port)
					self.qontrol_system = qontrol.MXMotor(serial_port_name=self.port)
					self._is_connected = True
					self.get_MODE()
					self.get_USTEP()
					self.get_VMAX()
					self.get_IMAX()
					self.get_THETAX()
					self.get_THETAY()
					self.get_THETAZ()
					self.get_X()
					self.get_Y()
					self.get_Z()
				except:
					print ('Connection failed')

	def disconnect_state(self):
		if self.disconnect.isChecked():
			print ('Disconnect pressed!')
		else:
			print ('Disconnecting from:', self.port)
			self._is_connected = False

			if self.qontrol_system is not None:
				self.qontrol_system.__del__()
				self.qontrol_system = None
				self.qontrol_system = None

				print ('OK')

	def update_MODE(self):
		if self.qontrol_system is not None:
			try:
				mode = float(self.MODE.text())
				print ('Setting MODE to ', mode)
				self.qontrol_system.set_all_values('MODE', mode)
				print ('done.')
				self.current_MODE.setText('MODE = {:8.3f}'.format(self.qontrol_system.get_all_values('MODE')[0]))
				print ('MODE set to : {:}'.format(self.qontrol_system.get_all_values('MODE')[0]))
			except:
				pass

	def get_MODE(self):
		try:
			mode = int(self.qontrol_system.get_all_values('MODE')[0])
			print ('MODE set to : {:}'.format(mode))
			self.current_MODE.setText('MODE = {:}'.format(mode))
			self.MODE.setText('{:}'.format(mode))
		except:
			pass

	def update_USTEP(self):
		if self.qontrol_system is not None:
			try:
				ustep = float(self.USTEP.text())
				print ('Setting USTEP to ', ustep)
				self.qontrol_system.set_all_values('USTEP', ustep)
				print ('done.')
				self.current_USTEP.setText('USTEP = {:8.3f}'.format(self.qontrol_system.get_all_values('USTEP')[0]))
				print ('USTEP set to : {:}'.format(self.qontrol_system.get_all_values('USTEP')[0]))
			except:
				pass

	def get_USTEP(self):
		try:
			ustep = int(self.qontrol_system.get_all_values('USTEP')[0])
			print ('USTEP set to : {:}'.format(ustep))
			self.current_USTEP.setText('USTEP = {:}'.format(ustep))
			self.USTEP.setText('{:}'.format(ustep))
		except:
			pass

	def update_VMAX(self):
		if self.qontrol_system is not None:
			try:
				vmax = float(self.VMAX.text())
				print ('Setting VMAX to ', vmax, '(FSPS)')
				self.qontrol_system.set_all_values('VMAX', vmax)
				print ('done.')
				self.current_VMAX.setText('VMAX = {:8.3f} (FSPS)'.format(self.qontrol_system.get_all_values('VMAX')[0]))
				print ('VMAX set to : {:} (FSPS)'.format(self.qontrol_system.get_all_values('VMAX')[0]))
			except:
				pass

	def get_VMAX(self):
		try:
			vmax = float(self.qontrol_system.get_all_values('VMAX')[0])
			print ('VMAX set to : {:} (FSPS)'.format(vmax))
			self.current_VMAX.setText('VMAX = {:8.3f} (FSPS)'.format(vmax))
			self.VMAX.setText('{:.3f}'.format(vmax))
		except:
			pass

	def update_IMAX(self):
		if self.qontrol_system is not None:
			try:
				imax = float(self.IMAX.text())
				print ('Setting IMAX to ', imax, '(mA)')
				self.qontrol_system.set_all_values('IMAX', imax)
				print ('done.')
				self.current_IMAX.setText('IMAX = {:8.3f} (mA)'.format(self.qontrol_system.get_all_values('IMAX')[0]))
				print ('IMAX set to : {:} (mA)'.format(self.qontrol_system.get_all_values('IMAX')[0]))
			except:
				pass

	def get_IMAX(self):
		try:
			imax = float(self.qontrol_system.get_all_values('IMAX')[0])
			print ('IMAX set to : {:} (mA)'.format(imax))
			self.current_IMAX.setText('IMAX = {:8.3f} (mA)'.format(imax))
			self.IMAX.setText('{:.3f}'.format(imax))
		except:
			pass

	def update_THETAX(self):
		if self.qontrol_system is not None:
			try:
				thetax = float(self.THETAX.text())
				print ('Setting Roll to ', thetax, '(FS)')
				self.qontrol_system.set_value(ch = 3, para = 'X', new = thetax)
				self.qontrol_system.wait_until_stopped(channels = [3], timeout = 100)
				print ('done.')
				self.current_THETAX.setText('Roll = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 3, para = 'X')))
				print ('Roll set to : {:} (FS)'.format(self.qontrol_system.get_value(ch = 3, para = 'X')))
			except:
				pass

	def get_THETAX(self):
		try:
			thetax = float(self.qontrol_system.get_value(ch = 3, para = 'X'))
			print ('Roll set to : {:} (FS)'.format(thetax))
			self.current_THETAX.setText('Roll = {:8.3f} (FS)'.format(thetax))
			self.THETAX.setText('{:.3f}'.format(thetax))
		except:
			pass

	def update_THETAY(self):

		if self.qontrol_system is not None:
			try:
				thetay = float(self.THETAY.text())
				print ('Setting Pitch to ', thetay, '(FS)')
				self.qontrol_system.set_value(ch = 4, para = 'X', new = thetay)
				self.qontrol_system.wait_until_stopped(channels = [4], timeout = 100)
				print ('done.')
				self.current_THETAY.setText('Pitch = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 4, para = 'X')))
				print ('Pitch set to : {:} (FS)'.format(self.qontrol_system.get_value(ch = 4, para = 'X')))
			except:
				pass

	def get_THETAY(self):
		try:
			thetay = float(self.qontrol_system.get_value(ch = 4, para = 'X'))
			print ('Pitch set to : {:} (FS)'.format(thetay))
			self.current_THETAY.setText('Pitch = {:8.3f} (FS)'.format(thetay))
			self.THETAY.setText('{:.3f}'.format(thetay))
		except:
			pass

	def update_THETAZ(self):
		if self.qontrol_system is not None:
			try:
				thetaz = float(self.THETAZ.text())
				print ('Setting Yaw to ', thetaz, '(FS)')
				self.qontrol_system.set_value(ch = 5, para = 'X', new = thetaz)
				self.qontrol_system.wait_until_stopped(channels = [5], timeout = 100)
				print ('done.')
				self.current_THETAZ.setText('Yaw = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 5, para = 'X')))
				print ('Yaw set to : {:} (FS)'.format(self.qontrol_system.get_value(ch = 5, para = 'X')))
			except:
				pass

	def get_THETAZ(self):
		try:
			thetaz = float(self.qontrol_system.get_value(ch = 5, para = 'X'))
			print ('Yaw set to : {:} (FS)'.format(thetaz))
			self.current_THETAZ.setText('Yaw = {:8.3f} (FS)'.format(thetaz))
			self.THETAZ.setText('{:.3f}'.format(thetaz))
		except:
			pass

	def update_X(self):
		if self.qontrol_system is not None:
			try:
				x = float(self.X.text())
				print ('Setting X to ', x, '(FS)')
				self.qontrol_system.set_value(ch = 0, para = 'X', new = x)
				self.qontrol_system.wait_until_stopped(channels = [0], timeout = 100)
				print ('done.')
				self.current_X.setText('X = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 0, para = 'X')))
				print ('X set to : {:} (FS)'.format(self.qontrol_system.get_value(ch = 0, para = 'X')))
			except:
				pass

	def get_X(self):
		try:
			x = float(self.qontrol_system.get_value(ch = 0, para = 'X'))
			print ('X set to : {:} (FS)'.format(x))
			self.current_X.setText('X = {:8.3f} (FS)'.format(x))
			self.X.setText('{:.3f}'.format(x))
		except:
			pass

	def update_Y(self):
		if self.qontrol_system is not None:
			try:
				y = float(self.Y.text())
				print ('Setting Y to ', y, '(FS)')
				self.qontrol_system.set_value(ch = 1, para = 'X', new = y)
				self.qontrol_system.wait_until_stopped(channels = [1], timeout = 100)
				print ('done.')
				self.current_Y.setText('Y = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 1, para = 'X')))
				print ('Y set to : {:} (FS)'.format(self.qontrol_system.get_value(ch = 1, para = 'X')))
			except:
				pass

	def get_Y(self):
		try:
			y = float(self.qontrol_system.get_value(ch = 1, para = 'X'))
			print ('Y set to : {:} (FS)'.format(y))
			self.current_Y.setText('Y = {:8.3f} (FS)'.format(y))
			self.Y.setText('{:.3f}'.format(y))
		except:
			pass

	def update_Z(self):
		if self.qontrol_system is not None:
			try:
				z = float(self.Z.text())
				print ('Setting Z to ', z, '(FS)')
				self.qontrol_system.set_value(ch = 2, para = 'X', new = z)
				self.qontrol_system.wait_until_stopped(channels = [2], timeout = 100)
				print ('done.')
				self.current_Z.setText('Z = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 2, para = 'X')))
				print ('Z set to : {:} (FS)'.format(self.qontrol_system.get_value(ch = 2, para = 'X')))
			except:
				pass

	def get_Z(self):
		try:
			z = float(self.qontrol_system.get_value(ch = 2, para = 'X'))
			print ('Z set to : {:} (FS)'.format(z))
			self.current_Z.setText('Z = {:8.3f} (FS)'.format(z))
			self.Z.setText('{:.3f}'.format(z))
		except:
			pass

	def update_X_step(self):
		if self.qontrol_system is not None:
			try:
				self.x_step = float(self.X_step.text())
				print ('Setting X step to ', self.x_step, '(FS)')
				self.current_X_step.setText('X step = {:8.3f} (FS)'.format(self.x_step))
				self.X_step.setText('{:.3f}'.format(self.x_step))
				print ('done.')
			except:
				pass

	def update_Y_step(self):
		if self.qontrol_system is not None:
			try:
				self.y_step = float(self.Y_step.text())
				print ('Setting Y step to ', self.y_step, '(FS)')
				self.current_Y_step.setText('Y step = {:8.3f} (FS)'.format(self.y_step))
				self.Y_step.setText('{:.3f}'.format(self.y_step))
				print ('done.')
			except:
				pass

	def update_Z_step(self):
		if self.qontrol_system is not None:
			try:
				self.z_step = float(self.Z_step.text())
				print ('Setting Z step to ', self.z_step, '(FS)')
				self.current_Z_step.setText('Z step = {:8.3f} (FS)'.format(self.z_step))
				self.Z_step.setText('{:.3f}'.format(self.z_step))
				print ('done.')
			except:
				pass

	def keyPressEvent(self, event):
		self.setFocusPolicy(Qt.StrongFocus)
		if event.text() == 'p':
			x = float(self.qontrol_system.get_value(ch = 0, para = 'X'))
			self.qontrol_system.set_value(ch = 0, para = 'X', new = x + self.x_step)
			print ('Setting X to ', x + self.x_step, '(FS)')
			self.qontrol_system.wait_until_stopped(channels = [0], timeout = 100)
			self.current_X.setText('X = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 0, para = 'X')))
			self.X.setText('{:8.3f}'.format(self.qontrol_system.get_value(ch = 0, para = 'X')))
			print('Done')

		if event.text() == 'l':
			x = float(self.qontrol_system.get_value(ch = 0, para = 'X'))
			self.qontrol_system.set_value(ch = 0, para = 'X', new = x - self.x_step)
			print ('Setting X to ', x - self.x_step, '(FS)')
			self.qontrol_system.wait_until_stopped(channels = [0], timeout = 100)
			self.current_X.setText('X = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 0, para = 'X')))
			self.X.setText('{:8.3f}'.format(self.qontrol_system.get_value(ch = 0, para = 'X')))
			print('Done')

		if event.text() == 'o':
			y = float(self.qontrol_system.get_value(ch = 1, para = 'X'))
			self.qontrol_system.set_value(ch = 1, para = 'X', new = y + self.y_step)
			print ('Setting Y to ', y + self.y_step, '(FS)')
			self.qontrol_system.wait_until_stopped(channels = [1], timeout = 100)
			self.current_Y.setText('Y = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 1, para = 'X')))
			self.Y.setText('{:8.3f}'.format(self.qontrol_system.get_value(ch = 1, para = 'X')))
			print('Done')

		if event.text() == 'k':
			y = float(self.qontrol_system.get_value(ch = 1, para = 'X'))
			self.qontrol_system.set_value(ch = 1, para = 'X', new = y - self.y_step)
			print ('Setting Y to ', y - self.y_step, '(FS)')
			self.qontrol_system.wait_until_stopped(channels = [1], timeout = 100)
			self.current_Y.setText('Y = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 1, para = 'X')))
			self.Y.setText('{:8.3f}'.format(self.qontrol_system.get_value(ch = 1, para = 'X')))
			print('Done')

		if event.text() == 'i':
			z = float(self.qontrol_system.get_value(ch = 2, para = 'X'))
			self.qontrol_system.set_value(ch = 2, para = 'X', new = z + self.z_step)
			print ('Setting Z to ', z + self.z_step, '(FS)')
			self.qontrol_system.wait_until_stopped(channels = [2], timeout = 100)
			self.current_Z.setText('Z = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 2, para = 'X')))
			self.Z.setText('{:8.3f}'.format(self.qontrol_system.get_value(ch = 2, para = 'X')))
			print('Done')

		if event.text() == 'j':
			z = float(self.qontrol_system.get_value(ch = 2, para = 'X'))
			self.qontrol_system.set_value(ch = 2, para = 'X', new = z - self.z_step)
			print ('Setting Z to ', z - self.z_step, '(FS)')
			self.qontrol_system.wait_until_stopped(channels = [2], timeout = 100)
			self.current_Z.setText('Z = {:8.3f} (FS)'.format(self.qontrol_system.get_value(ch = 2, para = 'X')))
			self.Z.setText('{:8.3f}'.format(self.qontrol_system.get_value(ch = 2, para = 'X')))
			print('Done')

def run():
	app = QApplication(sys.argv)
	ex = Window()
	app.setStyle('Fusion')
	ex.show()
	sys.exit(app.exec_())

if __name__ == '__main__':
	run()