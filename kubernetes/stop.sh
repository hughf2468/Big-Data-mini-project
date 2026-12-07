#!/usr/bin/env bash
#stop any port forwards.||true prevents it from failing if none to kill.
pkill -f "kubectl -n hzz port-forward" || true

#Delete kubernetes namespace (along with everything in it).
#--ignore-not-found avoids a crash if there is no hzz.
kubectl delete namespace hzz --ignore-not-found