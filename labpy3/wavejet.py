import serial, visa, time, os
import fig
from collections import OrderedDict
import numpy as np
import matplotlib.pyplot as plt


class Wavejet(object):
    
    def __init__(self, port='COM37'):
        self.rm = visa.ResourceManager()
        self.instr = 0
        self.rn = 0
        self.rn = port
        self.instr = self.rm.open_resource(self.rn)
        
        self.instr.timeout = 5000 # timeout in ms
        
        ## Initialise instrument parameters ##
        setup = self.get_setup()
        self.setup = self.setup_to_dict(setup)

        ## Set memory length for data acquisition
        memory_length = self.setup['Acquisition']['Memory Length']
        self.set_data_length(memory_length)
#         print ('memory length:',memory_length)
        
        # set default channel
        self.channel = self.get_channel()
    
    def trigger(self):
        '''Perform single trigger event'''
        self.instr.write('*TRG')
    
    def reset(self):
        '''Reset the oscilloscope'''
        self.instr.write('*RST')
        time.sleep(0.5)
    
    def clear_status(self):
        self.instr.write('*CLS')
        
    def clear_status_register(self):
        '''Read and Clear Event Status Register'''
        self.instr.query('*ESR?')
        time.sleep(0.5)
    
    def get_setup(self):
        '''Get the oscilloscope trace setup'''
        return str(self.instr.query('DTINF?'))
    
    def get_data_length(self):
        '''Get number of points being requested for waveform data'''
        return int(self.instr.query('DTPOINTS?'))
    
    def set_data_length(self, points):
        '''Set number of points to be requested for waveform data'''
        self.instr.write('DTPOINTS {:}'.format(points))
        self.memory_length = points
    
    def setup_to_dict(self, setup):
        '''Convert setup string to a dictionary'''
        str_list = setup.split(',')
        scope_params = OrderedDict()
        
        dkey = 'System'
        scope_params[dkey] = OrderedDict()
        
        for s in str_list:
            if '[' not in s:
                key, value = s.split('=')            
                key, value = key.strip(), value.strip()
                scope_params[dkey][key] = value
            else:
                dkey, value = s.strip()[1:-1], OrderedDict()
                scope_params[dkey] = value
            
        return scope_params
        
            
    def get_channel(self):
        '''Get the active oscilloscope channel'''
        chan = str(self.instr.query('WAVESRC?'))
        return int(chan[-2])
    
    def set_channel(self, channel):
        '''Set the active oscilloscope channel'''
        if channel not in [1,2,3,4]:
            raise TypeError('Channel value of %s is not in the valid integer range 1-4' % channel)
        
        if self.channel != channel:
            self.instr.write('WAVESRC CH{:}'.format(channel))
            self.channel = channel
    
    def get_start(self):
        '''Query the transfer start address'''
        return str(self.instr.query('DTSTART?'))
    
    def set_start(self, start):
        '''Set the transfer start address'''
        return str(self.instr.query('DTSTART {}'.format(start)))
    
    def get_form(self):
        '''Get the form of the waveform data data from the scope'''
        return str(self.instr.query('DTFORM?'))
    
    def set_form(self, form='ASCII'):
        '''
        Set the output form of the waveform data
        ## form can be 'ASCII', 'BYTE', 'WORD'
        '''
        self.instr.write('DTFORM {:}'.format(form))
    
    def get_waveform(self):
        '''Get the waveform from the current trace'''
        data = self.instr.query('DTWAVE?')
        data = data.split(',')
        for i in range(len(data)):
            data[i] = int(data[i])
        return data
    
    def parse_waveform(self, waveform, channel):
        # ASCII numerical value ÷ 256 ÷ 32 × voltage range + offset value
        
        volts_per_div = self.setup['Channel{}'.format(channel)]['Volts/div']
        if 'mV' in volts_per_div:
            unit = 1e-3
            volts_per_div = float(volts_per_div[:-len('mV')])*unit
        else:
            unit = 1
            volts_per_div = float(volts_per_div[:-len('V')])*unit
            
        voltage_range = volts_per_div*8
        
        offset = self.setup['Channel{}'.format(channel)]['Offset']
        if 'mV' in offset:
            unit = 1e-3
            offset = float(offset[:-len('mV')])*unit
        else:
            unit = 1
            offset = float(offset[:-len('V')])*unit
            
        waveform_in_volts = []
        for w in waveform:
            waveform_in_volts.append( w*voltage_range/(256*32) + offset )
        
        return waveform_in_volts
    
    def save_traces(self, channels_to_save, filename, metadata={}):
        '''Save and plot a single or list of traces from the oscilloscope'''
        if isinstance(channels_to_save, int):
            channels_to_save = [channels_to_save]
        
        all_data = []
        for channel in channels_to_save:
            
            self.set_channel(channel)

            print ('Saving data from channel', self.get_channel(),'...', end = ' ')
            
            data = self.get_waveform()
            all_data.append(data)
            
            parsed = self.parse_waveform(data, channel)
            all_data.append(parsed)
            
            print ('done')
        time_per_div = self.setup['Horizontal']['Time/div']
        if 'ms' in time_per_div:
            unit = 1e-3
            time_per_div = float(time_per_div[:-len('ms')])*unit
        else:
            unit = 1
            time_per_div = float(time_per_div[:-len('s')])*unit
        
        n_points = len(all_data[0])
        times = list(np.linspace(-5*time_per_div, +5*time_per_div, n_points))
        
