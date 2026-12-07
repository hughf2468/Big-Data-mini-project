import io
import json
import os
import awkward as ak
import numpy as np
import matplotlib
#Use matplotlib in "non interactive" mode.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator
import time

from rabbitmqconfig import config_channel, config_connection
from sharedstorageconfig import fs
#Unit definitions, as stored in the data files
GeV = 1.0
lumi = float(os.environ['LUMI'])
fraction = float(os.environ['FRACTION'])

'histogram setup - cell 40'
# x-axis range of the plot
xmin = 80 * GeV
xmax = 250 * GeV

# Histogram bin setup
step_size = 2.5 * GeV
bin_edges = np.arange(start=xmin, # The interval includes this value
                    stop=xmax+step_size, # The interval doesn't include this value
                    step=step_size ) # Spacing between values
bin_centres = np.arange(start=xmin+step_size/2, # The interval includes this value
                        stop=xmax+step_size/2, # The interval doesn't include this value
                        step=step_size ) # Spacing between values

#Configure rabbitmq
connection = config_connection()
channel = connection.channel()
config_channel(channel)

while True:
    #need to refresh shared storage records.
    fs.invalidate_cache()
    #Check if uncompletable tasks are detected. 
    #passive=True means it won't create the queue if it doesn't exist.
    dead_queue = channel.queue_declare("dead_tasks", durable=True, passive=True)
    dead_count = dead_queue.method.message_count
    if dead_count:
        print("Warning: uncompletable tasks detected.")
    colours = {}
    files = []
    incomplete_sessions = []
    #Now iterates over several potential agenda files.
    agenda_paths = fs.glob("shareddata/agenda/*.json")
    if not agenda_paths:
        incomplete_sessions.append("No agenda files yet")
    for apath in sorted(agenda_paths):
        #Extract corresponding session_id
        session_id = os.path.splitext(os.path.basename(apath))[0]
        #load this agenda.
        with fs.open(apath) as a:
            agenda = json.load(a)
        #collect colours for each sample name is not already present.
        for sample_name, colour in agenda["colours"].items():
            colours.setdefault(sample_name, colour)

        #Find finished outputs for this session only.
        session_finished_outs = []
        for opath in sorted(fs.glob("shareddata/output/"+session_id+"/*.npz")):
            #exclude unfinished files.
            if not opath.endswith(".tmp.npz"):
                session_finished_outs.append(opath)

        #Check for the completeness of this agenda session's tasks.
        no_finished = len(session_finished_outs)
        no_needed = agenda["n_tasks"]
        if no_finished < no_needed:
            incomplete_sessions.append("Session "+session_id+" is "+str(100*no_finished/no_needed)+"% complete.")

        #Append each found file one by one to the files list.
        files.extend(session_finished_outs)

    #Proceed to plot if there are no incomplete files.
    if not incomplete_sessions:
        break
    #otherwise wait a bit to see if they finish up.
    print("waiting for incomplete files")
    print(incomplete_sessions)
    time.sleep(5)

#close conneciton
connection.close()

#Exctract results from folder and pair with respective sample.
sample_results = {}
for f in files:
    #download the whole object into RAM first so numpy can read it like a local file.
    with np.load(io.BytesIO(fs.cat_file(f))) as d:
        #Appends results to sample_results["sample_name"] if it exists. If not, it creates a new entry.
        sample_results.setdefault(str(d['sample']), []).append((d['mass'], d['weight']))

# Define empty dictionary to hold final arrays
all_data_np = {}
for s in sample_results:
    #Extract mass and weight pairs for each sample s. Store them under a pair of dictionary entries "mass" and "weight".
    m_list=[]
    w_list=[]
    for m, w in sample_results[s]:
        m_list.append(m)
        w_list.append(w)
    all_data_np[s]={"mass": np.concatenate(m_list), "weight": np.concatenate(w_list)}

#Converting into the format expected by Cell 58.
samples={}
for s in colours:
    samples[s] = {"color":colours[s]}

#We don't really need to be using awkward arrays outside of the worker containers, but cell 58 expects them.
all_data = {}
for s in all_data_np:
    mass = ak.Array(all_data_np[s]["mass"])
    weight = ak.Array(all_data_np[s]["weight"])
    all_data[s]=ak.zip({"mass":mass, "totalWeight":weight})


'Cell 58 - unchanged from finalanalysis.py'
data_x,_ = np.histogram(ak.to_numpy(all_data['Data']['mass']),
                        bins=bin_edges ) # histogram the data
data_x_errors = np.sqrt( data_x ) # statistical error on the data

signal_x = ak.to_numpy(all_data[r'Signal ($m_H$ = 125 GeV)']['mass']) # histogram the signal
signal_weights = ak.to_numpy(all_data[r'Signal ($m_H$ = 125 GeV)'].totalWeight) # get the weights of the signal events
signal_color = samples[r'Signal ($m_H$ = 125 GeV)']['color'] # get the colour for the signal bar

mc_x = [] # define list to hold the Monte Carlo histogram entries
mc_weights = [] # define list to hold the Monte Carlo weights
mc_colors = [] # define list to hold the colors of the Monte Carlo bars
mc_labels = [] # define list to hold the legend labels of the Monte Carlo bars

