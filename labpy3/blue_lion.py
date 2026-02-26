# Look at me I'm a shitty little comment number 3! 
# -*- coding: utf-8 -*-
import os, sys, time, math, serial, platform
import numpy as np
import ctypes as ct
from ctypes import byref, POINTER, pointer, addressof, cast

# Import hardcoded offset from root filesystem on BPLA
fn = '/srv/lion/blue_lion_server_offset.txt'
offset_hardcode  = np.loadtxt(fn, delimiter = ',', ndmin = 1, dtype = int)[0]
#===============================================================================
# DATA TYPE DEFINITIONS
#===============================================================================
# Name         Data type         Size Bits        Size Bytes    Range                 Comment
#______________________________________________________________________________
# char, __int8 signed integer     8                 1         −128:127
# BYTE       unsigned integer     8                 1            0:256
# short        signed integer     16                2         −32768:32767
# WORD       unsigned integer     16                2            0:65535
# long         signed integer     32                4    −2147483648:2147483647
# DWORD      unsigned integer     32                4         0:4294967295
# BOOL         signed integer     32                4         TRUE = 1 FALSE = 0
# HANDLE        pointer to an     32                4         0:4294967295             |Depending on OS
#                  object         64                8         0:18446744073709551615   |OS
# 
#===============================================================================#     laser.wavelength = 2030


ERRORS = {
    '0x00000000' : 'No error Communication was successful',
    '0x05030000' : 'Toggle error Toggle bit not alternated',
    '0x05040000' : 'SDO timeout SDO protocol timed out',
    '0x05040001' : 'Client/server specifier error Client/server command specifier not valid or unknown',
    '0x05040002' : 'Invalid block size Invalid block size (block mode only)',
    '0x05040003' : 'Invalid sequence Invalid sequence number (block mode only)',
    '0x05040004' : 'CRC error CRC error (block mode only)',
    '0x05040005' : 'Out of memory error Out of memory',
    '0x06010000' : 'Access error Unsupported access to an object (e.g. write command to a read-only object)',
    '0x06010001' : 'Write only Read command to a write only object',
    '0x06010002' : 'Read only Write command to a read only object',
    '0x06020000' : 'Object does not exist Last read or write command had a wrong object index or subindex',
    '0x06040041' : 'PDO mapping error Object cannot be mapped to PDO',
    '0x06040042' : 'PDO length error Number and length of objects to be mapped would exceed PDO length',
    '0x06040043' : 'General parameter error General parameter incompatibility',
    '0x06040047' : 'General internal Incompatibility error General internal incompatibility in device',
    '0x06060000' : 'Hardware error Access failed due to a hardware error',
    '0x06070010' : 'Service parameter error Data type does not match, length or service parameter does not match',
    '0x06070012' : 'Service parameter too high Data type does not match, length or service parameter too high',
    '0x06070013' : 'Service Parameter too low Data type does not match, length or service parameter too low',
    '0x06090011' : 'Object subindex error Last read or write command had a wrong subindex',
    '0x06090030' : 'Value range error Value range of parameter exceeded',
    '0x06090031' : 'Value too high Value of parameter written too high',
    '0x06090032' : 'Value too low Value of parameter written too low',
    '0x06090036' : 'Maximum less minimum error Maximum value is less than minimum value',
    '0x08000000' : 'General error General error',
    '0x08000020' : 'Transfer or store error Data cannot be transferred or stored',
    '0x08000021' : 'Local control error Data cannot be transferred or stored to application because of local control',
    '0x08000022' : 'Wrong device state Data cannot be transferred or stored to application because of present device state',
    '0x0F00FFB9' : 'CAN ID error Wrong CAN ID',
    '0x0F00FFBC' : 'Service mode error Device is not in service mode',
    '0x0F00FFBE' : 'Password error Password is wrong',
    '0x0F00FFBF' : 'Illegal command RS232 command is illegal (does not exist)',
    '0x0F00FFC0' : 'Wrong NMT state Device is in wrong NMT state',
    '0x20000004' : 'Communication port blocked.',
    '0x00000000' : 'No Error Function was successful',
    '0x10000001' : 'Internal Error Internal error',
    '0x10000002' : 'Null Pointer Null pointer passed to function',
    '0x10000003' : 'Handle not Valid Handle passed to function is not valid',
    '0x10000004' : 'Bad Virtual Device Name Virtual device name is not valid',
    '0x10000005' : 'Bad Device Name Device name is not valid',
    '0x10000006' : 'Bad ProtocolStack Name Protocol stack name is not valid',
    '0x10000007' : 'Bad Interface Name Interface name is not valid',
    '0x10000008' : 'Bad Port Name Port is not valid',
    '0x10000009' : 'Library not Loaded Could not load external library',
    '0x1000000A' : 'Executing Command Command failed',
    '0x1000000B' : 'Timeout Timeout occurred during execution',
    '0x1000000C' : 'Bad Parameter Bad parameter passed to function',
    '0x1000000D' : 'Command Aborted By User Command aborted by user',
    '0x1000000E' : 'Buffer Too Small Buffer is too small',
    '0x1000000F' : 'No Communication Found No communication settings found',
    '0x10000010' : 'Function Not Supported Function not supported',
    '0x10000011' : 'Parameter Already Used Parameter already used',
    '0x10000020' : 'Bad Device State Bad device state',
    '0x10000021' : 'Bad File Content Bad file content',
    '0x10000022' : 'Path Does Not Exist System cannot find specified path',
    }

_SYSTEM = platform.system()

MODES = {
    1 : 'Profile Position Mode (PPM) 1 OMD_PROFILE_POSITION_MODE',
    3 : 'Profile Velocity Mode (PVM) 3 OMD_PROFILE_VELOCITY_MODE',
    6 : 'Homing Mode (HM) 6 OMD_HOMING_MODE',
    7 : 'Interpolated Position Mode (IPM) 7 OMD_INTERPOLATED_POSITION_MODE',
    -1: 'Position Mode (PM, CSP)*** −1 OMD_POSITION_MODE',
    -2:' Velocity Mode (VM, CSV)*** −2 OMD_VELOCITY_MODE',
    -3: 'Current Mode (CM, CST)*** −3 OMD_CURRENT_MODE',
    -5: 'Master Encoder Mode −5 OMD_MASTER_ENCODER_MODE',
    -6: 'Step Direction Mode −6 OMD_STEP_DIRECTION_MODE',
    }


#===============================================================================
# LEGACY METHOD OF 64 bit dll import for windows 7
# if _SYSTEM == 'Windows':
#     # dllfn = r'C:\Users\it062703-admin\Desktop\LION Laser\Motor\SupportEpos 2.1\data\EposCmd.dll' # 'MotorMotion 2.1\data\EposCmd.dll'
#     dllfn = os.path.join(os.path.dirname(__file__), 'EposCmd64.dll')
#     
#     print ('Lion motor DLL exists?:', os.path.exists(dllfn))
#     
#     if not os.path.exists(dllfn):
#         exit(0)
#     
#     lib = ct.WinDLL(dllfn)
#===============================================================================


# Evaluate which dll library to use depending on our Pythons 32/64 bitness
import struct
bitness = struct.calcsize("P") * 8
# print ('System uses',bitness, 'bit Python on ', end = '')

if sys.platform == 'win32':
    print ('Window (TM)!')
    if bitness == 64:
        # 64 bit python
        dllfn = os.path.join(os.path.dirname(__file__), 'EposCmd64.dll')
        usbport = b'USB0'
        
        import ctypes
        from ctypes import wintypes
           
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)   
        kernel32.GetProcAddress.restype = ctypes.c_void_p
        kernel32.GetProcAddress.argtypes = (wintypes.HMODULE, wintypes.LPCSTR)
           
        LoadLibAddy = kernel32.GetProcAddress(kernel32._handle, b'LoadLibraryA')
        if not LoadLibAddy:
            raise ctypes.WinError(ctypes.get_last_error())

    else:
        # 32 bit python
        dllfn = os.path.join(os.path.dirname(__file__), 'EposCmd32.dll')
        usbport = b'USB1'
        lib = ct.WinDLL(dllfn)
        
