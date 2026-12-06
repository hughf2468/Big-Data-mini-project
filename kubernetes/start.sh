#!/usr/bin/env bash
#stop at the first command that fails.
set -e

#build the docker image
docker build -t worker:latest -t plot:latest -t agendaconstruct:latest .

#Create a namespace "hzz" under which to group the code.
#--dry-run=client -o yaml means the namespace yaml is printed to shell. This is then piped to apply.
#This avoids failures if the namespace already exists. 
kubectl create namespace hzz --dry-run=client -o yaml | kubectl apply -f -

#Create rabbitmq volume clain
kubectl -n hzz apply -f rabbitdata-persistentvolumeclaim.yaml

#starts the rabbitmq pod and creates the associated service.
kubectl -n hzz apply -f rabbitmq-deployment.yaml -f rabbitmq-service.yaml

#block the creation of workers until rabbitmq starts (or fails after 5 minutes)
kubectl -n hzz wait --for=condition=ready pod -l io.kompose.service=rabbitmq --timeout=300s

#Start the shared storage service
kubectl -n hzz apply -f seaweedfs.yaml

#block the creation of workers until seaweedfs starts. (or fail after 5 min)
kubectl -n hzz wait --for=condition=ready pod -l io.kompose.service=seaweedfs --timeout=300s

#Forward the rabbitmq web ui port on the service to local machine.
#we don't care about the output of this so send it to /dev/null.
kubectl -n hzz port-forward svc/rabbitmq 15672:15672 >/dev/null 2>&1 &

#Forward the seaweedfs web ui port on the service to local machine.
#we don't care about the output of this so send it to /dev/null.
kubectl -n hzz port-forward svc/seaweedfs 8888:8888 >/dev/null 2>&1 &

#Start the workers.
kubectl -n hzz apply -f worker-deployment.yaml

#immediately restart to pick up any new code.
kubectl -n hzz rollout restart deployment/worker
#wait until this succeeds. (or fail after 5 minutes).
kubectl -n hzz rollout status deployment/worker --timeout=300s

#Fun fact: you can undo all of this by deleting the hzz namespace
#kubectl delete namespace hzz
