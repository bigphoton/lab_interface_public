'''
MMAP communication class

@authors: VA, AP
(c) 2016 Photon Spot Inc.

Class for reading/writing a shared file that contains temperature data.  This data can be accessed by other processes\
or integrated into your own data acquisition program.
Adapted from     https://blog.schmichael.com/2011/05/15/sharing-python-data-between-processes-using-mmap/

To use on remote computer:

Share freezecontrol log directory on local computer (that is connected to the cryostat)
Copy freezeview folder to remote computer


Example of usage from local or remote computer (cd into freezeview directory first):

from mmap_connect import FreezeConnect
mycryo = FreezeConnect('r', '../log/freezecontrol.mmap') # replace '../log/freezecontrol.mmap' with absolute path if necessary
print mycryo.read_data('T4k')   # see read_data function below for possible parameters you can read

'''
from __future__ import print_function, division
from mmap import mmap, PAGESIZE, ACCESS_WRITE, ACCESS_READ
from os import open as osopen
from os import write, getcwd, O_CREAT, O_TRUNC, O_RDWR, O_RDONLY, close
from os.path import join
from ctypes import c_float, c_double, c_char
from struct import unpack, calcsize


class FreezeConnect:
    ''' Allows a separate process to read data taken by FreezeControl while FreezeControl records
    "dataout" (see Temp_Monitor_Thread in tempmonitor_classes.py) in a memory mapped file. '''

    def __init__(self, mode, *filepath):
        ''' Opens the memory mapped file for writing or reading. '''

        print ('Mmap file:', filepath[0])
        if filepath:
            self.filepath = filepath[0]
        else:
            print ('cwd: ', getcwd())
            self.filepath = join(getcwd(),'log', 'freezecontrol.mmap')  # Default filepath if no filepath is specified

        if mode == 'w':  # Write mode
            print ('opening file for write')
            self.mode = 'w'
            self.f = osopen(self.filepath, O_CREAT | O_RDWR)
            write(self.f, '\x00' * PAGESIZE)
            self.mm = mmap(self.f, PAGESIZE, access=ACCESS_WRITE)

        else: # mode == 'r':  # Read mode
            print ('opening file for read')
            self.mode = 'r'
            self.f = osopen(self.filepath, O_RDONLY)
            self.mm = mmap(self.f, PAGESIZE, access=ACCESS_READ)


    def write_num(self, num):
        ''' Writes a float to the memory mapped file. '''
        if self.mode == 'r':
            print ('Error: Read mode was specified.')
            return

        d = c_float.from_buffer(self.mm, self.offset)
        d.value = num
        self.offset += calcsize(d._type_)
        return d

    def write_double_num(self, num):
        ''' Writes a double to the memory mapped file. '''
        if self.mode == 'r':
            print ('Error: Read mode was specified.')
            return

        d = c_double.from_buffer(self.mm, self.offset)
        d.value = num
        self.offset += calcsize(d._type_)
        return d

    def write_string(self, str_data):
        ''' Writes a string to the memory mapped file. '''
        if self.mode == 'r':
            print ('Error: Read mode was specified.')
            return

        s_type = c_char * len(str_data)
        s = s_type.from_buffer(self.mm, self.offset)
        s.raw = str_data
        self.offset += len(str_data)
        return s


    def write_data(self, data_string):
        ''' Will receive from Temp_Monitor_Thread: "{timedate},{timesince1970_PST},{T1k},{Ts},{Tp},{T4k},{T40k},
        {Taux},{Hs},{Hp},{H4k},{H40k},{Ptorr},{Compressor_On},{Vac_Pump_On},{Valve_Open},
        {PumpSpeed},{PumpCurrent}\n". Saves the current values of all data in a string in the memory mapped file. '''

        self.offset = 0  # Effectively move cursor to beginning of the file

        if self.mode == 'r':
            print ('Error: Read mode was specified.')
            return

        data = data_string.split(",")

        # Write values to the memory mapped file
        timedate = self.write_string(data[0])  # looks like '2016-07-29 13:48:49', 19 chars long.
        timesince1970_PST = self.write_double_num(float(data[1]))  # 8 bytes
        T1k = self.write_num(float(data[2]))
        Ts = self.write_num(float(data[3]))
        Tp = self.write_num(float(data[4]))
        T4k = self.write_num(float(data[5]))
        T40k = self.write_num(float(data[6]))
        Taux = self.write_num(float(data[7]))
        Hs = self.write_num(float(data[8]))
        Hp = self.write_num(float(data[9]))
        H4k = self.write_num(float(data[10]))
        H40k = self.write_num(float(data[11]))
        Ptorr = self.write_num(float(data[12]))

        if data[13] == 'ON':
            data[13] = 'ON '
        Compressor_On = self.write_string(data[13])  # can be ON or OFF, so should always be 3 chars long

        if data[14] == 'ON':
            data[14] = 'ON '
        Vac_Pump_On = self.write_string(data[14])  # can be ON or OFF, so should always be 3 chars long

        if data[15] == 'OPEN':
            data[15] = 'OPEN  '
        Valve_Open = self.write_string(data[15])  # can be OPEN or CLOSED, so should always be 6 chars long

        PumpSpeed = self.write_num(float(data[16]))
        PumpCurrent = self.write_num(float(data[17]))


    def read_data(self, param):
        ''' Reads current value of param in memory mapped file. Note that the locations of
        each param value in the file are hard-coded according to the format of the dataout
        string in tempmonitor_classes.

        param can be: {timedate},{timesince1970_PST},{T1k},{Ts},{Tp},{T4k},{T40k},{Taux},
        {Hs},{Hp},{H4k},{H40k},{Ptorr},{Compressor_On},{Vac_Pump_On},{Valve_Open},
        {PumpSpeed},{PumpCurrent} '''

        # 'timedate' -> [0, '17s']


        if param == 'timedate':
            return unpack('19s', self.mm[:19])[0]
        elif param == 'timesince1970':
            return unpack('d', self.mm[19:27])[0]
        elif param == 'T1k':
            return unpack('f', self.mm[27:31])[0]
        elif param == 'Ts':
            return unpack('f', self.mm[31:35])[0]
        elif param == 'Tp':
            return unpack('f', self.mm[35:39])[0]
        elif param == 'T4k':
            return unpack('f', self.mm[39:43])[0]
        elif param == 'T40k':
            return unpack('f', self.mm[43:47])[0]
        elif param == 'Taux':
            return unpack('f', self.mm[47:51])[0]
        elif param == 'Hs':
            return unpack('f', self.mm[51:55])[0]
        elif param == 'Hp':
            return unpack('f', self.mm[55:59])[0]
        elif param == 'H4k':
            return unpack('f', self.mm[59:63])[0]
        elif param == 'H40k':
            return unpack('f', self.mm[63:67])[0]
        elif param == 'Ptorr':
            return unpack('f', self.mm[67:71])[0]
        elif param == 'Compressor_On':
            return unpack('3s', self.mm[71:74])[0].strip()
        elif param == 'Vac_Pump_On':
            return unpack('3s', self.mm[74:77])[0].strip()
        elif param == 'Valve_Open':
            return unpack('6s', self.mm[77:83])[0].strip()
        elif param == 'PumpSpeed':
            return unpack('f', self.mm[83:87])[0]
        elif param == 'PumpCurrent':
            return unpack('f', self.mm[87:91])[0]
        else:
            print ('Error: Invalid parameter specified')
            return