elif sys.platform == 'linux':    
    print ('Linux!')
    
    if bitness == 64:
        dllfn = os.path.join(os.path.dirname(__file__), 'epos' ,'libEposCmd.so.5.0.1.0')
        
        ftd = ct.CDLL(os.path.join(os.path.dirname(__file__), 'epos' ,'libftd2xx.so.1.1.12'), mode = ct.RTLD_GLOBAL)
        lib = ct.CDLL(dllfn, mode = ct.RTLD_GLOBAL)
    
    else:
        dllfn = os.path.join(os.path.dirname(__file__), 'epos' ,'libEposCmd.so.6.6.2.0')
        
        ftd = ct.CDLL(os.path.join(os.path.dirname(__file__), 'epos' ,'libftd2xx.so.1.4.8'), mode = ct.RTLD_GLOBAL)
        lib = ct.CDLL(dllfn, mode = ct.RTLD_GLOBAL)
        
    
#     Changing this value does not seem to change the libusb error!
#     Patched! Need to chmod a+rw the /dev/bus/usb/XXX/XXX ports this is complaining about
    usbport = b'USB0'
    print(usbport)
    #usbport = b'/dev/bus/usb/001/011'    
else:
    print ('OS not supported :( ... terminating')
    exit(0)
    
    

# print ('Lion motor DLL exists?:', os.path.exists(dllfn))
# print ('DLL location:', dllfn)


if not os.path.exists(dllfn):
    exit(0)


VERBOSE = False


# Variables to store information read from DLLs

## Const char pointer arrays
DeviceName = ct.c_char_p(b"EPOS2")
ProtocolStackName =  ct.c_char_p(b"MAXON SERIAL V2")
InterfaceName = ct.c_char_p(b"USB")
PortName = ct.c_char_p(usbport) # note USB1 on EposCmd.dll, USB0 on EposCmd64.dll


## Hardcoded parameters
ErrorCodeValue = ct.c_uint32(0)
MaxStrSize = ct.c_uint16(512)
Baudrate = ct.c_uint32(1000000)
TIMEOUT = ct.c_uint32(500) # ms
Counts = ct.c_uint(512)
Mode = ct.c_int8(1) # was originally 4 in the VI software ??
SizeName = ct.c_uint16(1024)
NbOfBytesToRead = ct.c_uint32(4)
NbOfBytesToWrite = ct.c_uint32(4)


## Pointers
pKeyHandle = ct.c_uint32()
pDeviceName = ct.c_char_p()
pProtocolStackName =  ct.c_char_p()
pInterfaceName =  ct.c_char_p()
pPortName = ct.c_char_p()#
pErrorInfo = ct.c_char_p()
pIsEnabled = ct.c_int32()
pSensorType = ct.c_uint16()

pProfileVelocity = ct.c_uint32()
pProfileAcceleration = ct.c_uint32()
pProfileDeceleration = ct.c_uint32()
pTargetReached = ct.c_int32()

pNbOfBytesRead = ct.c_uint32()
pNbOfBytesWritten = ct.c_uint32()


pPositionIs = ct.c_int32()

pErrorCode = ct.c_uint32()
pBaudrate = ct.c_uint32()
pTimeout = ct.c_uint32()

pMode = ct.c_int8()
pNodeId = ct.c_uint16()

 
if VERBOSE:
    # 0: Show progress dialog
    # 1: Show progress and confirmation dialog
    # 2: Show confirmation dialog
    # 3: Do not show any dialog
    DialogueMode = ct.c_int32(2)
else:
    DialogueMode = ct.c_int32(3)



#===============================================================================
# PLEASE DO NOT CHANGE THIS NUMBERS WITHOUT TRIPLE CHECKING FIRST
#===============================================================================
# WAVELENGTH_PER_STEP = 0.192 # pm

MAX_VELOCITY = 2000
MAX_ACCELERATION = 1000
MAX_DECELERATION = 1000

# THIS IS A CALIBRATION OFFSET DO NOT CHANGE UNDER *ANY* CIRCUMSTANCES UNLESS
# THE LASER EPROM LOOSES TRACK OF ITS WAVELENGTH POSITION MotorMotion v2.1.exe
# ***METHOD NO LONGER WORKS. JUST CHANGE OFFSET UNTIL WAVELENGTH CORRECT ON OSA***
#
# OTHERWISE DO:
#            1. Move laser to 2032.84 nm , 'nm\n'
#            2. print(laser.get_position_is())
#            3. set ACTUAL_OFFSET to the new number
#            4. Set OSA to fast scan and move around 2032 nm +/- 10 nm to makes
#               sure calibration is correctly set 
print('Offset hardcode:', offset_hardcode)
ACTUAL_OFFSET =  offset_hardcode #-1005550 #24/08/22:-197000 #-200000 #-88250 #-281000 #-134754 #-134750 #-93908 #-226290 #15010# 16030#
# LATEST REV DAS 27/06/21 TUNABLE FROM 2000-2080nm @ LD CURRENT = 185mA. 
# LATEST REV DAS 12/08/21 TUNABLE FROM 2000-2080NM @ LD CURRENT = 180mA.
# DO NOT TUNE OUTSIDE THIS RANGE AS SIDEMODE SUPRESION IS LESS THAN -50dB


class LionMotor(object):
    '''
    Class for controlling the coarse tuning motor of the Sacher LION tunable
    laser.
    
    The hardware being called is a Maxon motor
    
    Syntax:
        >>> laser = LionMotor
        >>> print (laser.wavelength)
        2050.00
        >>> laser.wavelength = 2030 ## go to 2030 nm
    
    TODO:
        Implement/verify:
            self.__calibrate__()
                : laser moter is currently offset by about 3 nm needs correction
                
        
        > write_actual_position only writes target position at the moment
            instead of the "actual" position from self.get_position_is()
        > find a way to make this homogenous
        
    '''
    
    
    def __init__(self, port = PortName):
        self.port = port
        
        self.connection = False
        self.enabled = None
        
        self._wavelength = None
        self._position = None
        
        self._A = None
        self._B = None
        self._C = None
        self._MIN_WAVELENGTH = None
        self._MAX_WAVELENGTH = None

        self._POSITION_MIN = None
        self._POSITION_MAX = None
        
        
        self.high_precision_mode = True
        
        self.NodeId = ct.c_uint16(0)
        
        print ('Initialising connection to Lion motor...', end = '')
        self.connect()
    
#         print ('OK')
        
        self.get_profile()
        # print motor position

        print ('Start wavelength is {:.3f} nm'.format(self.wavelength))
        
        
        
    def get_error_info(self, error_code_value):
        '''
        VCS_GetErrorInfo returns the error information on the executed function
        from a received error code. It returns communication and library errors
        (but not device error descriptions).
        
        usage:
            BOOL VCS_GetErrorInfo(DWORD ErrorCodeValue,
                                char* pErrorInfo,
                                WORD MaxStrSize)
        
        '''
        function_name = 'GetErrorInfo'
        
        hex_error = hex(error_code_value.value)
        
