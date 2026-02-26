# -*- coding: utf-8 -*-
"""
Created on Mon Sep 26 15:27:33 2016

@author: jk5430
Updated SC: 23/11/2021
"""
from __future__ import print_function, division
import pyvisa, time
import numpy as np

bpla_keitley_2450_resource_name = 'USB0::0x05E6::0x2450::04487877::INSTR'
wetlab_keitley_2450_resource_name = 'USB0::0x05E6::0x2450::04039710::INSTR'

# Measure with Keithley 2450 Sourcemeter #
class keithley_2450(object):

    def __init__(self): 
        self.rn = 0
        self.rm = pyvisa.ResourceManager()
        self.rm.term_chars = '\n'
        self.rm.baud_rate = 9600
        self.inst = 0
        self.buffername = "\"vbuf\""
        self.output = False
        self.ready = False


    def connect(self, resource_name=bpla_keitley_2450_resource_name, timeout=5000):
        self.rn = resource_name
        self.reset()
        self.ready = True
        self.inst.timeout = timeout  # Timeout in milliseconds


    def reset(self):
        self.inst = self.rm.open_resource(self.rn)
        self.inst.write("*RST")
        self.inst.write("*LANG SCPI")
        self.inst.write("OUTP 0")
        self.inst.write("TRACe:MAKE " + self.buffername + ", 10000")
        # You can set the buffersize to 0 to maximize the number of points
        # Minimum buffersize is 10


    def reset_buffer(self):
        # Alternatively the buffer can be changed to continuous mode
        # In continuous mode the oldest data will be overwritten if the buffer is full
        self.inst.write("TRACe:DELete " + self.buffername)
        self.inst.write("TRACe:MAKE " + self.buffername + ", 10000")


    def set_four_wire_mode(self, state):
        if state:
            self.inst.write("SENS:CURR:RSEN ON")
            self.inst.write("SENS:VOLT:RSEN ON")
        else:
            self.inst.write("SENS:CURR:RSEN OFF")
            self.inst.write("SENS:VOLT:RSEN OFF")


    def set_output(self, state):
        # TRUE for on, FALSE for off
        self.inst.write("OUTP " + str(state * 1))
        self.output = state


    def set_v(self, v):
        self.inst.write(":SOUR:FUNC VOLT")
        self.inst.write("SOUR:VOLT " + str(v))


    def set_i(self, i):
        self.inst.write(":SOUR:FUNC CURR")
        self.inst.write("SOUR:CURR " + str(i))


    def set_i_limit(self, i):
        self.inst.write("SOUR:VOLT:ILIM " + str(i))


    def set_v_limit(self, v):
        self.inst.write("SOUR:CURR:VLIM " +str(v))


    def set_i_range(self, i):
        self.inst.write("SENS:CURR:RANG " + str(i))


    def get_v(self):
        return float(self.inst.query("MEAS:VOLT? \"vbuf\",READ"))


    # def getRes(self):
    #	self.setoutput(True)
    #	R=float(self.inst.query(":MEAS:RES?"))
    #	self.setoutput(False)
    #	return R


    def get_i(self):
        return float(self.inst.query("MEAS:CURR? \"vbuf\",READ"))
    

    def set_average(self, count=10, type='REP'):
        """
        Not sure how this works wrt voltage and current sourcing
        """
        self.inst.write("SENS:AVER:COUN " + str(count))
        self.inst.write("SENS:AVER:TYPE " + type)
        self.inst.write("SENS:AVER ON")


    def clear_average(self):
        self.inst.write("SENS:AVER OFF")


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
    

    def source_v_get_i_loop(self, voltage, configure=True, current_range=None, voltage_range=None, current_limit=10e-6, repeat=10, delay=0, averages=1, leave_output_on=False, additional_delay=0):
        """

        Note, this will reset the device first!
        Uses the default buffer on the device
        You can set repeat to 0 for single measurement
        You can set averages to 1 for no averaging
        """
        if configure:
            self.inst.write("*RST")
            self.inst.write("SENSe:FUNCtion:ON 'CURR'")
            self.inst.write("SENSe:FUNCtion 'CURR'")
            self.inst.write("SENSe:CURRent:AVER:COUNT " + str(averages))
            self.inst.write("SENSe:CURRent:AVER:TCON REP")
            self.inst.write("SENSe:CURRent:AVERage ON")

            if current_range is not None:
                self.inst.write("SENSe:CURRent:RANGe " + str(current_range))
                if current_limit > current_range:
                    print("Warning: Current limit is higher than current range!")
            else:
                self.inst.write("SENSe:CURRent:RANGe:AUTO ON")
            if voltage_range is not None:
                self.inst.write("SENSe:VOLT:RANGe " + str(voltage_range))
            self.inst.write("SOURce:FUNCtion VOLT")
        self.inst.write("SOURce:VOLT " + str(voltage))
        self.inst.write("SOURce:VOLT:ILIM " + str(current_limit))
        self.inst.write("TRIGger:LOAD 'SimpleLoop', " + str(repeat) + ", " + str(delay) + ", 'defbuffer1'")
        self.inst.write("OUTPut ON")
        time.sleep(0.01)
        time.sleep(additional_delay)
        self.inst.write("INIT")  # Trigger the measurement
        self.inst.write("*WAI")  # Wait until the measurement is complete
        data = self.inst.query("TRACe:DATA? 1," + str(repeat) + ", 'defbuffer1', SOUR, READ")
        if leave_output_on == False:
            self.inst.write("OUTPut OFF")

        # Format the data
        data = data.replace('\n','')
        data = data.split(',')
        data = np.array(data).astype(float)

        voltages = data[0::2]
        currents = data[1::2]

        return voltages, currents, data


    def i_v_curve(self, v_start, v_end, v_steps, current_limit=10e-6, delay=0, repeats=1, range_setting='AUTO', averages=1):
        """
        Note, this will reset the device first!
        Uses the default buffer on the device
        You can set repeat to 0 for single IV curve (normal)
        You can set averages to 1 for no averaging
        """
        self.inst.write("*RST")
        self.inst.write("SENSe:FUNCtion:ON 'CURR'")
        self.inst.write("SENSe:FUNCtion 'CURR'")
        self.inst.write("SENSe:CURRent:AVER:COUNT " + str(averages))
        self.inst.write("SENSe:CURRent:AVER:TCON REP")
        self.inst.write("SENSe:CURRent:AVERage ON")
        self.inst.write("SENSe:CURRent:RANGe:AUTO ON")
        self.inst.write("SOURce:FUNCtion VOLT")
        self.inst.write("SOURce:VOLT:ILIM " + str(current_limit))
        self.inst.write("SOUR:SWE:VOLT:LIN {}, {}, {}, {}, {}, {}".format(v_start, v_end, v_steps, delay, repeats, range_setting))
        self.inst.write("OUTPut ON")
        time.sleep(0.1)
        self.inst.write("INIT")  # Trigger the measurement
        self.inst.write("*WAI")  # Wait until the measurement is complete
        data = self.inst.query("TRACe:DATA? 1," + str(v_steps*repeats) + ", 'defbuffer1', SOUR, READ")
        self.inst.write("OUTPut OFF")

        # Format the data
        data = data.replace('\n','')
        data = data.split(',')
        data = np.array(data).astype(float)

        voltages = data[0::2]
        currents = data[1::2]

        return voltages, currents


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
      
    k2450 = keithley_2450()
    k2450.connect()
    voltage = k2450.get_v()
    print(voltage)
    k2450.set_output(True)
    time.sleep(0.5)
    current = k2450.get_i()
    print(current)
    k2450.shutdown()