#         plot = fig.fig([(range(len(d)), d) for d in all_data[1::2]])
        plot = fig.fig([(times, d) for d in all_data[1::2]])
        plot.x_label = 'Time (s)'
        plot.y_label = 'Voltage (V)'
        plot.plot(target='file', filename=filename+'.pdf')
        
        csv_data = []
        all_data.insert(0, times)
        for row in zip(*all_data):
            csv_data.append(row)
        
        for k,v in metadata.items():
            self.setup[k] = v
        
        fig.write_to_csv(data = csv_data,
                        filename = filename+'.csv',
                        top_labels = ['Time (s)'] + ['Channel {} raw, Channel {} (V)'.format(chan, chan) for chan in channels_to_save],
                        metadata_kvps = self.setup)
    
    def stream(self, channels):
        # get axes info
        time_per_div = self.setup['Horizontal']['Time/div']
        if 'ms' in time_per_div:
            unit = 1e-3
            time_per_div = float(time_per_div[:-len('ms')])*unit
        else:
            unit = 1
            time_per_div = float(time_per_div[:-len('s')])*unit
        
        n_points = self.memory_length
        x = list(np.linspace(-5*time_per_div, +5*time_per_div, n_points))
        
        
        plt.ion()
        plt.show()
        
        try:
            print ('Starting oscilloscope stream')
            while True:
                
                plt.clf()
                plt.xlabel('Time (s)')
                plt.ylabel('Voltage (V)')
                for i, chan in enumerate(channels):
                    self.set_channel(chan)
                    y = self.get_waveform()
                    plt.plot(x,y)
                plt.draw()
                
                
        except:
            print ('Done!')
            self.__del__()
    
    def __del__(self):
        try:
            self.instr.close()
            self.rm.close()
        except:
            print ('Something went wrong closing the resource manager')
            

if __name__ == '__main__':
    
    wj = Wavejet()
    
#     wj.stream(channels=[1,2])
    path = '/Users/it062703-admin/Dropbox/SWIR/Experiments/CORN05/SPMBDJS/'
    filename = 'Doomsday_Input_MC_SPM_fullpower' 
    metadata = OrderedDict([
        ('Configuration', 'MLL - PC - MCC - PC - Autocorrelator'),
        ('Notes', '6 o\'clock power MLL, autocorrelator gain at 10 o clock, gain switch in photodiode at setting 0 (1ps res), mechanical delay at 3.18 mm'),
        ('Input power', 'not measured directly')
        ])
    wj.save_traces([1,2], filename= path + filename, metadata = metadata)
#     
    del(wj)
    quit()
    
    #wj.clear_status_register()
#     wj.clear_status()
#     wj.trigger()
    
    wj.set_channel(1)
    data_ch1 = wj.get_waveform()
    
    wj.set_channel(2)
    data_ch2 = wj.get_waveform()
      
    plot = fig.fig([(range(len(data_ch1)), data_ch1),(range(len(data_ch2)), data_ch2)])
    plot.plot()
     
    data = []
    for c1, c2 in zip(data_ch1, data_ch2):
        data.append([c1, c2])
     
    setup = wj.get_setup()
    print (setup)
    metadata = wj.setup_to_dict(setup)
    print (metadata)
    

    fig.write_to_csv(data = data, filename = path + filename , top_labels = ['Channel 1', 'Channel 2'],metadata_kvps = metadata)


    