#         print (type(hex_error), hex, '0x6090030'==hex_error)
        
        print ('GetErrorInfo returned {:}'.format(hex_error))
        
        try:
            print ('{:}'.format(ERRORS[hex_error]))
        except:
            print ('Hex code not found in error lookup table.')

        
    
    def cmd(self, ret_code, function_name):
        '''
        Wrapper for handling the return code of the c function calls
        '''
        if VERBOSE:
            print ('\nCalling {:}()'.format(function_name))
            print ('Function returned {:}'.format(ret_code))
        
        
        if ret_code == 0:
            print ('Function {:} returned 0 '.format(function_name))
            error_code = pErrorCode
            
            print ('Error code {:}'.format(error_code.value))
            self.get_error_info( error_code )
            
            print ('Closing device')
            
            self.__del__()
            exit(0)
        
        return ret_code
            
    
    def open_device(self):
        '''
        VCS_OpenDevice opens the port to send and receive commands. Ports can be
        RS232, USB, and CANopen interfaces.
        
        Usage:
        
            HANDLE VCS_OpenDevice(char*  DeviceName,
                                char*  ProtocolStackName,
                                char*  InterfaceName,
                                char*  PortName,
                                DWORD*  pErrorCode)
            
            returns HANDLE Handle for communication port access. Nonzero if
                    successful; otherwise “0”.
        '''        
        function_name = 'OpenDevice'
        
        # TODO: it appears that win 7/10 have different ctypes lengths for uint32
        #        needs some extra parsing between dll and ctypes
#         print (pErrorCode, type(pErrorCode), pErrorCode.value)
        
        # 64 bit fix? address of int is too long for lib.VCS_OpenDevice to handle
        # something to do with argtypes that it's expecting
