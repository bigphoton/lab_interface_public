#!/home/lr15868/anaconda2/bin/python
# -*- coding: utf-8 -*-
'''
Created on 18 Feb 2019

@author: lawrencerosenfeld
'''
from __future__ import print_function, division
import time, sys, random, json, collections, ftplib
import mmap_connect as mm


## Photonspot retrievable data strings ## 
DATA_STRINGS = [
    'timedate',
    'timesince1970_PST',
    'T1k',
    'Ts',
    'Tp',
    'T4k',
    'T40k',
    'Taux',
    'Hs',
    'Hp',
    'H4k',
    'H40k',
    'Ptorr',
    'Compressor_On',
    'Vac_Pump_On',
    'Valve_Open',
    'PumpSpeed',
    'PumpCurrent'
]


def ftp_get_file():
    
    host = '10.70.19.46'
    user = 'server'
    password = 'detectotron'
    
    remote_files = ['freezecontrol2.1.7d.bristol-old/log/freezecontrol.mmap',
                    'freezecontrol2.1.7d.bristol-new/log/freezecontrol.mmap']
    
    local_files = ['./cryo_info_old.mmap', './cryo_info_new.mmap']
    
    try:
        # connect to ftp
        ftp = ftplib.FTP(host, timeout=10)
        ftp.connect()
        ftp.login(user=user, passwd=password)
    except:
        print ('WARNING: ftp_get_file() connection to FTP server failed')
        return
        
    try:
        # transfer over the mmap files
        for local_filename, remote_file in zip(local_files, remote_files):
            with open(local_filename, 'wb') as local_file:
                ftp.retrbinary('RETR %s' % remote_file, local_file.write)
    except:
        print ('WARNING: ftp_get_file() FTP file transfer failed')
    finally:
        ftp.quit()

def get_current_cryo_data(fn):
    # Unpack our mmap file and print to the command line in json format
    # The output is echoed in php and read into the javascript frontend
    fc = mm.FreezeConnect('r', fn)
    data = collections.OrderedDict()
    for s in DATA_STRINGS:
        data[s] = fc.read_data(s)
    
    # We echo this over the command line so we can load the JSON data into
    # javascript object for live updates on webpage
    json_data = json.dumps(data)
    print (json_data)
    
    return data

if __name__ == "__main__":
    
    start = time.time()
    ftp_get_files()
    print ('Took {:.2f} s'.format(time.time() - start))
    
#     if sys.argv[1] == 'PSold':
#         fn = '/path/to/old/mmap'
#     elif sys.argv[1] == 'PSnew':
#         fn = '/path/to/new/mmap'
#     
#     # Override me when it's time to go live
#     fn = "/Users/lawrencerosenfeld/Dropbox/PhotonspotTimetag/Photonspot/freezecontrol2.1.7d.bristol-old/log/freezecontrol.mmap"
#     get_current_cryo_data(fn)
    
    
