import pika
import os

#configure rabbitmq connection.
def config_connection():
    #equivalent to pika.ConnectionParameters, 
    #but an AMQP URL string can be easily stored as an environment variable.
    params = pika.URLParameters(os.environ["RABBITMQ_URL"])
    #Define "keep alive" signal interval
    params.heartbeat = 600
    #Define how many times (and how often) to retry connection before timeout.
    #Trying several times may be necessary as a client might try to initiate
    #a connection before the broker starts.
    params.connection_attempts = 30
    params.retry_delay = 2
    return pika.BlockingConnection(params)

#configure rabbitmq channel.
def config_channel(chan):
    #declare a queue to collect failed task assignments.
    #Durable=true ensures that tasks are not lost if the broker has to restart.
    chan.queue_declare("dead_tasks", durable=True)
    #declare a parent queue that all tasks land in.
    #Arguments: quorum queues are duplicated across systems, designed for redundancy.
    #x-delivery-limit:3 means that a message can only have <3 delivery attempts, foiling "poison messages".
    #uses default message exchange and routes dead tasks to "dead_tasks"
    chan.queue_declare("tasks", durable=True, arguments={"x-queue-type": "quorum", 
                                                         "x-delivery-limit":3,
                                                         "x-dead-letter-exchange":"",
                                                         "x-dead-letter-routing-key":"dead_tasks"})

