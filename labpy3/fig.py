
from __future__ import print_function, division
import time, warnings, datetime, os, itertools

import matplotlib as mpl
mpl.use('qt5agg')
import matplotlib.pyplot as plt
from matplotlib import cm
from mpl_toolkits.mplot3d import Axes3D
from scipy.stats import linregress
from scipy.ndimage.filters import gaussian_filter
import numpy as np
import collections
# os.setuid(350118)
# LR 12/07/17
try:
	import seaborn as sns
	sns.set_context("paper", font_scale=2.3, rc={'axes.facecolor': 'white',
												  "font.family": "serif"})
												  #"font.serif": ["Times"]})#sans-
	sns.set_style("ticks", {"xtick.major.size": 7,
							"xtick.minor.size": 4,
							"ytick.major.size": 7,
							"ytick.minor.size": 4,
							"xtick.direction": "in",
							"ytick.direction": "in",
							"axes.linewidth": 2.75})
except:
	print ('seaborn module is not installed... no pretty plots for you!')

_fig_number = 0

class fig(object):

	def __init__(self, *data):
		super(fig, self).__init__()
		
		# Unique ID for keeping track of plot windows
		global _fig_number
		self.fig_number = _fig_number
		_fig_number += 1


		self.x_data = []
		self.y_data = []
		self.n_y_data = 1

		self.x_scale = 1
		self.y_scale = 1

		self.x_range = [None, None]
		self.y_range = [None, None]

		self.update_data(data)

		self.x_label = ''
		self.y_label = ''
		self.labelpad = 10
		self.axfontweight = 300

		self.joined = True
		self.plotted = False
		
		self.figsize = (10, 6.25)

		self.legend = None
		self.legend_loc = 'best'
		self.legend_box = True
		self.bbox = None
		

		self.tick_lab = 'plain'
		self.tick_ax = 'both'
		self.tick_offset = False
		self.logx = False
		self.logy = False
		
		self.linewidth = 2.5
		self.colour = '#00035b'

		self.xerr = None
		self.yerr = None

		self.marker = ''
		self.markers = []
		self.markerline = False

		self.markersize = 12
		self.capsize = 5
		self.elinewidth = 2.
		
		self.regression = False

		self.annotate = []
		self.annotate_xys = []  # each element should be of the form [(xi,yi), (xf,yf)] for start and end coords
		self.annotate_size = 14.0
		self.arrow_colour = 'k'
		self.arrow_width = 0.1
		self.headwidth = 0.2
		self.headlength = 0.4

		self.annotate_imgs = []
		self.annotate_img_xys = []
		self.annotate_zoom = 1.0


	def update_data(self, data):
		if data is None:
			return
		
		# Find number of layers on the data sets
		onion, old_layer = data, []
		array_lengths, array_types, data_len = [], [], []
		try:
			i = 0
			while not isinstance(onion, (float, int, np.int32, np.float64)):
				array_lengths.append(len(onion))
				array_types.append(type(onion))
				old_layer = onion
# 				print (onion)
				onion = onion[0]
				i += 1
		except:
			pass

# 		print ('data (onion) has {:} layers'.format(i))
# 		print ('with structure {:}'.format(array_lengths))

		case1 = array_lengths[-1] == 2 and array_lengths[0] == 1   # [(x1,y1),(x2,y2)...]
		case2 = array_lengths[-2] >= 2 and array_lengths[-1] > 2   # [xdata, ydata1, ydata2, ...]
		case3 = array_lengths[-2] == 1 							   # ydata
		case4 = array_lengths[-2] == 2 and array_lengths[-1] > 2 and len(array_lengths) >= 3  # [(xdata1, ydata1),(xdata2, ydata2),...]
		
		
		if array_lengths[0] == 1:
			data = data[0]

		if case4:
			self.x_data = []
			self.y_data = []
			
			for d in data:
				if not isinstance(d[0], (np.ndarray)):
					self.x_data.append(np.array(d[0]))
				else:
					self.x_data.append(d[0])
				if not isinstance(d[1], (np.ndarray)):
					self.y_data.append(np.array(d[1]))
				else:
					self.y_data.append(d[1])

				
			self.n_y_data = array_lengths[-3]
# 			print ('Case 4')
			
		elif case3:
			# Case (3)
			self.y_data = np.array(data)
			self.x_data = np.arange(0,len(data))
			self.n_y_data = 1