#         open_device = lib['VCS_OpenDevice']
#         open_device.restype = ct.c_uint32
#         open_device.argtypes = [ct.c_char_p, ct.c_char_p, ct.c_char_p, ct.c_char_p, ct.c_char_p]
#         print (type(addressof(pErrorCode)))
        
        print ('Opening device... ', end = '')
        
        self.keyHandle = ct.c_uint32(self.cmd(
                                        lib.VCS_OpenDevice(DeviceName,
                                                            ProtocolStackName,
                                                            InterfaceName,
                                                            self.port,
                                                            addressof(pErrorCode)
                                                            ),
        
                                        function_name
                                            )
                                     )

        
        if self.keyHandle.value > 0:
            self.connection = True
            print ('OK')

    
    def close_device(self):
        '''
        VCS_CloseDevice closes the port and releases it for other applications. If no opened ports are available,
        the function returns “0”.
        
        Usage:
        
            BOOL VCS_CloseDevice(HANDLE KeyHandle, DWORD* pErrorCode)
            
            returns Nonzero if successful; otherwise “0”
        
        '''
        function_name = 'CloseDevice'
        
        ret = self.cmd(
                        lib.VCS_CloseDevice(
                                            self.keyHandle,
                                            addressof(pErrorCode)
                                            ),
                        function_name
                       )
        if ret > 0:
            self.connection = False
            
            if VERBOSE:
                print ('Connection closed')
            
        else:
            if VERBOSE:
                print ('Error occurred when closing the device')
            
    
    def disconnect(self):
        '''
        Clean up and do house keeping with the connection
        '''
        if self.enabled:
            try:
                self.set_disable_state()
            except:
                print ('Set disable state failed...')
        
        if self.connection:
            try:
                self.close_device()
                print ('Laser motor connection closed.')
            except:
                print ('Closing device failed...')
        
    
    
    def __del__(self):
        self.disconnect()

    
    def get_protocol_stack_settings(self):
        '''
        VCS_GetProtocolStackSettings returns the baud rate and timeout
        communication parameters.
        usage:
            BOOL VCS_GetProtocolStackSettings(HANDLE KeyHandle,
                                            DWORD* pBaudrate,
                                            DWORD* pTimeout,
                                            DWORD* pErrorCode)
        '''
        function_name = 'GetProtocolStackSettings'
        
        ret = self.cmd(
                    lib.VCS_GetProtocolStackSettings(
                                                    self.keyHandle,
                                                    byref(pBaudrate),
                                                    byref(pTimeout),
                                                    addressof(pErrorCode)
                                                    ),
                    function_name
                    )
        
        if ret > 0:
            self.baudrate = pBaudrate.value
            self.timeout = pTimeout.value
        
            if VERBOSE:
                print ('Baudrate: {:}\n Timeout: {:} ms'.format(pBaudrate.value, pTimeout.value))
        
        
        
    
    def set_protocol_stack_settings(self):
        '''
        VCS_SetProtocolStackSettings writes the communication parameters. For
        exact values on available baud rates use VCS_GetBaudRateSelection.
        
        usage:
            BOOL VCS_SetProtocolStackSettings(HANDLE KeyHandle,
                                              DWORD Baudrate,
                                              DWORD Timeout,
                                              DWORD* pErrorCode)
                                              
            returns Nonzero if successful; otherwise “0”
        
        '''
        function_name = 'SetProtocolStackSettings'
        ret = self.cmd(
                    lib.VCS_SetProtocolStackSettings(
                                                    self.keyHandle,
                                                    Baudrate,
                                                    TIMEOUT,
                                                    addressof(pErrorCode)
                                                    ),
                     function_name
                     )
        
        if ret > 0:
            if VERBOSE:
                print ('Protocol stack settings: Baudrate {:} bits/s, Timeout {:} ms'.format(Baudrate.value, TIMEOUT.value))
    
    
    def find_device_communication_settings(self):
        '''
        VCS_FindDeviceCommunicationSettings searches the communication setting
        parameters. Parameters can be defined to accelerate the process. The search
        will be terminated as the first device is found. Not available with Linux.
        
        BOOL VCS_FindDeviceCommunicationSettings(HANDLE* pKeyHandle,
                                                char* pDeviceName,
                                                char* pProtocolStackName,
                                                char* pInterfaceName,
                                                char* pPortName,
                                                WORD SizeName,
                                                DWORD* pBaudrate,
                                                DWORD* pTimeout,
                                                WORD* pNodeId,
                                                int DialogMode,
                                                DWORD* pErrorCode)
        '''
        
        function_name = 'FindDeviceCommunicationSettings'
        
        
        r = lib.VCS_FindDeviceCommunicationSettings(
                                                byref(pKeyHandle),
                                                pDeviceName,
                                                pProtocolStackName,
                                                pInterfaceName,
                                                pPortName,
                                                SizeName,
                                                byref(pBaudrate),
                                                byref(pTimeout),
                                                byref(pNodeId),                                                DialogueMode,
                                                addressof(pErrorCode)
                                                )
        
                                                
        ret = self.cmd(
                        r,
                        function_name
                        )

        
        
        if ret != 0:
            self.NodeId = pNodeId
            if VERBOSE:
                print ('NodeId: {:}'.format(self.NodeId.value))
            
    
    def clear_fault(self):
        '''
        VCS_ClearFault changes the device state from “fault” to “disable”.
        
        usage:
            BOOL VCS_ClearFault(HANDLE KeyHandle, WORD NodeId, DWORD* pErrorCode)
        '''
        
        function_name = 'ClearFault'
        ret = self.cmd(
                    lib.VCS_ClearFault(self.keyHandle,
                                       self.NodeId,
                                       addressof(pErrorCode)
                                       ),
                    function_name
                    )
        
        if ret > 0:
            if VERBOSE:
                print ('Faults cleared OK')
    
    
    def get_enable_state(self):
        '''
        VCS_GetEnableState checks if the device is enabled.
        
        BOOL VCS_GetEnableState(HANDLE KeyHandle,
                                WORD NodeId,
                                BOOL* pIsEnabled,
                                DWORD* pErrorCode)
        '''
        
        function_name = 'GetEnableState'
        
        ret = self.cmd(
                    lib.VCS_GetEnableState(self.keyHandle,
                                        self.NodeId,
                                        byref(pIsEnabled),
                                        addressof(pErrorCode)
                                        ),
                    function_name
                    )
        
        if ret != 0:
            self.enabled = True if pIsEnabled.value else False
            
            if VERBOSE:
                print ('State {:}'.format('enabled' if self.enabled else 'disabled'))
    
    def set_enable_state(self):
        '''
        VCS_SetEnableState changes the device state to enable.
        
        BOOL VCS_SetEnableState(HANDLE KeyHandle, WORD NodeId, DWORD* pErrorCode)
        '''
        
        function_name = 'SetEnableState'
        
        ret = self.cmd(
                        lib.VCS_SetEnableState(self.keyHandle,
                                                self.NodeId,
                                                addressof(pErrorCode)
                                                ),
                        function_name
                        )
        
        if ret > 0:
            self.enabled = True
            if VERBOSE:
                print ('Device enabled')
                
                
    def set_disable_state(self):
        '''
        VCS_SetDisableState changes the device state to enable.
        
        BOOL VCS_SetDisableState(HANDLE KeyHandle, WORD NodeId, DWORD* pErrorCode)
        '''
        
        function_name = 'SetDisableState'
        
        ret = self.cmd(
                        lib.VCS_SetDisableState(self.keyHandle,
                                                self.NodeId,
                                                addressof(pErrorCode)
                                                ),
                        function_name
                        )
        
        if ret > 0:
            self.enabled = False
            if VERBOSE:
                print ('Device disabled')
    
    
    def get_sensor_type(self):
        '''
        VCS_GetSensorType reads the sensor type.
        
        BOOL VCS_GetSensorType(HANDLE KeyHandle,
                               WORD NodeId,
                               WORD* pSensorType,
                               DWORD* pErrorCode)
        '''
        
        function_name = 'GetSensorType'
        
        ret = self.cmd(
                    lib.VCS_GetSensorType(self.keyHandle,
                                          self.NodeId,
                                          byref(pSensorType),
                                          addressof(pErrorCode),
                                        ),
                    function_name
                    )
        
        if ret > 0:
            self.SensorType = pSensorType
            if VERBOSE:
                print ('Sensor type: {:}'.format(self.SensorType.value))
        
        
    
    
    def set_encoder_parameter(self):
        '''
        BOOL VCS_SetEncoderParameter(HANDLE KeyHandle,
                                    WORD NodeId,
                                    WORD Counts,
                                    WORD PositionSensorType,
                                    DWORD* pErrorCode)
        '''
        
        function_name = 'SetEncoderParameter'
        
        ret = self.cmd(
                    lib.VCS_SetEncoderParameter(
                                                self.keyHandle,
                                                self.NodeId,
                                                Counts,
                                                self.SensorType,
                                                addressof(pErrorCode)
                                                ),
                    function_name
                    )
        
        
        if ret > 0:
            if VERBOSE:
                print ('Encoder parameters set successfully: Counts: {:} PositionSensorType: {:},'.format(Counts.value, self.SensorType.value))
                
                if self.SensorType.value == 2:
                    print ('ST_INC_ENCODER_2CHANNEL')
        
    def get_operation_mode(self):
        '''
        VCS_GetOperationMode returns the activated operation mode.
        
        BOOL VCS_GetOperationMode(HANDLE KeyHandle,
                                WORD NodeId,
                                __int8* pMode,
                                DWORD* pErrorCode)
        '''
        
        function_name = 'GetOperationMode'
        
        ret = self.cmd(
                    lib.VCS_GetOperationMode(self.keyHandle,
                                             self.NodeId,
                                             byref(pMode),
                                             addressof(pErrorCode)
                                            ),
                    function_name
                    )
        
        if ret > 0:
            self.mode = pMode
            if VERBOSE:
                print ('Operation mode: {:}'.format(MODES[pMode.value]))
                
    def set_operation_mode(self):
        '''
        VCS_SetOperationMode returns the activated operation mode.
        
        BOOL VCS_SetOperationMode(HANDLE KeyHandle,
                                WORD NodeId,
                                __int8 Mode,
                          
                                DWORD* pErrorCode)
        '''
        
        function_name = 'SetOperationMode'
        
        ret = self.cmd(
                    lib.VCS_SetOperationMode(self.keyHandle,
                                             self.NodeId,
                                             Mode,
                                             addressof(pErrorCode)
                                            ),
                    function_name
                    )
        
        if ret > 0:
            self.mode = Mode
            if VERBOSE:
                print ('Operation mode set to: {:}'.format(Mode.value))
                
    def get_position_profile(self):
        '''
        VCS_GetPositionProfile returns the activated operation mode.
        
        BOOL VCS_GetPositionProfile(HANDLE KeyHandle,
                                    WORD NodeId,
                                    DWORD* pProfileVelocity,
                                    DWORD* pProfileAcceleration,
                                    DWORD* pProfileDeceleration,
                                    DWORD* pErrorCode)
        '''
        
        function_name = 'GetPositionProfile'
        
        ret = self.cmd(
                    lib.VCS_GetPositionProfile(self.keyHandle,
                                             self.NodeId,
                                             byref(pProfileVelocity),
                                             byref(pProfileAcceleration),
                                             byref(pProfileDeceleration),
                                             addressof(pErrorCode)
                                            ),
                    function_name
                    )
        
        if ret > 0:
            self.ProfileVelocity = pProfileVelocity
            self.ProfileAcceleration = pProfileAcceleration
            self.ProfileDeceleration = pProfileDeceleration
            if VERBOSE:
                print ('Profile get velocity : {:}'.format(self.ProfileVelocity.value))
                print ('        acceleration : {:}'.format(self.ProfileAcceleration.value))
                print ('        deceleration : {:}'.format(self.ProfileDeceleration.value))
    
    def set_position_profile(self, velocity, acceleration, deceleration):
        '''
        VCS_SetPositionProfile sets the position profile parameters.
        
        BOOL VCS_SetPositionProfile(HANDLE KeyHandle,
                                    WORD NodeId,
                                    DWORD ProfileVelocity,
                                    DWORD ProfileAcceleration,
                                    DWORD ProfileDeceleration,
                                    DWORD* pErrorCode)
        '''
        
        # second round of checking values
        if velocity > MAX_VELOCITY or acceleration > MAX_ACCELERATION or deceleration > MAX_DECELERATION:
            print ('WARNING profile parameters exceeded max values... not setting')
            return
        
        function_name = 'SetPositionProfile'
        
        ProfileVelocity     = ct.c_uint32(velocity)
        ProfileAcceleration = ct.c_uint32(acceleration)
        ProfileDeceleration = ct.c_uint32(deceleration)
        
        
        ret = self.cmd(
                    lib.VCS_SetPositionProfile(self.keyHandle,
                                             self.NodeId,
                                             ProfileVelocity,
                                             ProfileAcceleration,
                                             ProfileDeceleration,
                                             addressof(pErrorCode)
                                            ),
                    function_name
                    )
        
        if ret > 0:
            self.ProfileVelocity = ProfileVelocity
            self.ProfileAcceleration = ProfileAcceleration
            self.ProfileDeceleration = ProfileDeceleration
            if VERBOSE:
                print ('Profile set velocity : {:}'.format(self.ProfileVelocity.value))
                print ('        acceleration : {:}'.format(self.ProfileAcceleration.value))
                print ('        deceleration : {:}'.format(self.ProfileDeceleration.value))                                                                         
          

    def get_object(self, object_index, object_subindex, pData):
        '''
        VCS_GetObject reads an object value at the given index and subindex.
        
        BOOL VCS_GetObject(HANDLE KeyHandle,
                            WORD NodeId,
                            WORD ObjectIndex,
                            BYTE ObjectSubIndex,
                            void* pData,
                            DWORD NbOfBytesToRead,
                            DWORD* pNbOfBytesRead,
                            DWORD*pErrorCode)
        '''
        function_name = 'GetObject'
        
        ret = self.cmd(
                    lib.VCS_GetObject(
                                    self.keyHandle,
                                    self.NodeId,
                                    object_index,
                                    object_subindex,
                                    byref(pData),
                                    NbOfBytesToRead,
                                    byref(pNbOfBytesRead),
                                    addressof(pErrorCode)
                                    ),
                    function_name
                    )
        
        if ret > 0:
            if VERBOSE:
                print ('Object data : {:}'.format(pData.value))
            
            return pData
    
    
    def set_object(self, object_index, object_subindex, Data):
        '''
        VCS_SetObject writes an object value at the given index and subindex.
        
        BOOL VCS_SetObject(HANDLE KeyHandle,
                            WORD NodeId,
                            WORD ObjectIndex,
                            BYTE ObjectSubIndObjectSubIndex,
                            void* Data,
                            DWORD NbOfBytesToWrite,
                            DWORD* pNbOfBytesWritten,
                            DWORD* pErrorCode)
        '''
        function_name = 'SetObject'
        
        ret = self.cmd(
                    lib.VCS_SetObject(
                                    self.keyHandle,
                                    self.NodeId,
                                    object_index,
                                    object_subindex,
                                    byref(Data),
                                    NbOfBytesToWrite,
                                    byref(pNbOfBytesWritten),
                                    addressof(pErrorCode)
                                    ),
                    function_name
                    )
        
        if ret > 0:
            if VERBOSE:
                print ('Written {:} bytes'.format(pNbOfBytesWritten.value))
                # TODO: make this more pythonic
                try:
                    print ('Object data : {:}'.format(Data.value))
                except:
                    print ('Object data : {:}'.format(Data))
            
            return Data  
    
    
    def get_position_is(self):
        '''
        VCS_GetPositionIs returns the position actual value.
        
        BOOL VCS_GetPositionIs(HANDLE KeyHandle,
                                WORD NodeId,
                                long* pPositionIs,
                                DWORD* pErrorCode)
        '''
        
        function_name = 'GetPositionIs'
        
        ret = self.cmd(
                        lib.VCS_GetPositionIs(
                                            self.keyHandle,
                                            self.NodeId,
                                            byref(pPositionIs),
                                            addressof(pErrorCode)
                                            ),
                        function_name
                        )
        
        if ret > 0:
            if VERBOSE:
                print ('Actual position value {:}'.format(pPositionIs.value))
            
            return pPositionIs
    
    
    def get_movement_state(self):
        '''
        VCS_GetMovementState checks if the drive has reached target.
        
        BOOL VCS_GetMovementState(HANDLE KeyHandle,
                                    WORD NodeId,
                                    BOOL* pTargetReached,
                                    DWORD* pErrorCode)
        '''
        
        function_name = 'GetMovementState'
        
        ret = self.cmd(
                    lib.VCS_GetMovementState(
                                            self.keyHandle,
                                            self.NodeId,
                                            byref(pTargetReached),
                                            addressof(pErrorCode)
                                            ),
                    function_name
                    )
        
        if ret > 0:
            if VERBOSE:
                print ('Target reached? : {:}'.format(True if pTargetReached.value == 1 else False))
            
            return pTargetReached.value
        
        
    def __move_to_position__(self, position):
        '''
        !!! USE THIS FUNCTION WITH CAUTION AS IT DOES NOT SANITISE THE INPUT!!!!
        !!! CALL USING _move_to_position() !!!!!!
        
        VCS_MoveToPosition starts movement with position profile to target position.
        
       ttyUSB8 BOOL VCS_MoveToPosition(HANDLE KeyHandle,
                                WORD NodeId,
                                long TargetPosition,
                                BOOL Absolute,
                                BOOL Immediately,
                                DWORD* pErrorCode)
        '''

        function_name = 'MoveToPosition'
        
        TargetPosition = ct.c_int32(position)
        Absolute = ct.c_int32(0)    # False
        Immediately = ct.c_int32(1) # True
        
        # introduce limits to position
        current_position = self.read_stored_position()
        set_position = position + current_position

        if (set_position < self._POSITION_MIN) or (set_position > self._POSITION_MAX):
            print ('WARNING: Position {:} outside of min max interval [{:}, {:}]'.format(position, self._POSITION_MIN, self._POSITION_MAX))
            return
        
        ret = self.cmd(
                        lib.VCS_MoveToPosition(
                                            self.keyHandle,
                                            self.NodeId,
                                            TargetPosition,
                                            Absolute,
                                            Immediately,
                                            addressof(pErrorCode)
                                            ),
                        function_name
                        )
        
        if ret > 0:
            if VERBOSE:
                print ('Moving to position {:} initiated'.format(TargetPosition.value))

    
    
    def halt_position_movement(self):
        '''
        VCS_HaltPositionMovement stops the movement with profile deceleration.
        
        BOOL VCS_HaltPositionMovement(HANDLE KeyHandle,
                                    WORD NodeId,
                                    DWORD* pErrorCode)
        '''
        
        function_name = 'HaltPositionMovement'
        
        ret = self.cmd(
                    lib.VCS_HaltPositionMovement(self.keyHandle,
                                                self.NodeId,
                                                addressof(pErrorCode)
                                                ),
                    function_name
                    )
        
        if ret > 0:
            if VERBOSE:
                print ('Movement stopped')
        
        
    #===========================================================================
    # END OF C++ CALLING FUNCTION - FROM HERE ON IS PYTHON IMPLEMENTATION OF 
    # OF FUNCTIONS
    #===========================================================================

    def __check_lion_type__(self, lion_type):
        '''
        # Check the correct lion is recognised by the program
        # Otherwise break
        '''
        A, B, C, wavelength_min, wavelength_max = self.read_calc_parameters()

        if (wavelength_max == 2090):
            current_lion_type = 'blue'
        if (wavelength_max == 2200):
            current_lion_type = 'red'
        if (current_lion_type != lion_type):
            print('Incorrect lion is recognised')
            exit(0)
        
    def __calibrate_relative__(self, offset):
        '''
        #=======================================================================
        # AVOID USING THIS FUNCTION UNLESS COMPLETELY NECCESSARY 
        #=======================================================================
        overwrites the EPROM with an offset value to make corrections to it's
        guess of its currently stored position. Procedure:
            use labview app to align to 2032.84 nm on OSA
            1. print( get_position_is() )
            2. take value and set at top of class:
            3. ACTUAL_OFFSET = position
            4. __calibrate_absolute__(ACTUAL_OFFSET)
        '''
        
        position = self.read_stored_position()
        
        cal = ct.c_int32(position + offset)
        
        print ('*'*50)
        print ('OVERWRITING ACTUAL POSITION WITH AN OFFSET OF {:}'.format(cal.value))
        print ('*'*50)
        
        self.write_actual_position(cal)
        
    def __calibrate_absolute__(self, cal):
        '''
        #=======================================================================
        # AVOID USING THIS FUNCTION UNLESS COMPLETELY NECCESSARY 
        #=======================================================================
        overwrites the EPROM with an absolute value to make corrections to it's
        guess of its currently stored position
        
        Current method - navigate to 2032.84 nm on 
        
        '''
        
        cal = ct.c_int32(cal)
        
        print ('*'*50)
        print ('OVERWRITING ACTUAL POSITION WITH AN ABSOLUTE OFFSET OF {:}'.format(cal.value))
        print ('*'*50)
        
        self.write_actual_position(cal)


    def _connect(self):
        '''Based off of the Connect.vi block diagram from Sacher'''
        
        # connect to the device
        self.open_device()
        
        # set baudrate/timeout
        self.set_protocol_stack_settings()
        
        # check the settings are correctly sent
        self.get_protocol_stack_settings()
        
        # clear any errors
        self.clear_fault()
        
        # check if the device is enabled
        self.get_enable_state()
        
        # set the device to disabled
        if self.enabled:
            self.set_disable_state()
        
        # get the position sensor type
        self.get_sensor_type()
        
        # set encoding parameters
        self.set_encoder_parameter()
         
        # get operation mode
        self.get_operation_mode()
        
        # set the operation mode if it's != 1
        if self.mode != 1:
            self.set_operation_mode()
        
        # get the velocity/acceleration profile in obscure numbers
        self.get_position_profile()
        
        # Some CQP magic numbers in here (for now)
        if self.ProfileVelocity.value > 2000 or self.ProfileAcceleration.value > 1000 or \
           self.ProfileDeceleration.value > 1000:
            
            # This sets in human readable numbers
            self.set_profile(velocity = 8,     # nm/s
                             acceleration = 4, # nm/s^2
                             deceleration = 4) # nm/s^2
    

        
    def _move(self, position):
        '''
        WARNING DO NOT CALL THIS FUNCTION DIRECTLY AS IT DOES NOT SANITISE THE INPUT
        USE mc_move_to_position instead!
        
        '''
        
        # make sure we can move
        self.set_enable_state()
                
        if VERBOSE:
            print ('moving to : {:}'.format(position))
        
        # go to position given in the function argument
        self.__move_to_position__(position)
        
        # Block commands until we're no longer moving
        target_reached = self.get_movement_state()
        while (not target_reached) or (pErrorCode.value != 0):
            try:
                # If still moving timeout for 0.05 s
                target_reached = self.get_movement_state()
                time.sleep(0.01)
            except:
                # if something goes wrong or keyboard interrupt cancel the motion
                self.halt_position_movement()
        
        # finally set the movement state to disabled    
        self.set_disable_state()   
        
    
    def move_to_wavelength(self, wavelength_nm):
        '''Move to a wavelength position in nm'''
        
        # Check to make sure we're in the limits of the laser motor
        if not (self._MIN_WAVELENGTH <= wavelength_nm <= self._MAX_WAVELENGTH):
            print ('WARNING: Wavelength {:.4f} nm outside of min max interval [{:}, {:}] nm'.format(wavelength_nm, self._MIN_WAVELENGTH, self._MAX_WAVELENGTH))
            print ('Not performing mc_move_to_position()')
            return 
        
        # where are we now
        current_position = self.read_stored_position()
        
        # Where were going
        target_position = self.wavelength_to_position(wavelength_nm)
        
        # calculate the delta position
        relative_position = target_position - (current_position)
        
        if relative_position < 0 and self.high_precision_mode:
            # backlash compensate in high precision mode
            lower_wavelength = self.position_to_wavelength(target_position - 10000)
            if (lower_wavelength < self._MIN_WAVELENGTH):
                print ('WARNING: Lower wavelength limit reached, please either disable high_precision mode or use higher wavelength')
                return
            self._move(relative_position - 10000)
            self._move(10000)
        else:
            # otherwise just move to the place we want to go
            self._move(relative_position)
        
        ## This is the Sacher Labview method of saving position! modify this back?
        # Calculate with offset position to gain actual position
        actual_position = self.get_position_is()
        wavelength = self.position_to_wavelength(actual_position.value - ACTUAL_OFFSET)

        self.write_actual_position(ct.c_long(actual_position.value - ACTUAL_OFFSET))
        
        
        ## Old method that just uses target position instead of internal actual
        ## motor position from sensor
