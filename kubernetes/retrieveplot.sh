#!/usr/bin/env bash

set -e

#make results directory if it doesn't exist already.
mkdir -p ./results

#Start the results reader pod (if not already started)
kubectl -n hzz apply -f results-reader.yaml

#wait for it to start (or time out after a couple of minutes).
kubectl -n hzz wait --for=condition=ready pod/results-reader --timeout=120s

#print what's in the volume.
kubectl -n hzz exec results-reader -- ls -l /results

#copy out the plot
kubectl -n hzz cp results-reader:/results/opendataplot.png ./results/opendataplot.png

#remove the pod
kubectl -n hzz delete pod results-reader --wait=false