# 			print ('Case 3')
			
		elif case2:
			# Case (2)
			if not isinstance(data[0], (np.ndarray)):
				self.x_data = np.array(data[0])
			else:
				self.x_data = data[0]
			
			
			self.n_y_data = array_lengths[-2] - 1
			self.y_data = []
			
			for i in range(self.n_y_data):
				d = data[i+1]
				
				if not isinstance(d, (np.ndarray)):
					d = np.array(d)
				self.y_data.append(d)
			
# 			print ('Case 2')
			
		elif case1:
			# Case (1)
			if not isinstance(data, (np.ndarray)):
				data = np.array(data)
			self.x_data = data[:, 0]
			self.y_data = data[:, 1]
			self.n_y_data = 1
# 			print ('Case 1')

		else:
			AttributeError("Unable to parse data :(")


	def plot(self, target='screen', filename=''):

		style = ''

		if not len(self.annotate_imgs) == len(self.annotate_img_xys):
			raise RuntimeError('Number of annotation images xy positions does not match the number of annotations')


		fig = plt.figure(self.fig_number, figsize=self.figsize)
		ax = fig.add_subplot(111)
		
		# Add some sexy major and minor ticks
		ax.get_xaxis().set_minor_locator(mpl.ticker.AutoMinorLocator())
		ax.get_yaxis().set_minor_locator(mpl.ticker.AutoMinorLocator())
		ax.tick_params(which='major', width=1.3, top = 'on', right = 'on')
		ax.tick_params(which='minor', width=1.15, top = 'on', right = 'on')
			
		markers = ['o', '^', 's', 'D', '*', 'v', '>','<'] if not self.markers else self.markers
		colours = ['#00035b', '#e50000', '#06470c', '#9a0eea', '#f97306', '#06c2ac', '#653700']
		# Figure out if we need to unpack the error bars for each dataset
		try:
			if isinstance(self.yerr[0], (tuple, list, np.ndarray)):
				unpack_yerr = True
			else:
				unpack_yerr = False
		except:
			unpack_yerr = False
		try:
			if isinstance(self.xerr[0], (tuple, list, np.ndarray)):
				unpack_xerr = True
			else:
				unpack_xerr = False
		except:
			unpack_xerr = False
		
		for i in range(self.n_y_data):
			# Do linear regression if specified and if we are not using log axes
			if self.regression and (not self.logx and not self.logy):
				m, c, r_value, p_value, std_err = linregress(self.x_data, self.y_data[i])
				self.gradient, self.intercept = m, c

				# Calculate the standard error between slope and the y-data
				std_err = (sum([((y - (m*x + c))**2) for x, y in zip(self.x_data, self.y_data[i])])/(len(self.y_data[i])))**0.5
				
				# take the minimum x value
				xmin = min([self.x_range[0], min(self.x_data)]) if self.x_range[0] is not None else min(self.x_data)
				xmax = max([self.x_range[1], max(self.x_data)]) if self.x_range[1] is not None else max(self.x_data)
				
				# Plot the regression
				xs = [xmin, xmax]
				ys = [m*x + c for x in xs]
				plt.plot(xs, ys, label='Regression')
				
				if self.yerr is None:
					self.yerr = std_err
				
			# Marker, legend and error bar handling
			if not self.joined:
				if self.marker:
					m = self.marker
				else:
					m = markers[i%len(markers)]
			elif self.markerline:
				if self.marker:
					m = '-' + self.marker
				else:
					m = '-' + markers[i % len(markers)]
			else:
				m = ''

			c = colours[i%len(colours)] if self.n_y_data > 1 else self.colour
			label = self.legend[i] if self.legend is not None else ''
			xerr = self.xerr[i] if unpack_xerr else self.xerr
			yerr = self.yerr[i] if unpack_yerr else self.yerr
			
			# Final round of parsing to plot different cases
			x_data = self.x_data[i] if not isinstance(self.x_data[0], (float, int, np.float64, np.int32)) else self.x_data
			y_data = self.y_data[i] if self.n_y_data > 1 else self.y_data
			if isinstance(y_data, list):
				y_data = y_data[0]


			# Plot the dataset
			line = plt.errorbar(x_data/self.x_scale, y_data/self.y_scale,
							label=label, xerr=xerr, yerr=yerr, fmt=m, color=c,
							markersize=self.markersize, capsize=self.capsize,
							elinewidth=self.elinewidth, linewidth=self.linewidth)
			# Handle errorbar style
			if self.xerr is not None or self.yerr is not None:
				caps = line[1]
				for cap in caps:
					cap.set_markeredgewidth(self.linewidth)
				
				
		# Plot formatting
		if self.x_range[0] is not None: plt.xlim(xmin=self.x_range[0])
		if self.x_range[1] is not None: plt.xlim(xmax=self.x_range[1])
		if self.y_range[0] is not None: plt.ylim(ymin=self.y_range[0])
		if self.y_range[1] is not None: plt.ylim(ymax=self.y_range[1])


		if self.annotate:
			font_properties = dict(size=self.annotate_size)
			arrow = dict(arrowstyle = "simple,head_length={},head_width={},tail_width={}".format(self.headlength, self.headwidth, self.arrow_width),
						 ec = self.arrow_colour,
						 fc = self.arrow_colour)

			for ann, xy in zip(self.annotate, self.annotate_xys):
				offsetbox = mpl.offsetbox.TextArea(ann, textprops=font_properties, minimumdescent=False)

				start, end = xy
				ab = mpl.offsetbox.AnnotationBbox(offsetbox, start,
										xybox=end,
										xycoords='axes fraction',
										boxcoords='axes fraction',
										arrowprops=arrow,
										frameon=False)
				ax.add_artist(ab)



		# Handle any images used for annotating the figure
		if self.annotate_imgs:
			i = 0
			for img, xy in zip(self.annotate_imgs, self.annotate_img_xys):
				# add a annotation images
				arr_hand = plt.imread(img)#, format='png')

				# handle the zoom of annotation (number or array?)
				if isinstance(self.annotate_zoom, (float, int)):
					zoom = self.annotate_zoom
				elif isinstance(self.annotate_zoom, (list, np.ndarray)):
					zoom = self.annotate_zoom[i]
					i += 1

				# Add an image at the specified coordinates
				imagebox = mpl.offsetbox.OffsetImage(arr_hand, zoom=zoom)
				ab = mpl.offsetbox.AnnotationBbox(imagebox, xy,
												xybox=xy,
												xycoords='axes fraction',
												boxcoords='axes fraction',
												frameon=False)
				ax.add_artist(ab)


		# Legend properties
		if self.legend != None:# and len(self.legend) < 5:
			if self.bbox is None:
				leg = ax.legend(loc=self.legend_loc, frameon=self.legend_box)
			else:
				leg = ax.legend(loc=self.legend_loc, frameon=self.legend_box, bbox_to_anchor=self.bbox)
			if self.legend_box:
				leg.get_frame().set_edgecolor('k')
				leg.get_frame().set_linewidth(1.0)
		
		# Log axes
		if self.logx:
			ax.set_xscale("log")
		if self.logy:
			ax.set_yscale("log")
		
		# Axis labels
		ax.set_xlabel(self.x_label, weight = self.axfontweight)
		ax.set_ylabel(self.y_label, weight = self.axfontweight)
		ax.xaxis.labelpad = self.labelpad
		ax.yaxis.labelpad = self.labelpad
		
		# This no longer works for some reason, removes the offset from axes ticks
		#ax.ticklabel_format(style=self.tick_lab, axis = self.tick_ax, useOffset=self.tick_offset)
		ax.ticklabel_format(style=self.tick_lab, axis = self.tick_ax, useOffset=self.tick_offset)
		#plt.draw()
		
		# TODO: This part should be inherited as a method from .fig
		if target == 'screen':
			plt.show()

		if target == 'file':
			if os.path.exists(filename):
				if filename.endswith('.png'):
					filename = filename.split('.png')[0]
					filename += ' ' + timestamp() + '.png'
				elif filename.endswith('.pdf'):
					filename = filename.split('.pdf')[0]
					filename += ' ' + timestamp() + '.pdf'
			if filename == '':
				filename = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'fig{}.png'.format(timestamp()))
			self.filename = filename
			fig.savefig(filename, bbox_inches='tight')
		
		self.plotted = True

		plt.close()