#         self.write_actual_position(ct.c_long(target_position))
#         wavelength = self.position_to_wavelength(target_position)
        
        if VERBOSE:
            print ('Laser at {:.3f} nm'.format(wavelength))

    def get_position_limits(self):
        avalible_wavelengths = np.linspace(self._MIN_WAVELENGTH, self._MAX_WAVELENGTH, 400)
        # find the positions for each of these
        positions = [self.wavelength_to_position(wl) for wl in avalible_wavelengths]
        self._POSITION_MAX = np.max(positions)
        self._POSITION_MIN = np.min(positions)
        return
    
    def profile_conversion_factor(self):
        '''
        Get the conversion between motor units and nm/s and nm/s^2
        '''
        A, B, C, MIN_WAVELENGTH, MAX_WAVELENGTH = self.read_calc_parameters()
        
        # 1 TURN == 102400 steps
        steps_per_revolution = 102400
        wl = self.position_to_wavelength(steps_per_revolution)
        
        # magic 3000 division comes from MC_GetProfile.vi
        magic_number = 3000.
        nm_per_revolution = abs(C -  wl)/magic_number
        
        return nm_per_revolution
    
    def get_profile(self):
        '''
        Get velocity acceleration parameters in nm/s, nm/s^2
        '''
        
        conversion_factor = self.profile_conversion_factor()
        
        self.get_position_profile()
        
        velocity = self.ProfileVelocity.value*conversion_factor
        acceleration = self.ProfileAcceleration.value*conversion_factor
        deceleration = self.ProfileDeceleration.value*conversion_factor
        
        if VERBOSE:
            # TODO: should this factor 1e9 be there or is this just being crazy
            print ('Velocity     = {:.2f} nm/s'.format(velocity))
            print ('Acceleration = {:.2f} nm/s^2'.format(acceleration))
            print ('Deceleration = {:.2f} nm/s^2'.format(deceleration))
            
        self.velocity = velocity
        self.acceleration = acceleration
        self.deceleration = deceleration
        
        return velocity, acceleration, deceleration
        
    
    def set_profile(self, velocity, acceleration, deceleration):
        '''
        Set the profile:
            velocity - nm/s
            acceleration - nm/s^2
            deceleration - nm/s^2
        '''
        
        conversion_factor = self.profile_conversion_factor()
        
        v = abs(int(velocity/conversion_factor))
        a = abs(int(acceleration/conversion_factor))
        d = abs(int(deceleration/conversion_factor))

        
        if v > MAX_VELOCITY or a > MAX_ACCELERATION or d > MAX_DECELERATION:
            print ('WARNING profile parameters exceeded max values... not setting')
            return
        
        self.set_position_profile(v, a, d)
        
        if VERBOSE:
            print ('Setting')
            print ('Velocity     = {:.2f} nm/s'.format(velocity))
            print ('Acceleration = {:.2f} nm/s^2'.format(acceleration))
            print ('Deceleration = {:.2f} nm/s^2'.format(deceleration))
        
        self.velocity = velocity
        self.acceleration = acceleration
        self.deceleration = deceleration
        
    
    def read_stored_position(self):
        '''Read current position of the motor'''
        
        ObjectIndex = ct.c_uint16(8321)
        ObjectSubIndex = ct.c_uint8(0)
        
        pData = ct.c_int32()
        self._position = self.get_object(ObjectIndex, ObjectSubIndex, pData)
        
        return self._position.value
    
    def U32_to_double(self, U32):
        '''
        Parse a unsigned int32 bit to a double (from left hand side of bit string)
        --------------------------
        bit(s) |   double part
        --------------------------
        0      | Sign of mantissa
        1-23   | Value of mantissa
        24-32  | Value of exponent
        '''
        
        # insert a 0 into lowest order bits/lib/udev/rules.d/
        U32s = '{0:032b}'.format(U32.value)
        
        sign_man = +1 if not int(U32s[0], 2) else -1
        mantissa = int(U32s[1:24],  2)
        exponent = int(U32s[24:32], 2)
        
        # parse the exponent
        if exponent > 128:
            exponent = -(exponent - 128)
        
        # Do some parsing with Sacher magic numbers(TM)... praise be to Houdini!
        mantissa /= 1000000
        exponent = -(exponent - 128) if exponent >= 128 else exponent
        
        # Build your own number! 
        double = sign_man*mantissa*2**(exponent)

        return double
    
    
    def split_number(self, U32):
        '''
        Split U32 into two U16s for min/max operating wavelengths data
        '''
        
        U32s = '{0:032b}'.format(U32.value)
    
        U16a = int(U32s[:16],2)
        U16b = int(U32s[16:],2)
        
        return U16a, U16b
    
    
    def read_calc_parameters(self):
        '''
        Read the calibration coefficients
        In memory these are stored under subindex
            1: Coeff. A
            2: Coeff. B
            3: Coeff. C
            4: Maximum Wavelength (1st 16 bits)
            4: Minimum Wavelength (2nd 16 bits)
        '''
        
        CoefficientIndex = ct.c_uint16(8204)
        
        # Get the coefficients from motor memory
        coeffs = []
        for i in range(4):
            ObjectSubIndex = ct.c_uint16(i + 1)
            pData = ct.c_uint32()
            ret = self.get_object(CoefficientIndex, ObjectSubIndex, pData)
            coeffs.append( ret )
        
        # Convert U32 to doubles
        a, b, c = [self.U32_to_double(cf) for cf in coeffs[:-1]]
        
        # Parse the min and max ranging
        MIN, MAX = self.split_number(coeffs[-1])
        MIN /= 10
        MAX /= 10
        
        if VERBOSE:
            print ('Read calibration coefficients: A = {:}, B = {:}, C = {:}'.format(a,b,c))
            print ('Wavelength Min: {:} nm, Max: {:} nm'.format(MIN, MAX))
        
        # set private internal class parameters 
        self._A = a
        self._B = b
        self._C = c
        self._MIN_WAVELENGTH = MIN
        self._MAX_WAVELENGTH = MAX 
        
        return a, b, c, MIN, MAX
    
    def connect(self):
        '''
        Connect to motor using the MC_Connect.vi logic
        '''
        self._connect()
        self.read_stored_position()
        self.read_calc_parameters()
        self.__check_lion_type__('blue')
        self.get_position_is()
        self.get_position_limits()
    
    def store(self):
        '''
        Store - send command to flash the EPROM data... in hex:
            73 - S
    
            61 - A
            76 - V
            65 - E
        '''
        
        ObjectIndex = ct.c_uint16(4112)
        ObjectSubIndex = ct.c_uint16(1)
        
        
        ## hex(1702257011) == 65766173   ##
        ## int(0x65766173) == 1702257011 ##
        
        # Convert our SAVE (EVAS sent to EPROM) hex string to int32
        SAVE = 1702257011
        save_code = ct.c_uint32(SAVE)
        
        self.set_object(ObjectIndex, ObjectSubIndex, save_code)
    
    def write_actual_position(self, position):
        '''Write the position to the laser'''
    
        if not isinstance(position, ct.c_long):
            raise TypeError('Position is not c_long')
        
        Data = position
        
        ObjectIndex = ct.c_uint16(8321)
        ObjectSubIndex = ct.c_uint16(0)
        
        self.set_object(ObjectIndex, ObjectSubIndex, Data)
        
        # save in memory
        self.store()
        
        
    
    def wavelength_to_position(self, wavelength):
        '''Convert a wavelength to motor position'''
        y = wavelength
        A, B, C = self._A, self._B, self._C
        
        # check that the sqrt arg is > 0
        if B**2/(4*A**2) - (C - y)/A < 0:
            print ('WARNING: wavelength_to_position() square root of negative number is invalid')
            return 0
        
        # Calculate if we add or subtract the sqrts
        if A < 0:
            f1 = self.position_to_wavelength(0)
            f2 = self.position_to_wavelength(5000)
        else:
            f1 = self.position_to_wavelength(5000)
            f2 = self.position_to_wavelength(0)
        
        # determine the sign
        sign = +1 if f1 > f2 else -1
        
        position = -B/(2*A) + sign*(math.sqrt(B**2/(4*A**2) - (C - y)/A))
        
        return int(position)
    
    def position_to_wavelength(self, position):
        '''Convert motor position to a wavelength in nm'''
        x = position
        A, B, C = self._A, self._B, self._C
        self._wavelength = A*x**2 + B*x + C
        
        if VERBOSE:
            print ('Motor position {:}'.format(x))
            print ('Wavelength at {:.3f} nm'.format(self._wavelength))
        
        return self._wavelength
    
    
    #===========================================================================
    # print (laser.wavelength) # print current wavelength
    # laser.wavelength = 2050  # set wavelength to 2050 nm
    #===========================================================================
    
    @property
    def wavelength(self):
        ''' Wavelength getter method'''
        position = self.read_stored_position()
        print('read_stored_position', position)
        wavelength = self.position_to_wavelength(position)
        return wavelength
    
    @wavelength.setter
    def wavelength(self, wavelength_nm ):
        ''' Wavelength setter method'''
        self.move_to_wavelength(wavelength_nm)
    



