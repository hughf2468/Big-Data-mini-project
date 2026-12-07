# Useful commands for running the code.


## Running the original split code within the "hzzsplit" directory.

Rebuild image and start services:

```docker compose up –build```

Stop and remove containers and delete shared volumes:

```docker compose down -v```

The number of workers can be adjusted by adding or removing worker container definitions ('worker0', 'worker1' etc) within 'docker-compose.yaml'.

## Running the RabbitMQ code within the "rabbitmq" directory.

Rebuild image and start services with 4 workers:

```docker compose up --build --scale worker=4```

Stop and remove containers and delete shared volumes:

```docker compose down -v```

The RabbitMQ web UI can be accessed at `http://localhost:15672`

The username is "username" and password is "password".


## Running the Kubernetes code within the "kubernetes" directory.

Rebuild Docker image and start all deployments:

```./start.sh```

Run an agendaconstruct job:

```kubectl -n hzz create -f agendaconstruct-job.yaml```

Run a plot job:

```kubectl -n hzz create -f plot-job.yaml```

Retry dead lettered tasks (useful after a network outage):

```kubectl -n hzz exec -i deploy/worker -- python - < retrydeadtasks.py```

Wind down the deployments:

```./stop.sh```

The number of workers can be changed within `worker-deployment.yaml` by adjusting `replicas:`. 

The RabbitMQ web UI can be accessed at `http://localhost:15672`

The SeaweedFS web UI can be accessed at `http://localhost:8888`

The usernames are "username" and passwords are "password".