#		os.chmod(filename, 777)

	def write_to_csv(self, filename = '', metadata_kvps = {}, **kwargs):
		if filename == '':
			try:
				filename = self.filename+'.csv'
			except:
				filename = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'fig.csv')
		self.filename = filename

		multiple_x_data = True if not isinstance(self.x_data[0], (int, float)) else False

		data = []
		if not multiple_x_data:
			data.append(self.x_data)

		for i, d in enumerate(self.y_data):
			if multiple_x_data:
				data.append(self.x_data[i])
			data.append(d)
		
		# Transpose?
		try:
			data = [list(x) for x in zip(*data)]
		except:
			print ("This needs to be debugged:")
			print ("data was: {:}".format(data))
			print ("x_data was: {:}".format(self.x_data))
			print ("y_data was: {:}".format(self.y_data))
			data = []

		labels = []
		labels.append(self.x_label)

		if self.legend:
			for elem in self.legend:
				labels.append(elem)
				if multiple_x_data:
					labels.append(self.x_label)
		else:
			labels.append(self.y_label)


		metadata = {
			'Original filename':filename, 
			'Plotted':self.plotted,
			'Number of Y datasets':self.n_y_data}

		metadata.update(metadata_kvps)

		write_to_csv(data, filename, metadata, labels, **kwargs)
		os.chmod(filename, 777)