#===============================================================================
# Laser diode and peizo controller parameters for PilotPC
#===============================================================================
DEFAULT_PORT = '/dev/ttyUSB0'
DEFAULT_BAUDRATE = 57600
DEFAULT_TIMEOUT = 0.1

CURRENT_MIN = 0     # mA (laser diode)
CURRENT_MAX = 150   # mA (laser diode)
VOLTAGE_MIN = -13.5 # V  (piezo controller)
VOLTAGE_MAX = +13.5 # V  (piezo controller)



class LionPilotPC(object):
    '''
    This class implements the control of the Lion Laser diode (PilotPC) and
    fine wavelength tuning using the piezo controller
    
    NOTE: to make this object work you may have to find the COM port connection
    under device manager in windows then:
        right click > properties > port settings > baud rate set to 57600
    
    '''
    
    def __init__(self, port = DEFAULT_PORT, baudrate = DEFAULT_BAUDRATE):
        
        print ('Initilising connection to laser diode... ', end = '')
        
        self.ser = serial.Serial(port, baudrate, timeout = DEFAULT_TIMEOUT)
        print(port)
        
        if self.ser.is_open:
            print ('OK')
            print ('instrument identifies as : {:}'.format(self.cmd('*IDN?')))
            
        else:
            print ('Connection failed... terminating session')
            print ('Try going to device manager and changing {:} baudrate to {:}'.format(port,baudrate))
            exit()
            
        # Turn on the TEC if it's been turned off (for whatever reason)
        if not self.TEC_status():
            self.TEC_on()
        
        if not self.piezo_status():
            self.piezo_on()
            
        self.disable_echo()
            
    def disconnect(self):
        '''Terminate connection to laser diode controller'''
        try:
            if self.ser.is_open:
                self.ser.close()
                print ('Laser diode connection closed.')
        except:
            pass  
    
    def recv(self):
        '''Receive response from serial device and parse new line chars'''
        return self.ser.read_all().decode().strip()
    
    
    def cmd(self, command):
        '''Issue command to serial device - note must have carriage return i.e. \r'''
        
        # Format command string with our carriage return
        s = '{:}\r'.format(command)
        
        if VERBOSE:
            print ('writing command {:} to laser diode'.format(command.encode('utf-8')))
        
        # encode our command in binary
        self.ser.write(s.encode('utf-8'))
        
        time.sleep(DEFAULT_TIMEOUT)
        
        # Return the response
        return self.recv()
        
    def operation_complete(self):
        '''Checks if the current operation has finished'''
        return self.cmd('*OPC?')
    
    def disable_echo(self):
        '''Prevent echo of commands in return strings'''
        self.cmd(':System:echo 0')
    
    def enable_echo(self):
        '''Enable echo of commands in return strings'''
    
        self.cmd(':System:echo 1')
    
    
    def laser_status(self):
        '''Check if the laser is on - return 1 if ON, 0 for OFF'''
        resp = self.cmd(':Laser:status?')
        return 1 if resp == 'ON' else 0
    
    def on(self):
        '''Turn the laser on if it's off'''
        if not self.laser_status():
            resp = self.cmd(':Laser:status 1')
            time.sleep(1.5)
            return resp
    
    def off(self):
        '''Turn the laser off if it's on'''
        if self.laser_status():
            resp = self.cmd(':Laser:status 0')
            return resp

    def __del__(self):
        self.disconnect()

    def _get_current(self):
        '''Private method for getting the laser diode current'''
        resp = self.cmd(':Laser:current?')
        return float(resp)
    
    def _set_current(self, current_mA):
        '''Private method of setting the current : call using laser.current property'''
        if CURRENT_MIN <= current_mA <= CURRENT_MAX:
            resp = self.cmd(':Laser:current {:} mA'.format(current_mA))
            return resp
        else:
            print ('Current {:} outside of min max range [{:}, {:}] mA'.format(current_mA, CURRENT_MIN, CURRENT_MAX)) 
    
    @property
    def current(self):
        return self._get_current()
    
    @current.setter
    def current(self, c):
        self._set_current(c)

    
    def TEC_status(self):
        '''Check to see if the temperature controller is on'''
        resp = self.cmd(':TEC:enable?')
        return 1 if resp == 'ON' else 0
    
    def TEC_on(self):
        '''Turn the TEC on'''
        self.cmd(':TEC:enable 1')
        
    # I see no good reason for why the TEC should ever be turned off so I'm
    # not going to implement this for now
    
    def TEC_temperature(self):
        '''Get the temperature of the TEC right now'''
        resp = self.cmd(':TEC:temperature?')
        return float(resp)
    
    # I also can't see a good reason to implement setting the TEC temperature
    # for now so will also omit from the code for now

    def piezo_version(self):
        '''Check rthe piezo version'''
        resp = self.cmd(':Piezo:version?')
        return resp

    def piezo_installed(self):
        '''Check if the piezo option is installed'''
        resp = self.cmd(':Piezo:installed?')
        return 1 if resp == '1' else 0
    
    def piezo_status(self):
        '''Check if Piezo's are enabled'''
        resp = self.cmd(':Piezo:enable?')
        return 1 if resp == 'ON' else 0
    
    def piezo_on(self):
        '''Turn on the piezo controller'''
        if not self.piezo_status():
            self.cmd(':Piezo:enable 1')
    
    def piezo_off(self):
        '''Turn off the piezo controller'''
        if self.piezo_status():
            self.cmd(':Piezo:enable 0')
        
    
    def _get_piezo_voltage(self):
        '''Private piezo voltage getter'''
        resp = self.cmd(':Piezo:offset?')
        return float(resp)


    def _set_piezo_voltage(self, voltage):
        '''Private method for setting piezo voltage'''
        if VOLTAGE_MIN <= voltage <= VOLTAGE_MAX:
            self.cmd(':Piezo:offset {:.3f}'.format(voltage))
        else:
            print ('Voltage {:} is outside peizo min max range [{:}, {:}] V'.format(voltage, VOLTAGE_MIN, VOLTAGE_MAX))
    
    @property
    def piezo(self):
        '''Get the piezo voltage for fine wavelength adjustment tuning'''
        return self._get_piezo_voltage()
    
    @piezo.setter
    def piezo(self, v):
        '''Setter object for piezo voltage'''
        self._set_piezo_voltage(v)
        


    

