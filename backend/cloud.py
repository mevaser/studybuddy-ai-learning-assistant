"""Reference Lambda entry points. Local demo never imports this module."""
import json
import os
from functools import lru_cache

from .access import principal
from .api import Service, respond
from .dynamo import Dynamo
from .events import relay, consume
from .retrieval import answer, classify


@lru_cache
def database():
    import boto3
    return Dynamo(boto3.client('dynamodb'),os.environ['TABLE'])


@lru_cache
def sender():
    import boto3
    queue = boto3.client('sqs')
    return lambda body: queue.send_message(QueueUrl=os.environ['QUEUE'], MessageBody=body)


def api(event, context):
    def handle():
        who = principal(event)
        body = json.loads(event.get('body') or '{}')
        return Service(database(),answer).call(who,event['pathParameters']['action'],body)
    return respond(handle)


def publish(event, context):
    return relay(event['Records'],sender())


def worker(event, context):
    return consume(event['Records'],database(),classify)