class contour(object):

	def __init__(self, x, y, z):
		self.x = x
		self.y = y
		self.z = z

		self.n_lines = 5
		self.linewidth = 0.6

		self.n_levels = 1000
		self.filter = True
		self.sigma = 0.01

		self.cmap = plt.cm.RdYlBu_r
		self.figsize = (14, 7)
		
		self.title = ''
		self.title_size = 20
		self.x_label = ''
		self.y_label = ''

		self.ticks = True
		self.xax_tick_dp = 0
		self.yax_tick_dp = 0
		
		self.cbar_ticks = []
		self.cbar_dp = None
		self.cbar_fmt = 'f'

		self.major_dir = 'in'
		self.major_w = 1.75
		self.major_l = 10

		self.minor_dir = 'in'
		self.minor_w = 1.5
		self.minor_l = 5

		self.plotted = False


	def plot(self, target='screen', filename=''):
		_fig, ax = plt.subplots(figsize=self.figsize)
		
		if self.title:
			_fig.suptitle(self.title, fontsize=self.title_size)
		
		if self.filter:
			self.z = gaussian_filter(self.z, sigma=self.sigma)

		if self.n_lines > 0:
			ax.contour(self.x, self.y, self.z, self.n_lines, colors='k', linewidths=self.linewidth)
		elif isinstance(self.n_lines, (list, np.ndarray)):
			ax.contour(self.x, self.y, self.z, levels=self.n_lines, colors='k', linewidths=self.linewidth)
		levels = np.linspace(self.z.min(), self.z.max(), self.n_levels)
		cax = ax.contourf(self.x, self.y, self.z, levels=levels, cmap=self.cmap)
			
		# ColourBar tick options
		cbar_ticks = [self.z.min(), self.z.max()] if not self.cbar_ticks else self.cbar_ticks
		cbar = _fig.colorbar(cax, ax=ax, ticks=cbar_ticks)
		strfmt = '{:.'+str(self.cbar_dp)+self.cbar_fmt+'}'
		
		if self.cbar_ticks:
			cbar.ax.set_yticklabels([strfmt.format(tick) for tick in self.cbar_ticks])
		elif self.cbar_dp == -1:
			cbar.ax.set_yticklabels([int(self.z.min()), int(self.z.max())])
		elif self.cbar_dp >= 0:
			#cbar.ax.set_yticklabels([round(self.z.min(), self.cbar_dp), round(self.z.max(), self.cbar_dp)])
			cbar.ax.set_yticklabels([strfmt.format(self.z.min()), strfmt.format(self.z.max())])
		else:
			cbar.ax.set_yticklabels([self.z.min(), self.z.max()])

		ax.set_xlabel(self.x_label)
		ax.set_ylabel(self.y_label)

		if self.ticks:
			# Add a new axes overlay
			newax = _fig.add_axes(ax.get_position())

			# Patch for inward facing ticks (contourf hides them!)
			x = ax.get_xticks()
			y = ax.get_yticks()


			# Hide old axes
			ax.yaxis.set_visible(False)
			ax.xaxis.set_visible(False)

			# Make plot transparent
			newax.patch.set_visible(False)

			# Set the axes names
			newax.set_xlabel(self.x_label)
			newax.set_ylabel(self.y_label)

			# Adjust the limits to the data set min/max
			newax.set_xlim([min(self.x), max(self.x)])
			newax.set_ylim([min(self.y), max(self.y)])

			# Automatically find best place for major minor ticks
			newax.get_xaxis().set_minor_locator(mpl.ticker.AutoMinorLocator())
			newax.get_yaxis().set_minor_locator(mpl.ticker.AutoMinorLocator())

			# Set the new axes tick labels as the old values
			newax.set_xticklabels(x)
			newax.set_yticklabels(y)
			
			# Set the formatting strings for the ticks
			newax.xaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.'+str(self.xax_tick_dp)+'f'))
			newax.yaxis.set_major_formatter(mpl.ticker.FormatStrFormatter('%.'+str(self.yax_tick_dp)+'f'))

			# Finally set the size. length, width and direction for the ticks
			newax.tick_params(which='major', width=self.major_w, length=self.major_l, direction=self.major_dir)
			newax.tick_params(which='minor', width=self.minor_w, length=self.minor_l, direction=self.minor_dir)

		if target == 'screen':
			plt.show()
		else:
			if not filename:
				raise AttributeError('Filename required')
			if not filename.endswith('.pdf'):
				filename += '.pdf'
			# Patch white lines between levels on pdf export
			for c in cax.collections:
				c.set_edgecolor("face")
			_fig.savefig(filename, bbox_inches='tight')

		self.plotted = True

		plt.close()
		os.chmod(filename, 777)

