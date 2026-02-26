"""
Wrapper for Agilent E8634A PNA (borrowed from Martin Cryan, QB 0.42)

Requires Keysight Visa drivers to be installed.

Class PNA wraps around the Agilent PNA using pvisa and SCPI commands
Class PNA_trace wraps around an individual trace on the PNA.

"""
# Need to ensure the correct VISA driver is installed for the instrument

import gpib_ctypes
gpib_ctypes.gpib.gpib._load_lib("/usr/local/lib/libgpib.so")

import pyvisa as visa
import time
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import os
import time


class PNA():
    def __init__(self, address='GPIB0::16::INSTR', 
                 keysight_visa_path="/usr/lib/x86_64-linux-gnu/libiovisa.so",
                 verbose=True):
        self.verbose = verbose
        self.rm = visa.ResourceManager(keysight_visa_path)
        self.instr = self.rm.open_resource(address)

        if self.verbose:
            print("Succesfully Connected to: ", self.instr.query("*IDN?"))

        self.instr.timeout = 20e3  # 20 seconds, for long sweeps (might need adjusting or making dynamic)
        self.reset()
        self.traces = []  # List of PNA_trace objects

    def reset(self):
        self.instr.write("SYST:FPRESET")
        self.instr.write('DISP:WIND1:STATE ON')

    def make_traces(self, trace_names=["CH1_S11", "CH1_S21", "CH1_S12", "CH1_S22"], 
                    s_params=["S11", "S21", "S12", "S22"]):
        trace_index = 1
        for trace_name, s_param in zip(trace_names, s_params):
            self.traces.append(PNA_trace(self.instr, trace_name, s_param, trace_index))
            trace_index += 1
        self.instr.write("INIT:CONT OFF")  # Turn off continuous sweep

    def set_frequency_sweep(self, start_freq, stop_freq, num_points, power=-17):
        self.instr.write("SENS1:FREQ:STAR {0}".format(start_freq))
        self.instr.write("SENS1:FREQ:STOP {0}".format(stop_freq))
        self.instr.write("SENS1:SWE:POIN {0}".format(num_points))
        self.instr.write("SOUR:POW1 {0}".format(power))


    def set_calibration(self, kit="59FE75C5-60A7-4860-8790-005F73138D41"):
        """
        Sets a saved calkit on the PNA using the GUID string of the calkit.
        GUID is of form {xxxxxxxxxxx}, just enter xxxx into the function.


        Default is the "BPLA_AH_5GHz_bulkhead" calkit.
        """
        self.instr.write("SENS:CORR:CSET:GUID '{{{0}}}'".format(kit))


    def perform_sweep(self):
        # Take a sweep
        start_time = time.time()

        self.instr.write("INIT:IMM; *WAI")

        # THIS IS NOT BLOCKING!?

        # Check if PNA is done
        while int(self.instr.query("*OPC?")) == 0:  # Will return 0 when the PNA is done
            time.sleep(0.1)
        end_time = time.time()

        if self.verbose:
            print("PNA Sweep time: ", end_time - start_time)


    def get_s2p(self, filename, format='NI'):
        self.instr.write("MMEM:STOR:TRAC:FORM:SNP {0}".format(format)) # Sets the format to Real Imaginary
        self.instr.write("MMEM:STOR 'BPL_data.s2p'")  # Makes a local s2p file on the PNA
        s2p_file = self.instr.query("MMEM:TRAN? 'BPL_data.s2p'")  # Retrieves the s2p file

        with open(filename, 'w') as f:
            f.write(s2p_file)


class PNA_trace():
    def __init__(self, pna_instr, trace_name='CH1_S21', s_param='S21', trace_index=0):
        self.pna_instr = pna_instr
        self.trace_name = trace_name
        self.s_param = s_param
        self.trace_index = trace_index  

        self.pna_instr.write("CALC:PAR:DEF '{0}', {1}".format(self.trace_name, self.s_param))
        self.pna_instr.write("DISP:WIND1:TRAC{0}:FEED '{1}'".format(self.trace_index, self.trace_name))


if __name__ == '__main__':
    pna = PNA()
    print("Succesfully connected to PNA")
    print(pna.instr.query('*IDN?'))


    pna.make_traces()
    print("Succesfully made traces: " + str([trace.trace_name for trace in pna.traces]))

    pna.set_calibration()  # Sets the default calibration
    print("Succesfully set calibration.")

    # pna.set_frequency_sweep(45e6, 5e9, 6401, power=-17)

    pna.perform_sweep()

    dir = os.path.expanduser("/home/ah17712/test.s2p")
    pna.get_s2p(dir)

    print("Succesfully saved s2p file to: " + dir)

    pna.instr.close()