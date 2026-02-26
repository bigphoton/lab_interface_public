# Author: Jake Biele
# Reformatted by Aidan Higgins ah17712

import pyvisa as visa
from collections import OrderedDict
import numpy as np
import pandas as pd
# from labpy3 import  fig
import time
from time import sleep
import os

# Changed this port as it was adjusted in the fieldfox settings. By bs17411
DEFAULT_PORT = 'TCPIP0::192.168.0.1::INSTR'

'''Need to correct the IP in the string above each time the SA is turned on and connected.
    This can be found by following System -> System Configuration -> More -> LAN on the SA.'''

class SpectrumAnalyser(object):
    
    def __init__(self, port = DEFAULT_PORT, timeout_ms = 12000):
        
        print ('Searching for devices...')
        rm = visa.ResourceManager()
        
        self.instr = rm.open_resource(port)
        print ('Device identifies as {:}'.format(self.instr.query('*IDN?')))
        
        self.instr.timeout = timeout_ms
        
        # Clear the event status registers and empty the error queue
        self.instr.write("*CLS")
        
        # Query identification string *IDN?
        self.instr.write("*IDN?")
        
        print (self.instr.read())
        
        # Error Check
        print (self.error_check())

        self.s_param = 'S21'
        self.averages=1

    
    def error_check(self):
        # Error Checker
        myError = []
        ErrorList = self.instr.query("SYST:ERR?").split(',')
        Error = ErrorList[0]
    
        if int(Error) == 0:
    
            print ("+0, No Error!")
    
        else:
    
         while int(Error)!=0:
    
            print ("Error #: " + ErrorList[0])
            print ("Error Description: " + ErrorList[1])
    
            myError.append(ErrorList[0])
            myError.append(ErrorList[1])
    
            ErrorList = self.instr.query("SYST:ERR?").split(',')
    
            Error = ErrorList[0]
            myError = list(myError)
    
        return myError
    

    def get_state(self):
        return self.instr.query('*OPC?')
    

    def set_SA(self):
        self.instr.write("INST:SEL 'SA'")
        self.get_state()
        return 
        

    def set_NA(self):
        self.instr.write("INST:SEL 'NA'")
        self.get_state()
        return


    def get_number_of_points(self):
        points = self.instr.query("SENS:SWE:POIN?")
        return float(points)
    

    def get_start_frequency(self):
        start = self.instr.query("SENS:FREQ:START?")
        return float(start)
    

    def set_start_frequency(self, frequency):
        self.instr.write("SENS:FREQ:START {}".format(frequency))
        return self.get_start_frequency()


    def get_stop_frequency(self):
        stop = self.instr.query("SENS:FREQ:STOP?")
        return float(stop)


    def set_stop_frequency(self, frequency):
        self.instr.write("SENS:FREQ:STOP {}".format(frequency))
        return self.get_stop_frequency()


    def get_frequencies(self):
        return np.linspace(self.get_start_frequency(), self.get_stop_frequency(), int(self.get_number_of_points()))


    def set_trigger_mode(self, continuous=False):
        # Set to single sweep
        # continuous = False for single sweep, True for continuous
        self.instr.write("INIT:CONT {}".format(1 if continuous else 0))


    def set_averaging(self, averages=1):
        """
        Sets the number of averages that the FieldFox will take
        INIT:IMM must be called per number of averages
        """
        self.averages = averages
        self.instr.write("SENS:AVER:COUN {}".format(averages))


    def get_bandwidths(self):
        self.instr.write("SENS:BAND:RES?")
        res = self.instr.read()
        self.instr.write("SENS:BAND:VID?")
        vid = self.instr.read()
        return float(res), float(vid)
    

    def get_sweeptime(self):
        time = self.instr.query("SENS:SWE:MTIM?")
        return float(time)
        

    def get_y_value(self, x_value, marker_index=1):
        """
        Ensure the data is correct before taking marker data
        """
        self.instr.write("CALC:MARK{}:X {}".format(marker_index, x_value))
        y_value = self.instr.query("CALC:MARK{}:Y?".format(marker_index))
        return float(y_value)


    def set_SA_settings(self, start_freq = 0, stop_freq = 100e6, points = 1001, res_bw = 'auto', vid_bw = 'auto'):
        """
        Set the SA settings for a sweep
        """
        self.set_start_frequency(start_freq)
        self.set_stop_frequency(stop_freq)
        self.instr.write("SENS:SWE:POIN {}".format(points))

        if res_bw == 'auto':
            self.instr.write("SENS:BAND:RES:AUTO ON")
        else:
            self.instr.write("SENS:BAND:RES {}".format(res_bw))

        if vid_bw == 'auto':
            self.instr.write("SENS:BAND:VID:AUTO ON")
        else:
            self.instr.write("SENS:BAND:VID {}".format(vid_bw))
        
        # Set trigger mode to single
        self.set_trigger_mode()
        
        print ('SA Settings set!')


    def set_NA_settings(self, start_freq = 2e6, stop_freq = 100e6, points = 1001, averages=1, res_bw = 'auto', vid_bw = 'auto'):
        """
        Set the NA settings for a sweep
        2MHz is minimum start frequency.
        """
        self.set_start_frequency(start_freq)
        self.set_stop_frequency(stop_freq)
        self.instr.write("SENS:SWE:POIN {}".format(points))

        # if res_bw == 'auto':
        #     self.instr.write("SENS:BAND:RES:AUTO ON")
        # else:
        #     self.instr.write("SENS:BAND:RES {}".format(res_bw))

        # if vid_bw == 'auto':
        #     self.instr.write("SENS:BAND:VID:AUTO ON")
        # else:
        #     self.instr.write("SENS:BAND:VID {}".format(vid_bw))
        
        # Set trigger mode to single
        self.set_trigger_mode()
        
        print ('NA Settings set!')


    def set_s_param(self, s_param='S21', trace=1):
        """
        Set the S-parameter to be measured
        Our fieldfox can only do S11 and S21 (there is no source on port 2)
        """
        if s_param in ['S11', 'S21']:
            self.instr.write("CALC:PAR{}:DEF {}".format(trace, s_param))
            print ('S-Parameter set to {} for trace {}'.format(s_param, trace))
            self.s_param = s_param
        else:
            raise ValueError("Invalid S-parameter. Must be one of: 'S11', 'S21'")


    def take_sweep(self):
        # Need to take a sweep per average
        # TODO: Check if the first sweep will clear the buffer
        if self.averages > 1:
            for _ in range(self.averages):
                self.instr.write("INIT:IMM;*OPC")  # Take a sweep and wait for it to complete
                while self.instr.query('*OPC?') != '1':
                    pass
            else:
                self.instr.write("INIT:IMM;*OPC")  # Take a sweep and wait for it to complete



    def set_data_type(self, data_type='ASCII'):
        self.instr.write("FORM:DATA {}".format(data_type))


    def get_fdata(self):
        """
        Data in the current display format
        """
        fdata = self.instr.query_ascii_values("CALC:DATA:FDATA?")

        # TODO: Write way to get data in raw binary format as it is much faster
        return fdata


    def get_sdata(self):
        """
        Raw (non-formatted) complex data. TODO: Check if this is always complex or requires previous formatting
        """
        sdata = self.instr.query_ascii_values("CALC:DATA:SDATA?")
        return sdata


    def acquire_trace(self):
        
        # Wait for full sweep:
        seconds = self.get_sweeptime()
        print(seconds)
        buffer = 10
        time.sleep(seconds+buffer)
        
        # Setup stimulus array
        start = self.get_start_frequency()
        stop = self.get_stop_frequency()

        points = self.get_number_of_points()
        Array = np.linspace(start, stop, int(points))
        # Trigger
        
        # Acquire data
        SA_Trace_Data =  self.instr.query("TRACE:DATA?")
        self.get_state()
        
        SA_Trace_Data_Array = SA_Trace_Data.split(",")
        SA_Trace_Data_Array = [float(i) for i in SA_Trace_Data_Array]
        
        print('Acquire Complete!')
        
        return Array.tolist(), SA_Trace_Data_Array


    def plot_trace(self, filename = '', metadata_kvps = {}):
        
        X, Y = self.acquire_trace()

        plot = fig.fig(X, Y)
        plot.x_label = 'Frequency (Hz)'
        plot.y_label = 'Amplitude (dBm)'
        
        if filename:
            plot.plot(target = 'file',
                      filename = filename if filename.endswith('.pdf') else filename + '.pdf')
            
            metadata = OrderedDict()
            metadata.update(metadata_kvps)
            
            res, vid = self.get_bandwidths()
             
            metadata['Resolution bandwidth'] = res
            metadata['Video bandwidth'] = vid
            
            data = [X] + [Y]
            csv_data = []
            for line in zip(*data):
                csv_data.append(line)
                
            fig.write_to_csv(csv_data,
                             filename = filename if filename.endswith('.csv') else filename + '.csv',
                             metadata_kvps = metadata,
                             top_labels = ['Frequency'] + ['Amplitude (dBm)']
                             )    
            
        else:
            plot.plot(target = 'screen')
        
        print ('done')
        

    def get_complex_data(self):
        data = self.get_sdata()
        real = np.array(data[::2])
        imag = np.array(data[1::2])
        freq = self.get_frequencies()
        mag_linear = np.sqrt(real**2 + imag**2)
        mag = 20 * np.log10(mag_linear)
        phase = np.arctan2(imag, real)
        df = pd.DataFrame({'freq': freq, 'real': real, 'imag': imag, 'mag_linear': mag_linear, 'mag': mag, 'phase': phase})
        return df


    def get_s_param_data_and_save(self, filepath=None, s_param='S21', skip_settings=False):
        # Deprecated
        if filepath is None:
            print("No filepath provided! Please provide one!")
            return

        if not skip_settings:
            self.set_NA_settings()
            self.set_s_param(s_param)
            self.set_trigger_mode()
            self.set_data_type()

        self.take_sweep()
        fdata = self.get_fdata()
        frequency = np.linspace(self.get_start_frequency(), self.get_stop_frequency(), int(self.get_number_of_points()))

        df = pd.DataFrame({'frequency': frequency, self.s_param: fdata})
        df.to_csv(filepath, index=False)


    def __del__(self):
        
        self.instr.clear()
        self.instr.close()
        

if __name__ == '__main__':

    SA = SpectrumAnalyser()
   
    SA.plot_trace(filename="/home/ah17712/Dropbox/SWIR/Experiments/CRYO_KERR/kerr_modulator_first")
    
