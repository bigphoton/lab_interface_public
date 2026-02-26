import pyudev

context = pyudev.Context()
num = 1
for device in context.list_devices(subsystem='usb', DEVTYPE = 'usb_device'):
    print(device.attributes.get('idVendor'))
    print(device.attributes.get('idproduct'))
    print(device.attributes.get('serial'))
    print(device.attributes.get('manufacturer'))

    # print('{}, {}'.format(device.device_type, device.device_node))
    # print('{}, {}, \n'.format(device.properties['ID_VENDOR_ID'], device.properties['ID_SERIAL']))
    # print("%02d- %s %s SerialNo: %s %s, \n".format(num, device.attributes.get('idVendor'), device.attributes.get('idProduct'), device.attributes.get('serial'), device.attributes.get('manufacturer')))
    # num +=1
