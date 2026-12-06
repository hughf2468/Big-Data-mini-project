'''This mini program is designed to retry dead lettered tasks
that have failed for reasons out of their control. E.g. a network failure'''
import pika

from rabbitmqconfig import config_channel, config_connection 

#Configure rabbitmq
connection = config_connection()
channel = connection.channel()
config_channel(channel)

#republish tasks until there are none left.
while True:
    #get dead tasks
    method_frame, properties, body = channel.basic_get("dead_tasks")
    #stop if there are none
    if method_frame is None:
        break
    #publish back on main queue
    channel.basic_publish("", "tasks", body, properties=pika.BasicProperties(delivery_mode=2))
    #remove from dead_tasks
    channel.basic_ack(method_frame.delivery_tag)
#close connection when done
connection.close()
