# import thorlabs_apt as apt
# import thorpy.stages
# import serial.tools
# import serial

class NanomaxAPT(object):
    '''
    This class controls the stepper motors in the X-Y plane and
    X-Y-Z plane for the piezo controllers for the Nanomax 600 stage.
    -----
    dependencies:
        --------------
        Linux compatible (maybe) Thorlabs APT module
        pip install git+https://github.com/UniNE-CHYN/thorpy@master
        
        PIEZO CONTROLLER (MDT693A)
        -------------
        conda install pyserial
        
    other requirements:
        Make sure that the APT/MST GUIs are closed whilst running this script
    '''
    
    def __init__ (self):
        pass

import time
time.sleep(0.5)

print ("Starting imports")
from thorpy.comm.discovery import discover_stages
from thorpy.message import *

print ("Starting discovery")
port = discover_stages(target_port = '/dev/ttyUSB1')
print ("Discovery complete")
print(port)



port.send_message(MGMSG_MOD_IDENTIFY(dest = 0x11, source = 0x01))
time.sleep(0.5)

port.send_message(MGMSG_MOD_IDENTIFY(dest = 0x21, source = 0x01))
time.sleep(0.5)

port.send_message(MGMSG_MOD_IDENTIFY(dest = 0x22, source = 0x01))
time.sleep(0.5)

port.send_message(MGMSG_MOD_IDENTIFY(dest = 0x23, source = 0x01))
time.sleep(0.5)


for slot in [0x21,0x22,0x23]:
    port.send_message(MGMSG_MOT_REQ_STATUSUPDATE(chan_ident = 0x00, dest = slot, source = 0x01))
    time.sleep(2.0)
                      
    #for chan in [0x00, 0x01]:
    #    port._serial.write(bytes((0x80,0x04,chan,0x00,slot,0x01)))
    #    time.sleep(2.0)

quit()
s = stages[0]
s.home()
s.print_state()

        
        
        
        
        
