# -*- coding: utf-8 -*-
'''
Created on 1 Dec 2020

@author: Lawrence Rosenfeld
'''
from __future__ import print_function, division
import time, os

import pyvisa
import matplotlib.pyplot as plt
import numpy as np

import fig

class SR865(object):
    '''Stanford research systems SR865 lock in amplifier Python controller. Requires
    NI-Visa IVI backend to be installed from ni.com, and accessed through PyVisa
    
    params:
        resourceName : str, string specifying the visa address of the instrument
    
    example usage:
        amp = SR865(resourceName = 'USB0::0xB506::0x2000::002747::INSTR')
        data = amp.integrate(10) # collect data for 10 seconds
        print ('X = {:.2f}, Y = {:.2f}, Fext = {:.2f}'.format(amp.X, amp.Y, amp.ext_freq))
        amp.close()  # This is handled during garbage collection so not necessary!
    ''' 
    
    def __init__(self, resourceName = 'USB0::0xB506::0x2000::002747::INSTR'):
        '''Class constructor'''
        self.rm = pyvisa.ResourceManager()
        self.instr = None
        self.connect(resourceName)
        
        
    def connect(self, resourceName):
        '''Establish connection to amplifier'''
        self.rn = resourceName
        self.instr = self.rm.open_resource(resourceName)
        print ('Lock in amplifier identifies as', self.instr.query("*IDN?"))
        
    def disconnect(self):
        '''Terminate connection'''
        if self.instr:
            self.instr.close()
    
    @property  
    def ext_freq(self):
        '''Return external sync frequency in Hz'''
        return float(self.instr.query('FREQEXT?'))
    
    @property  
    def X(self):
        '''Return X value in V'''
        return float(self.instr.query('OUTP? X'))
    
    @property
    def Y(self):
        '''Return Y value in V'''
        return float(self.instr.query('OUTP? Y'))
    
    @property
    def R(self):
        '''Return R value in V'''
        return float(self.instr.query('OUTP? R'))
    
    @property
    def theta(self):
        '''Return phase value in degrees'''
        return float(self.instr.query('OUTP? THeta'))
    
    @property
    def readout(self):
        '''Return a snapshot of X, theta, frequncy_ext values simultaneously'''
        resp = self.instr.query('SNAP? X, THeta, FExt').strip().split(',')
        return [float(r) for r in resp]
    
    def integrate(self, int_time):
        '''Integrate for int_time in seconds, returning X, Y, external trigger 
        frequency and timestamp'''
        start = time.time()
        
        print ('Integrating for {:.2f} seconds... '.format(int_time), end = '')
        
        d, ts = [], []
        while time.time() - start < int_time:
            d.append(self.readout)
            ts.append(time.time() - start)
            time.sleep(0.1)
        
        print ('done.')
        xs, thetas, fexts = zip(*d)
        
        return ts, xs, thetas, fexts
    
    def plot(self, data, filename = ''):
        '''plot the time varying, X, theta, frequency phase information'''
        ts, xs, thetas, fexts = data
        
        fig, (ax0, ax1, ax2) = plt.subplots(3, 1, sharex = True, figsize = (8, 6))
        ax0.plot(np.array(ts), np.array(xs)*1000)
        ax0.set_ylabel('X (mV)', fontsize = 12)
        
        ax1.plot(np.array(ts), np.array(thetas))
        ax1.set_ylabel('$\\theta$ ($^\\circ$)', fontsize = 12)
        
        ax2.plot(np.array(ts), np.array(fexts)/1000)
        ax2.set_ylabel('f$_\mathrm{ext}$ (kHz)', fontsize = 12)
        ax2.set_xlabel('Time (s)', fontsize =12)
        
        fig.tight_layout()
        plt.subplots_adjust(left=None, bottom=None, right=None, top=None, wspace=None, hspace=0.1)
        plt.setp(ax0.get_yticklabels(), fontsize=12)
        plt.setp(ax1.get_yticklabels(), fontsize=12)
        plt.setp(ax2.get_yticklabels(), fontsize=12)
        plt.setp(ax2.get_xticklabels(), fontsize=12)
        
        if filename:
            plt.savefig(filename)
            print ('Saving plot to : {}'.format(filename))
        else:
            plt.show()
    
    def __del__(self):
        '''Class destructor terminating pyvisa connection with auto garbage collection'''
        self.disconnect()
        
    def write_to_csv(self, filename, data, metadata = {}):
        '''Dump data to csv file'''
        metadata.update({'timestamp':  fig.timestamp()})
        
        f = open(filename, 'w')
        
        for k, v in metadata.items():
            f.write('{}, {}\n'.format(k,v))
        
        f.write('\n\n')
        
        f.write('Time (s), X (mV), Theta (deg), Ext. Freq. (kHz)\n')
        for line in zip(*data):
            t, x, th, freq = line
            f.write('{:.3f},{:.3f},{:.3f},{:.5f}\n'.format(t, x*1000, th, freq/1000))
        
        f.close()
        print ('Written to file : {}'.format(filename))

if __name__ == '__main__':
    
    int_time = 60
    device_no = 'REFERENCE_2'

    path = r'C:\Users\Lawrence Rosenfeld\Dropbox\MIR_quantum_imaging\experiment\fibre\3um transmission tests'
    filename = 'Japanese_ZrF4_dev_{:}_no_bend_pre_cooldown_{:}'.format(device_no, fig.timestamp()) 
    
    metadata = {
        'fibre info' : 'Japanese ZrF4',
        'fibre length (m)': 'N/A',
        'fibre bend radius (mm)' : '20 ',
        'fibre device #': device_no,
        'configuration' : 'HeNe (Orion) -> gold mirror (PF10-03-M02) -> Chopper -> gold mirror x2'+\
                            'Elliot Cube + C036TME-D (f = 4 mm) -> ZrF4 (Thorlabs, 1m FC patch) '+\
                            '-> ZrF4 (Thorlabs, 1m FC patch) -> collimator (RC02FC-P01)' +\
                            '-> CaF4 lens (f = 200 mm) -> PD (Hamamatsu, InSb 6606-305)' +\
                            '-> Lock-in amp (SRS, SR865A)',
        'Chopping frequency (kHz)' : 1.5,
        'Lock in amp settings' : 'Time const = 1ms, sensitivity = 500 mV, input range = 1 V,' +\
                            'filtering 12 dB',
        'Photodiode temp (deg C)' : -57.0,
        'Photodiode gain' : 'low',
        'Integration time (s)': int_time,
        'Notes' : 'measured before cooldown, Reference end of day after 20mm bend measurements'
        }
    
    fullpath = os.path.join(path, filename)
    
    amp = SR865()
    data = amp.integrate(int_time)
    
    xav = np.mean(data[1])*1000
    phav = np.mean(data[2])
    fextav = np.mean(data[3])/1000
    
    metadata.update({
        'X avg. (mV)' : xav,
        'Phase avg. (deg)' : phav,
        'Ext freq. avg. (kHz)' : fextav 
        })
    
    amp.plot(data, fullpath + '.pdf')
    amp.write_to_csv(fullpath + '.csv', data, metadata)
    
    
    
    
    