class LionLaser(object):
    
    '''
    Convenience wrapper for the motor and pilotPC classes
    '''
    
    def __init__(self):
        self.motor = LionMotor()
        self.diode = LionPilotPC()
        
    def __del__(self):
        if hasattr(self, 'motor'):
            self.motor.__del__()
        if hasattr(self, 'diode'):
            # self.diode.off()
            self.diode.__del__()



if __name__ == '__main__':

    # example usage
    # 0.234nm tuning over a 26V piezo range
    # v_range = 26
    # del_nm_per_v = 0.234/v_range
    # v_min = -v_range/2.
    # v_max = v_range/2.
    # n_vs = 10
    # vs = np.linspace(v_min, v_max, n_vs)
    # print(vs)

    # laser = LionLaser()
    # # laser.diode.on()

    # # laser.diode._set_piezo_voltage(0.0)

    # wl0 = 2039.0
    # laser.motor.wavelength = wl0
    # print(laser.motor.wavelength)
    # print('Start wavelength is {}um'.format(round(wl0, 3)))
    # del_wl = 1.00
    # n_points = 6
    # wls = np.linspace(wl0-int(n_points/2)*del_wl, wl0+int(n_points/2)*del_wl, n_points+1)
    # print(wls)

    # time.sleep(1)

    # for i, wl in enumerate(wls):
    #     laser.motor.wavelength = wl
    #     time.sleep(1)
    #     if i == int(n_points/2):
    #         for v in vs:
    #             laser.diode._set_piezo_voltage(v)
    #             print(round(laser.motor.wavelength+(v*del_nm_per_v), 6))
    #             time.sleep(2)
    #         laser.diode._set_piezo_voltage(0.0)
    
    # laser.motor.wavelength = wl0
    # # laser.diode._set_piezo_voltage(0.0)
    # # time.sleep(1)
    # laser.diode.off()


    # version = laser.diode.piezo_version()
    # print(version)
    # installed = laser.diode.piezo_installed()
    # print(installed)
    # status = laser.diode.piezo_status()
    # print(status)

    # v0 = laser.diode._get_piezo_voltage()
    # print('Piezo voltage is {}V'.format(v0))

    # v1 = -13.5
    # laser.diode._set_piezo_voltage(v1)

    # v2 = laser.diode._get_piezo_voltage()
    # print('Piezo voltage is {}V'.format(v2))

    # laser = LionMotor()
    # print(laser.wavelength)
    # wl = 2032
    # laser.wavelength = wl
    # print(laser.get_position_is())
    
    # print(laser.wavelength)
    # laser = LionPilotPC()
    # laser = LionLaser()
