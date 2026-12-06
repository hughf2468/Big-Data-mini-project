# Useful commands for running the code.


## Running the hzzsplit code.

Rebuild image and start services:

```docker compose up –build```

Stop and remove containers and delete shared volumes:

```docker compose down -v```


## Running the rabbitmq code.

Rebuild image and start services with 4 workers:

```docker compose up --build --scale worker=4```

Stop and remove containers and delete shared volumes:

```docker compose down -v```

The RabbitMQ web UI can be accessed at `http://localhost:15672`


## Running the kubernetes code.

Rebuild Docker image and start all deployments:

```./start.sh```
Run an agendaconstruct job:

```kubectl -n hzz create -f agendaconstruct-job.yaml```

Run a plot job:

```kubectl -n hzz create -f plot-job.yaml```

Retry dead lettered tasks (useful after a network outage)

```kubectl -n hzz exec -i deploy/worker -- python - < retrydeadtasks.py```

The RabbitMQ web UI can be accessed at `http://localhost:15672`

The SeaweedFS web UI can be accessed at `http://localhost:8888`