class surf(object):

	def __init__(self, X, Y, Z):
		self.X = X
		self.Y = Y
		self.Z = Z

		self.x_label = 'X'
		self.y_label = 'Y'
		self.z_label = 'Z'

		self.font_scale = 1.75

		self.figsize = (12,8)
		self.linewidth = 0.3
		self.cmap = cm.jet

		self.log = False
		self.view_init = (30, 320)

		self.plotted = False

	def update_data(self):
		self.X = np.array(self.X) if not isinstance(self.X, np.ndarray) else self.X 
		self.Y = np.array(self.Y) if not isinstance(self.Y, np.ndarray) else self.Y
		self.Z = np.array(self.Z) if not isinstance(self.Z, np.ndarray) else self.Z

		if self.log:
			# if we have a log plot set all values less than zero to 1
			self.Z[self.Z <= 0] = 1
			self.Z = np.log10(self.Z)


	def plot(self, target = 'screen', filename = ''):

		self.update_data()

		try:
			sns.set_context("paper", font_scale=self.font_scale, rc={'axes.facecolor': 'white',
														  "font.family": "serif"})
		except:
			pass

		_fig = plt.figure(figsize=self.figsize)
		ax = _fig.gca(projection='3d')

		X, Y = np.meshgrid(self.X, self.Y)

		# Plot the surface.
		surf = ax.plot_surface(X, Y, self.Z, cstride=1, rstride=1, cmap=self.cmap, vmin=self.Z.min(), vmax=self.Z.max(), linewidth=self.linewidth)

		ax.set_xlabel(self.x_label,labelpad=25);
		ax.set_ylabel(self.y_label, labelpad=25);
		ax.set_zlabel(self.z_label, labelpad=20);

		ax.view_init(*self.view_init)


		# TODO: This part should be inherited as a method from .fig
		if target == 'screen':
			plt.show()

		if target == 'file':
			if os.path.exists(filename):
				if filename.endswith('.png'):
					filename = filename.split('.png')[0]
					filename += ' ' + timestamp() + '.png'
				elif filename.endswith('.pdf'):
					filename = filename.split('.pdf')[0]
					filename += ' ' + timestamp() + '.pdf'
			if filename == '':
				filename = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'fig{}.png'.format(timestamp()))
			self.filename = filename
