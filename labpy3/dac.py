# DAS 28/11/2021
# Script for connecting to, and sending commands to the photoonspot detector bias DAC

from numpy import array, nan, linspace
from time import sleep, time
from pyftdi.ftdi import Ftdi
# from traits.api import Float
from pyftdi import spi

class DAC(object):

    min_current = 0.0 # Absolute min is -250
    max_current = 20.0 # Absolute max is 250
    address = 'ftdi://ftdi:232h:1/1'
    offset_voltage = 0.02
    max_voltage = 5.0
    series_resistance = 10.0e3

    channelnamemap = {
        '1A':8,
        '1B':7,
        '2A':6,
        '2B':5,
    }

    def __init__(self, verbose=True):
        # Connect to device
        Ftdi.show_devices()
        print('Attempting to connect to device at address:', self.address)
        sp = spi.SpiController()
        sp.configure(self.address)
        self.dac = sp.get_port(cs=0, freq=1E6, mode=0)
        self.verbose = verbose

    def setDAC(self, current_value, channel_name):
        # Protect against incorrect channel selection
        if channel_name in list(self.channelnamemap.keys()):
            channel = self.channelnamemap[channel_name]
            if self.verbose:    
                print('Channel name {} corresponding to channel number {} selected'.format(channel_name, channel))
        else:
            print('Inappropriate channel name. Options are 1A, 1B, 2A, 2B. Terminating')
            return 

        # OVP
        if current_value > self.max_current:
            print('Max allowed current is {}uA. Setting current to {}uA'.format(self.max_current, self.max_current))
            current_value = self.max_current
        elif current_value < self.min_current:
            print('Min allowed current is {}uA. Setting current to {}uA'.format(self.min_current, self.min_current))
            current_value = self.min_current

        # Convert to voltage (V) with series resistance (ohms) and current (uA)
        voltage_out = current_value*self.series_resistance*1e-6
        # Further OVP
        if voltage_out > self.max_voltage - self.offset_voltage:
            voltage_out = self.max_voltage - self.offset_voltage
        elif voltage_out < -self.offset_voltage:
            voltage_out = -self.offset_voltage

        # Convert the voltage out to a DAC readable string. Also DAC overflow protection 
        dac_val = round(65535*(voltage_out+self.offset_voltage)/self.max_voltage)
        if dac_val > 65535:
            dac_val = 65535
        elif dac_val < 0:
            dac_val = 0
        dac_int = (3 << 20) + (channel-1 << 16) + dac_val
        dac_str = dac_int.to_bytes(3, 'big')
        if self.verbose:
            print('Channel={}, A={}uA, V={}V, R={}Ohms, DAC_val={}, DAC_int={}, DAC_str={}'.format(channel, current_value, voltage_out, self.series_resistance, dac_val, dac_int, dac_str))
        self.dac.write(dac_str)
        sleep(0.01)

if __name__ == "__main__":
    dac = DAC()
    # currents = linspace(0.0, 20.0, 20)
    # for c in currents:
    dac.setDAC(4.0, '1A')
    dac.setDAC(4.0, '1B')
        # sleep(2)
