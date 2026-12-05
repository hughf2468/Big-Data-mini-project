'Tasks (.root files) for each worker container to complete analysis of.'

import json
import os
import numpy as np
import uproot
import awkward as ak
import time
import traceback
import signal


from defs import *
from rabbitmqconfig import config_connection, config_channel

#Retrieve number of workers and worker ID
#my_id = int(os.environ["WORKER_ID"])
#num_workers = int(os.environ["N_WORKERS"])
#Retrieve fraction of all events analysed.
fraction = float(os.environ["FRACTION"])

#Load agenda made eralier
#tasks=json.load(open("/shareddata/agenda.json"))["tasks"]
#Make output directory if it doesn't already exist.
os.makedirs("/shareddata/output", exist_ok=True)

def do_task(task):
    curr_session = str(task["session_id"])
    #Make session directory if it doesn't already exist.
    os.makedirs("/shareddata/output/"+curr_session, exist_ok=True)
    #outfiles now named by id and placed in session directories.
    outfile = ("/shareddata/output/"+curr_session+"/"+str(task["task_id"])+".npz")
    #Skip if already done.
    if os.path.exists(outfile):
        return
    s = task["sample"]
    val = task["url"]
    start = time.time()
    # Open file
    tree = uproot.open(task["url"] + ":analysis")
    sample_data = []
    # Loop over data in the tree
    for data in tree.iterate(variables + weight_variables + ["sum_of_weights", "lep_n"],
                                library="ak",
                                entry_stop=tree.num_entries*fraction):#, # process up to numevents*fraction
                            #  step_size = 10000000):

        # Number of events in this batch
        nIn = len(data)

        data = data[cut_trig(data.trigE, data.trigM)]
        data = data[cut_trig_match(data.lep_isTrigMatched)]

        # Record transverse momenta (see bonus activity for explanation)
        data['leading_lep_pt'] = data['lep_pt'][:,0]
        data['sub_leading_lep_pt'] = data['lep_pt'][:,1]
        data['third_leading_lep_pt'] = data['lep_pt'][:,2]
        data['last_lep_pt'] = data['lep_pt'][:,3]

        # Cuts on transverse momentum
        data = data[data['leading_lep_pt'] > 20]
        data = data[data['sub_leading_lep_pt'] > 15]
        data = data[data['third_leading_lep_pt'] > 10]

        data = data[ID_iso_cut(data.lep_isLooseID,
                                data.lep_isMediumID,
                                data.lep_isLooseIso,
                                data.lep_isLooseIso,
                                data.lep_type)]

        # Number Cuts
        #data = data[data['lep_n'] == 4]

        # Lepton cuts

        lep_type = data['lep_type']
        data = data[~cut_lep_type(lep_type)]
        lep_charge = data['lep_charge']
        data = data[~cut_lep_charge(lep_charge)]

        # Invariant Mass
        data['mass'] = calc_mass(data['lep_pt'], data['lep_eta'], data['lep_phi'], data['lep_e'])

        # Store Monte Carlo weights in the data
        if 'data' not in s: # Only calculates weights if the data is MC
            data['totalWeight'] = calc_weight(weight_variables, data)
            # data['totalWeight'] = calc_weight(data)

        # Append data to the whole sample data list
        sample_data.append(data)

        if not 'data' in val:
            nOut = sum(data['totalWeight']) # sum of weights passing cuts in this batch
        else:
            nOut = len(data)

        elapsed = time.time() - start # time taken to process
        print("\t\t nIn: "+str(nIn)+",\t nOut: \t"+str(nOut)+"\t in "+str(round(elapsed,1))+"s") # events before and after

    #Output is concetenated awkward arrays
    result=ak.concatenate(sample_data)
    #Write to a temporary .npz (numpy) file on the shared directory.
    #We only need mass and weight for plotting.
    np.savez(outfile+".tmp.npz", sample=s, mass=ak.to_numpy(result["mass"]), weight = ak.to_numpy(result["totalWeight"]))
    #Rename when finished writing. This means that if the worker crashes, its output doesn't count.
    os.rename(outfile+".tmp.npz", outfile)

#Initialise and configure connection and channel.
connection = config_connection()
channel = connection.channel()
config_channel(channel)
#tells the broker to only assign 1 message at once. good practice for uneven tasks.
channel.basic_qos(prefetch_count=1)

#In the absence of any signal, the worker keeps running.
not_closed=True
def signal_received(signum, frame):
    print("shutdown request recieved")
    global not_closed
    not_closed=False
signal.signal(signal.SIGTERM, signal_received)
signal.signal(signal.SIGINT, signal_received)

#Constantly check for new tasks.
while not_closed:
    #recieve tasks from queue (if there are any). 
    #channel.consume() is required for use in a for loop.
    for method_frame, properties, body in channel.consume('tasks', inactivity_timeout=5):
        #if queue is empty, retry.
        if method_frame==None:
            break
        try:
            #Retrieve task from json object.
            task = json.loads(body)
            #attempt the task
            do_task(task)
        except Exception:
            #Report exception information. Turns out this was very much required.
            traceback.print_exc()
            #Requeue on failure
            channel.basic_nack(method_frame.delivery_tag, requeue=True)
        else:
            channel.basic_ack(method_frame.delivery_tag)

connection.close()