#			_fig.savefig(filename, dpi=None, facecolor='w', edgecolor='w',
#						orientation='portrait', papertype=None, format=None,
#						transparent=False, bbox_inches=None, pad_inches=0.1,
#						frameon=None)
			_fig.savefig(filename, dpi=None, facecolor='w', edgecolor='w', orientation='portrait', format=None, transparent=False, bbox_inches=None, pad_inches=0.1)

		self.plotted = True
		plt.close()
		os.chmod(filename, 777)

	def write_to_csv(self, filename = '', metadata_kvps = collections.OrderedDict):

		if filename == '':
			try:
				filename = self.filename+'.csv'
			except:
				filename = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'fig.csv')
		self.filename = filename

		labels = [self.x_label, self.y_label, self.z_label]

		data = []
		i = 0

		# handle recording of n x m arrays -> pad extra empty cells with np.nan
		for x, y, z in itertools.zip_longest(*[self.X, self.Y, self.Z], fillvalue = np.nan):
			z = list(z) if not np.isnan(y) else [np.nan]*len(self.X)
			data.append([x, y] + z)
			i += 1

		metadata = collections.OrderedDict([
			('Original filename',filename), 
			('Plotted', self.plotted),
			('log plot', self.log),
			])

		metadata.update(metadata_kvps)

		write_to_csv(data, filename, metadata, labels)
		os.chmod(filename, 777)

def timestamp():
	return datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')



def write_to_csv(data, filename = '', metadata_kvps = collections.OrderedDict(), top_labels = [], left_labels = []):
	
	if os.path.exists(filename):
		filename = filename.split('.csv')[0]
		filename += ' ' + timestamp() + '.csv'
	file = open(filename, 'w')

	# Add a timestamp to the metadata
	metadata_kvps.update({'Timestamp':timestamp()})



	for key in metadata_kvps:
		file.write(key)
		file.write(', ')
		file.write(str(metadata_kvps[key]))
		file.write('\n')
	
	file.write('\n')

	if top_labels != []:
		if left_labels != []:
			file.write(' , ')
		file.write(str(top_labels[0]))
		for label in top_labels[1:]:
			file.write(', ')
			file.write(str(label))
		file.write('\n')

	for i in range(max(len(left_labels), len(data) ) ):
		if left_labels != []:
			if i < len(left_labels):
				file.write(left_labels[i])

			else:
				file.write(' ')
			file.write(', ')

		if i < len(data):
			file.write(str(data[i][0]))
			for j in range(len(data[i] )-1 ):
				file.write(', ')
				file.write(str(data[i][j+1]))
		file.write('\n')

	file.close()
	os.chmod(filename, 777)
	return filename


def unique_filename(base_fn, extension = '', suffix_style = 'decimal'):

	# Handle different suffix styles {0,1,2...}, {a,b,c...}, {0x0,0x1,0x2...}
	if suffix_style == 'decimal':
		def suf(index):
			return str(index)
	elif suffix_style == 'alpha':
		def suf(index):
			if index > 26:
				raise AttributeError('Index too high')

			return chr(index+ord('a'))
	elif suffix_style == 'hex':
		def suf(index):
			return hex(index)

	
	index = 0

	fn = base_fn.rstrip() + ' ' + suf(index) + extension

	while (os.path.isfile(fn) ):
		index += 1
		fn = base_fn.rstrip() + ' ' + suf(index) + extension

	return fn



def bar_str(f, f_max, n_tot = 20):
	"""ASCII bar charts"""
	rep = '='
	empty = ' '
	term = '|'

	string = term
	for i in range(n_tot):
		if float(i)/n_tot <= float(f)/f_max:
			string += rep
		else:
			string += empty
	string += term
	string += ' '
	string += str(int(round(f_max)))
	return string


def loadSurf(filename, delimiter = ','):
	
	# find where our dataset starts
	with open(filename, 'r') as f:
		data = f.readlines()
	for skiprows, line in enumerate(data):
		if line == '\n': break

	# get the axis labels
	labels = data[skiprows + 1].split(delimiter)

	# now fully load the dataset into numpy arrays
	data = np.loadtxt(filename, delimiter = ',', skiprows = skiprows+2)
	X, Y, Z = data[:,0], data[:,1], data[:, 2:]

	# fix array padding with nans
	X = np.array([x for x in X if not np.isnan(x)])
	Y = np.array([y for y in Y if not np.isnan(y)])
	Z = Z[:len(Y), :]

	# plot it!
	f = surf(X,Y,Z)
	f.x_label, f.y_label, f.z_label = labels
	f.plot()


if __name__ == "__main__":
	# # Test contour plot
	# x = np.array([-1, -2, -3])
	# y = np.array([4, 5, 8])
	# z = np.array([[-6, 2, 3], range(3, 6), [6,7,10]])
	#
	# f = contour(x,y,z)
	# f.n_levels = 1000
	# f.plot()

	#===========================================================================
	# case1:  [(x1,y1),(x2,y2)...]						OK - List, numpy
	# case2:  [xdata, ydata1, ydata2, ...] 				OK - List, numpy
	# case3:  ydata										OK - List, numpy
	# case4:  [(xdata1, ydata1),(xdata2, ydata2),...] 	OK - List, numpy
	#===========================================================================

