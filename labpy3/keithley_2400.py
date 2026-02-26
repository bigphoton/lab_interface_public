# -*- coding: utf-8 -*-
"""
Created on 20/08/2024

@author: ah17712, Aidan Higgins

Wrapper for Keithley 2400 Sourcemeter - wraps around pymeasure to similar functionality to the 2450
Not compatible with 2450 SMU

"""
from __future__ import print_function, division
import pyvisa, time
import numpy as np

# Using pymeasure wrapper
from pymeasure.instruments.keithley import Keithley2400

nsqi_basement_2400_resource_name = 'ASRL/dev/ttyUSB11::INSTR'  # Will change with server restarts, check for latest ttyUSB number

# Measure with Keithley 2450 Sourcemeter #
class keithley_2400(object):

    def __init__(self): 
        self.rn = 0
        self.rm = pyvisa.ResourceManager()
        # self.rm.term_chars = '\r'
        # self.rm.baud_rate = 9600
        self.inst = 0
        self.output = False
        self.ready = False


    def connect(self, resource_name=nsqi_basement_2400_resource_name):
        self.rn = resource_name
        self.reset()
        self.ready = True


    def reset(self):
        self.inst = self.rm.open_resource(self.rn)
        self.inst.baud_rate = 9600
        self.inst.read_termination = '\r'
        self.inst.write("*RST")
        # self.inst.write("*LANG SCPI")  # Should work but doesn't, not needed
        self.inst.write("OUTP 0")

    #
    def set_output(self, state):
        # TRUE for on, FALSE for off
        self.inst.write("OUTP " + str(state * 1))
        self.output = state


    def set_v(self, v):
        self.inst.write("SOUR:VOLT:LEV " + str(v))
        self.inst.write(":SOUR:FUNC VOLT")


    def set_i(self, i):
        self.inst.write(":SOUR:FUNC CURR")
        self.inst.write("SOUR:CURR:LEV " + str(i))


    def set_i_limit(self, i):
        self.inst.write("SENS:CURR:PROT " + str(i))


    def set_v_limit(self, v):
        self.inst.write("SENS:VOLT:PROT " +str(v))


    def set_i_range(self, i):
        self.inst.write("SENS:CURR:RANG " + str(i))


    def get_v(self):
        return float(self.inst.query("MEAS:VOLT?").split(',')[0])


    # def getRes(self):
    #	self.setoutput(True)
    #	R=float(self.inst.query(":MEAS:RES?"))
    #	self.setoutput(False)
    #	return R


    def get_i(self):
        return float(self.inst.query("MEAS:CURR?").split(',')[1])
    

    def set_voltage_range(self, range=None):
        # If no range is specified then set to auto
        if range is None:
            self.inst.write("SENS:VOLT:RANG:AUTO ON")
        else:
            self.inst.write("SOUR:VOLT:RANG " + str(range))


    def set_offset_calibration(self, offset_calibration_enable='ON'):
        # Enables the Ohm offset calibration used when measuring resistance
        # This mode will take a reistance measurement with current source on and then
        # another with the current source off. This is to account for thermal EMFs
        self.inst.write("SENS:VOLT:OCOM " + str(offset_calibration_enable))


    def set_voltage_unit(self, unit="V"):
        # Set the voltage unit to V or mV
        self.inst.write("SENS:VOLT:UNIT " + unit)


    def setup_resistance_source_current(self, current_source=10e-6, v_lim=5):
        self.inst.write("SENS:FUNC \"VOLT\"")
        self.set_voltage_range()  # Sets voltage range to auto
        self.set_voltage_unit("OHM")
        self.set_offset_calibration("OFF")  # Manual says to set this to ON
        self.set_i(current_source)
        self.set_v_limit(v_lim)


    def measure_resistance_source_current(self):
        resistance = self.get_v()
        return resistance
    

    def controlled_voltage_set(self, target_voltage, resistance, v_tol = 1e-3):
        """
        Voltage source function that will converge on the target voltage whilst removing the effects of cable resistance.
        Will initially set the target voltage AND ENABLE THE SMU.
        Vsupply = I*R + Vtarget
        """
        self.set_v(target_voltage)
        self.set_output(True)
        delta_v = v_tol*2
        # Need to converge on the target voltage
        while delta_v >= v_tol:
            current = self.get_i()
            old_voltage = self.get_v()
            new_voltage = target_voltage + current * resistance
            self.set_v(new_voltage)
            delta_v = abs(new_voltage - old_voltage)
            time.sleep(0.1)
            # print("delta_v: ", delta_v, 
            #       ", current:", current, 
            #       ", new_voltage:", new_voltage, 
            #       "old_voltage: ", old_voltage)


    def shutdown(self):
        self.inst.write("*RST")
        self.inst.write("OUTP 0")
        time.sleep(0.1)
        try:
            self.rm.close()
            print('Keithley sourcemeter closed.')
        except:
            print('Closing connection threw an error!')


if __name__ == '__main__':

    SMU = keithley_2400()
    SMU.connect()
    print("Successfully connected to Keithley 2400")
    time.sleep(0.1)

    # vol = SMU.get_v()
    # print("Voltage: ", vol)
    time.sleep(0.1)


    SMU.set_v(10e-3)
    time.sleep(0.1)

    SMU.set_output(True)

    time.sleep(0.1)

    vol = SMU.get_v()
    print("Voltage: ", vol)

    time.sleep(0.1)

    current = SMU.get_i()
    print("Current: ", current)

    time.sleep(0.1)

    SMU.set_output(False)


    # Do an IV sweep and plot to check device is working properly
    # import matplotlib.pyplot as plt
    # voltages = np.linspace(0, 10, 10)

    # measured_currents = []
    # measured_voltages = []

    # for v in voltages:
    #     SMU.set_v(v)
    #     time.sleep(0.1)
    #     measured_currents.append(SMU.get_i())
    #     measured_voltages.append(SMU.get_v())

    # fig, ax = plt.subplots()
    # ax.plot(measured_voltages, measured_currents)
    # ax.set_xlabel('Voltage (V)')
    # ax.set_ylabel('Current (A)')
    # ax.grid()
    # plt.show()

    
