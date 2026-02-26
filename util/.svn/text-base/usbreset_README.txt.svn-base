usbreset.c

INFO
----
This script sends a reset signal to an occupied USB port for Ubuntu Linux.

Script is taken from askubuntu.com/questions/645/how-do-you-reset-a-usb-device-from-the-command-line/661#661

USAGE
-----
1. Compile the program
$ cc usbreset.c -o usbreset

2. Find the Bus and device ID of the USB device you want to reset:
$ lsusb
Bus 002 Device 003: ID 0fe9:9010 DVICO

3. Make executable
chmod +x usbreset

4. Execute programe (with sudo)
sudo ./usbreset /dev/bus/usb/002/003 
