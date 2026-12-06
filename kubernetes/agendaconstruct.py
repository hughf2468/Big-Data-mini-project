'File to call atom.build_dataset in one go. This avoids several Atlas api calls.'
import json
import pika
import os
import sys
import atlasopenmagic as atom
from defs import defs
from rabbitmqconfig import config_connection, config_channel

#helper function to load a json file if it exists.
#returns a starter dictionary if not.
def load_json_if_present(path, starter):
    if os.path.exists(path):
        with open(path) as r:
            return json.load(r)
    else:
        return starter

def json_dump(path, data):
    #write the data to a temporary file first to avoid incomplete data being read.
    #Same thing as in worker.py
    temp = path+".tmp"
    with open(temp, "w") as w:
        json.dump(data, w)
    os.replace(temp, path)

atom.set_release(os.environ.get("ATOM_RELEASE"))
skim = "exactly4lep"
samples   = atom.build_dataset(defs, skim=skim, protocol='https', cache=True)

#Extract monte carlo bars colours.
colours = {}
for s in samples:
    colours[s]=samples[s].get("color")

#Loads a list of preattempted urls. 
# Means that later runs of agendaconstruct do not repeat work.
prevattempted = load_json_if_present("/shareddata/attempted.json", {"last_session_id":0, "urls":{}})
#Contains attempted urls (keys) and their repective run ids. 
attemptedurls = prevattempted["urls"]
current_session = prevattempted["last_session_id"]+1

#Extract .root files corresponding to each sample.
tasks=[]
for s in samples:
    for url in samples[s]["list"]:
        strurl = str(url)
        if strurl not in attemptedurls:
            #each task now gets an local "id" and "run" identifier to ensure that they are never repeated.
            tasks.append({"task_id": len(tasks), "session_id": current_session, "sample":s, "url":str(url)})

if len(tasks) == 0:
    print("no new data")
    sys.exit(0)

#combine both into a single dictionary
#tasks replaced with expected len(tasks). tasks now found in the rabbitmq queues.
agenda = {"colours":colours, "n_tasks":len(tasks)}
#create agenda folder if it no exist.
os.makedirs("/shareddata/agenda", exist_ok=True)
#output to json file corresponding to each session (using new function).
json_dump("/shareddata/agenda/"+str(current_session)+".json", agenda)


#Open and publish available tasks on a rabbitmq queue.
#Initialise and configure connection and channel.
connection = config_connection()
channel = connection.channel()
config_channel(channel)

#Publish tasks
for t in tasks:
    #delivery_mode = 2 saves it to disk, so if the broker restarts it isn't lost.
    channel.basic_publish("", "tasks", json.dumps(t), pika.BasicProperties(delivery_mode=2))

connection.close()

#update the attempted files.
for t in tasks:
    #store run identifier next to respective url key.
    attemptedurls[t["url"]] = current_session
#update last run
prevattempted["last_session_id"] = current_session
json_dump("/shareddata/attempted.json", prevattempted)
    

