'File to call atom.build_dataset in one go. This avoids several Atlas api calls.'
import json
import pika
import os
import atlasopenmagic as atom
from defs import defs
from rabbitmqconfig import config_connection, config_channel

atom.set_release('2025e-13tev-beta')
skim = "exactly4lep"
samples   = atom.build_dataset(defs, skim=skim, protocol='https', cache=True)

#Extract monte carlo bars colours.
colours = {}
for s in samples:
    colours[s]=samples[s].get("color")

#Extract .root files corresponding to each sample.
tasks=[]
for s in samples:
    for url in samples[s]["list"]:
        #each task now gets an "id" to ensure that they are never repeated.
        #This was previously achieved by if (i%num_workers) != my_id in workers.py, but now each worker gets served tasks one by one, this no longer works.
        tasks.append({"id": len(tasks), "sample":s, "url":str(url)})

#combine both into a single dictionary
#tasks replaced with expected len(tasks). tasks now found in the rabbitmq queues.
agenda = {"colours":colours, "n_tasks":len(tasks)}
#output to json file.
with open("/shareddata/agenda.json", "w") as f:
    json.dump(agenda, f)

#Open and publish available tasks on a rabbitmq queue.
#Initialise and configure connection and channel.
connection = config_connection()
channel = connection.channel()
config_channel(channel)

#Delete any leftover messages.
channel.queue_purge("tasks")
channel.queue_purge("dead_tasks")

#Publish tasks
for t in tasks:
    #delivery_mode = 2 saves it to disk, so if the broker restarts it isn't lost.
    channel.basic_publish("", "tasks", json.dumps(t), pika.BasicProperties(delivery_mode=2))

connection.close()