#### PYTHON LIST IMPLEMENTEATION
#	f = fig([(1,2),(3,4),(5,6)]) 		 		# Case 1 OK
# 	f = fig([1,3,4],[5,6,7])   			 		# Case 2 OK
# 	f = fig([[1,3,4],[5,6,7]])					# Case 2.0 NOK --> apply  fig(*matrix)
# 	f = fig([1,3,4],[5,6,7],[7,8,9])     		# Case 2.1 OK
# 	f = fig([[1,3,4],[5,6,7],[7,8,9]])   		# Case 2.2 OK
#	f = fig([1,3,4])			 		 		# Case 3 OK
# 	f = fig([[[1,3,4],[5,6,7]],[[3,4],[7,9]]])  # Case 4 OK

#### NUMPY IMPLEMENTEATION
# 	f = fig(np.array([(1,2),(3,4),(5,6)]))								# Case 1 OK
# 	f = fig(np.array([1,3,4]),np.array([5,6,7]))   			   			# Case 2 OK
# 	f = fig(np.array([1,3,4]),np.array([5,6,7]),np.array([7,8,9]))     	# Case 2.1 OK
# 	f = fig([np.array([1,3,4]),np.array([5,6,7]),np.array([7,8,9])])    # Case 2.2 OK
# 	f = fig(np.array([1,3,4]))		 		 							# Case 3 OK
#	f = fig([[np.array([1,3,4]),np.array([5,6,7])],[np.array([3,4]),np.array([7,9])]])  					# Case 4 OK
#	f = fig(np.array([[np.array([1, 3, 4]), np.array([5, 6, 7])], [np.array([3, 4]), np.array([7, 9])]]))  	# Case 4.1 OK
#	f = fig(np.array([[[1, 3, 4], [5, 6, 7]], [[3, 4], [7, 9]]]))  											# Case 4.2 OK
#	f.plot(target='screen')


	f = fig([(1,2),(3,4),(5,6)])

# 	annotation = '/Users/lawrencerosenfeld/Google Drive/PhD Yr2/TeX/SWIR_Device_review/img/Old/grating_pic.png'
# 	xys = (0.15, 0.80)
# 	if os.path.exists(annotation):
# 		f.annotate_imgs = [annotation]
# 		f.annotate_img_xys = [xys]
# 		f.annotate_zoom = 0.10
# 
# 	f.annotate = ['Check this feature!']
# 	f.annotate_xys = [[(0.5, 0.5), (0.55, 0.7)]]
# 	f.headlength  = 0.2
# 	f.arrow_width = 0.1


#	f.x_range = (1, 5)
# 	f.y_range = (-1, 5)
# 	f.logx = True
# 	f.logy = True
# 	f.joined = False
# 	f.legend_box = True
# 	f.regression = True
# 	f.legend = 'data'
# 	f.yerr = [1,2,3,4]
# 	f.xerr = [1, 10, 100, 1000]
# 	f.marker = 's'
# 	print (f.x_data, f.y_data)
# 	print (f.fig_number)
# 	f.joined = False
# 	f.marker = 's'
# 	f.markerline = True
	# f.plot()


# 	f = fig([3,2,1,0])
# 	f.x_label = 'X axis (A.U.)'
# 	f.y_label = 'Y axis (A.U.)'
# 	f.joined = False
# 	f.plot(target='file', filename='testing.pdf')

	# write_to_csv(data = [[0,1,2],[3,4,5]], filename = 'test.csv', metadata_kvps = {'Type':0}, top_labels = ["First", "Second", "Third"], left_labels = ['l1','l2'])

	import pickle
	s = surf([1,2,3,5],[1,2],[[1,2,1,5],[3,4,3,1]])
	s.plot()
	s.write_to_csv(filename='test.csv')
	# s.write_to_csv(filename = 'test.csv')
	# print (s.X, s.Y, s.Z)
	# fname = 'test'
	# with open(fname + '.pkl', 'wb') as f:
	#     data = {'X': s.X,
	#             'Y': s.Y,
	#             'Z': s.Z,}
	#     pickle.dump(data, f)
