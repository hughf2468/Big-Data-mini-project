'File to call atom.build_dataset in one go. This avoids several Atlas api calls.'
import json
import atlasopenmagic as atom
from defs import defs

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
        tasks.append({"sample":s, "url":str(url)})

#combine both into a single dictionary
agenda = {"colours":colours, "tasks":tasks}
#output to json file.
with open("/shareddata/agenda.json", "w") as f:
    json.dump(agenda, f)