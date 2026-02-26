'''
Created on 27 Oct 2016

@author: lawrencerosenfeld
'''
# Python 3 Compatibility
from __future__ import print_function, division

import os
import numpy as np
import matplotlib.pyplot as plt
from copy import deepcopy
from scipy.optimize import curve_fit

from relative_to_absolute import absolute_data

# Gaussian curve function
def gauss(x, *p):
    A, mu, sigma, offset = p
    return A*np.exp(-(x-mu)**2/(2.*sigma**2)) + offset

# Function to fit a Gaussian and get data back from spectral scan
def fitGaussian(filename, truncate=0, plot=True):
    '''
    filename - (str) full path to *.csv file
    truncate - (int) index to truncate beginning of dataset from for ignoring
                anomolous data produced from SNSPD websocket buffer.
    '''
    # File IO
#     path = os.path.join("Labdata", date, filename)
    
    # Load data set
    data = np.genfromtxt(filename, delimiter=",", skip_header=6)
    data = deepcopy(data[truncate:, :])

    
    # initial guess based on max counts
    max_idx = data[:,1].argmax()
    peak_power = data[max_idx,0]
    p0 = [1., peak_power, 1., 0.]
    
    # Try to fit the curve
    coeff, var_matrix = curve_fit(gauss, data[:,0], data[:,1], p0=p0)
    
    # Get the wavelength min/max
    xmin, xmax = data[0,0], data[-1,0]
    x = np.linspace(xmin, xmax, len(data[:,0]))
    # Get the y data for fitted Gaussian
    yfit = gauss(x, *coeff)
    A, mu, sigma, offset = coeff
    
    # Calculate the Full Width Half Maximum (FWHM)
    FWHM = abs(2.*np.sqrt(2.*np.log(2.))*sigma)
    FWHM_low = mu - 0.5*FWHM
    FWHM_high = mu + 0.5*FWHM
    
    
    # (x,y) coordinate data points for plotting
    half_max = max(yfit)/2.0
    FWHM_x = [FWHM_low, FWHM_high]
#     FWHM_y = [half_max, half_max]
    if plot:
    # Plot it!
    fig, ax = plt.subplots()
    plt.plot(data[:,0], data[:,1], label="Data")
    plt.plot(x, yfit, label="Fit")
    # plt.plot(FWHM_x, FWHM_y, label="FWHM = {}".format(FWHM))
    plt.xlabel("Wavelength (nm)")
    plt.ylabel("Number of counts")
    plt.xlim([xmin, xmax])
    plt.legend()
    x_text_offset = 5
    y_text_offset = 50
    ax.annotate("{:.2f} nm".format(FWHM), xy=(FWHM_x[0]+x_text_offset, half_max+y_text_offset))
    ax.annotate("",xy=(FWHM_x[0], half_max), xytext=(FWHM_x[1], half_max), arrowprops=dict(arrowstyle="<->", color="r"))
#     ax.annotate("",xy=(mu, 0.0), xytext=(mu, max(yfit)), arrowprops=dict(arrowstyle="-", color="r"))
    ax.annotate("$\lambda = ${:.2f} nm".format(mu), xy=(mu,max(yfit)), xytext=(mu+20, max(yfit)+50), arrowprops=dict(arrowstyle="->", color="r"))
#     plt.show()
    fig_name = filename.split(".csv")[0] + "Annotated.pdf"
    plt.savefig(fig_name)
    
    return [c for c in coeff] + [peak_power]

if __name__ == "__main__":
    grating_periods = ["0912","0936","0960"]
    # Data folder
    date = "18-10-2016"
    data_folder = "/Users/lawrencerosenfeld/Desktop/Labdata"
    data_folder_path = os.path.join(data_folder, date)
    filename = "Spectrum SuperK grating {} 0{}.csv"
    calibration_file = os.path.join(data_folder_path, "Spectrum QCL 2050 Calibration.csv")
    temperature = 16.0 # deg C
    
    for period in grating_periods:
        path = os.path.join(data_folder_path, filename.format(period, "corrected"))
        if not os.path.exists(path):
            _file = os.path.join(data_folder, date, filename.format(period, ""))
            absolute_data(_file, calibration_file, temperature, plot=False)
        fitGaussian(path)
        