for s in samples: # loop over samples
    if s not in ['Data', r'Signal ($m_H$ = 125 GeV)']: # if not data nor signal
        mc_x.append( ak.to_numpy(all_data[s]['mass']) ) # append to the list of Monte Carlo histogram entries
        mc_weights.append( ak.to_numpy(all_data[s].totalWeight) ) # append to the list of Monte Carlo weights
        mc_colors.append( samples[s]['color'] ) # append to the list of Monte Carlo bar colors
        mc_labels.append( s ) # append to the list of Monte Carlo legend labels

# *************
# Main plot
# *************
fig, main_axes = plt.subplots(figsize=(12, 8))

# plot the data points
main_axes.errorbar(x=bin_centres, y=data_x, yerr=data_x_errors,
                    fmt='ko', # 'k' means black and 'o' is for circles
                    label='Data')

# plot the Monte Carlo bars
mc_heights = main_axes.hist(mc_x, bins=bin_edges,
                            weights=mc_weights, stacked=True,
                            color=mc_colors, label=mc_labels )

mc_x_tot = mc_heights[0][-1] # stacked background MC y-axis value

# calculate MC statistical uncertainty: sqrt(sum w^2)
mc_x_err = np.sqrt(np.histogram(np.hstack(mc_x), bins=bin_edges, weights=np.hstack(mc_weights)**2)[0])

# plot the signal bar
signal_heights = main_axes.hist(signal_x, bins=bin_edges, bottom=mc_x_tot,
                weights=signal_weights, color=signal_color,
                label=r'Signal ($m_H$ = 125 GeV)')

# plot the statistical uncertainty
main_axes.bar(bin_centres, # x
                2*mc_x_err, # heights
                alpha=0.5, # half transparency
                bottom=mc_x_tot-mc_x_err, color='none',
                hatch="////", width=step_size, label='Stat. Unc.' )

# set the x-limit of the main axes
main_axes.set_xlim( left=xmin, right=xmax )

# separation of x axis minor ticks
main_axes.xaxis.set_minor_locator( AutoMinorLocator() )

# set the axis tick parameters for the main axes
main_axes.tick_params(which='both', # ticks on both x and y axes
                        direction='in', # Put ticks inside and outside the axes
                        top=True, # draw ticks on the top axis
                        right=True ) # draw ticks on right axis

# x-axis label
main_axes.set_xlabel(r'4-lepton invariant mass $\mathrm{m_{4l}}$ [GeV]',
                    fontsize=13, x=1, horizontalalignment='right' )

# write y-axis label for main axes
main_axes.set_ylabel('Events / '+str(step_size)+' GeV',
                        y=1, horizontalalignment='right')

# set y-axis limits for main axes
main_axes.set_ylim( bottom=0, top=np.amax(data_x)*2.0 )

# add minor ticks on y-axis for main axes
main_axes.yaxis.set_minor_locator( AutoMinorLocator() )

# Add text 'ATLAS Open Data' on plot
plt.text(0.1, # x
            0.93, # y
            'ATLAS Open Data', # text
            transform=main_axes.transAxes, # coordinate system used is that of main_axes
            fontsize=16 )

# Add text 'for education' on plot
plt.text(0.1, # x
            0.88, # y
            'for education', # text
            transform=main_axes.transAxes, # coordinate system used is that of main_axes
            style='italic',
            fontsize=12 )

# Add energy and luminosity
lumi_used = str(lumi*fraction) # luminosity to write on the plot
plt.text(0.1, # x
            0.82, # y
            r'$\sqrt{s}$=13 TeV,$\int$L dt = '+lumi_used+' fb$^{-1}$', # text
            transform=main_axes.transAxes,fontsize=16 ) # coordinate system used is that of main_axes

# Add a label for the analysis carried out
plt.text(0.1, # x
            0.76, # y
            r'$H \rightarrow ZZ^* \rightarrow 4\ell$', # text
            transform=main_axes.transAxes,fontsize=16 ) # coordinate system used is that of main_axes

# draw the legend
my_legend = main_axes.legend( frameon=False, fontsize=16 ) # no box around the legend

#create results folder if it doesn't exist currently.
os.makedirs("/results", exist_ok=True)
plt.savefig("/results/opendataplot.png", dpi=200)
#put output on the s3 storage
fs.put("/results/opendataplot.png", "shareddata/results/opendataplot.png")
#plt.show()


'Cell 61'

# Signal stacked height
signal_tot = signal_heights[0] + mc_x_tot

# Peak of signal
print(signal_tot[18])

# Neighbouring bins
print(signal_tot[17:20])

# Signal and background events
N_sig = signal_tot[17:20].sum()
N_bg = mc_x_tot[17:20].sum()

# Signal significance calculation
signal_significance = N_sig/np.sqrt(N_bg + 0.3 * N_bg**2) # EXPLAIN THE 0.3
print(f"\nResults:\n{N_sig = }\n{N_bg = }\n{signal_significance = }\n")