#    print(laser.diode.laser_status())
#    laser.diode.on()
#    print(laser.diode.laser_status())
    # print(laser.motor.wavelength)
#    laser.motor.wavelength = 2050
#    print(laser.motor.wavelength)


#    laser_p = LionPilotPC()
#    print('laser status is {}'.format(laser_p.laser_status()))
#    laser_p.on()
#    time.sleep(2)
#    laser_p.off()
#    print('laser status is {}'.format(laser_p.laser_status()))

#    print(laser_p.laser_status())
   #laser_c = LionMotor()
   #laser_c.wavelength = 2032.84
#    laser_c.wavelength = 2020
#    laser_c.set_enable_state()
#    laser_c.set_enable_state()
#    laser_c.move_to_wavelength(1800)
   #print(laser_c.get_position_is())
#    print(laser_c.read_stored_position())
#    laser_c.
#    laser_c.connect()
#    print(laser_c.wavelength)
#    laser_c.wavelength = 2050
#    print(laser_c.wavelength)
#    print (laser.wavelength)
    
#    laser_c.clear_fault()
#    actual_offset = laser_c.get_position_is()
# #    print (actual_offset.value)
# #    print(laser_c.read_calc_parameters())
# #    laser_c.move_to_wavelength(2000)
# #    print(laser_c.read_stored_position())
#    laser_c.write_actual_position(10)
#    print(laser_c.read_stored_position())
#    laser_c.store()
   
#    laser_c.__calibrate_relative__(50)
   




#            1. Move laser to 2032.84 nm , 'nm\n'
#            2. print(laser.get_position_is())

    
    # laser.wavelength = 2032.84
#    print(laser.get_position_is()
#    wls = np.arange(2000, 2075, 5)
#    for wl in wls:
#        laser.wavelength = wl
#        print (laser.wavelength)
#        time.sleep(5)
#    laser.wavelength = 2052
#    print(laser.get_position_is())
#    print(laser.wavelength)
#     laser.wavelength = 2089
#     laser.wavelength = 2030

    # laser = LionLaser()
    # status_p = laser.diode.piezo_status()
    # status_p = laser.diode.piezo_status()
    # laser.diode.off()
    # laser.diode.on()
    # time.sleep(5)
    # status_d = laser.diode.laser_status()
    # version = laser.piezo_version()
    # print(version)
    # installed = laser.piezo_installed()
    # print(installed)

    # status = diode.piezo_status()
    # print(status_p, status_d)
    # laser.piezo_off()
    # v = laser._get_piezo_voltage()
    # print(v)
    # status = laser.piezo_status()
    # print(status)
    # laser.piezo_off()
    # status = laser.piezo_status()
    # print(status)
#    print (laser.motor.wavelength)
#     print (laser.diode.laser_status())
#     laser.diode.on()
#     print(laser.diode.TEC_temperature())

#     for wl in [2020, 2030, 2040]:
#         laser.wavelength = wl
#         time.sleep(4)
#     time.sleep(1)
#     laser.wavelength = 2045
#     print(laser.get_position_is())
    print('Instantiated!')