"""DynamoDB Stream → SQS → classifier. Only identifiers travel through the queue."""
import json
import logging
from .access import key


def relay(records, send):
    failed = []
    for record in records:
        if record['eventName'] != 'INSERT':
            continue
        data = record['dynamodb']
        try:
            keys = data['Keys']
            pk = keys['pk']['S']
            if pk.startswith('chat:'):
                _, course, uid = pk.split(':')
                send(json.dumps([key(course),key(uid),key(keys['sk']['S'])]))
        except Exception as exc:
            logging.warning('Relay failure (%s)', type(exc).__name__)
            failed.append({'itemIdentifier':data['SequenceNumber']})
    return {'batchItemFailures':failed}


def consume(records, db, classify):
    failed = []
    for record in records:
        try:
            ids = json.loads(record['body'])
            if not isinstance(ids, list) or len(ids) != 3:
                raise ValueError
            course, uid, mid = map(key,ids)
            row = db.get(f'chat:{course}:{uid}',mid)
            if not row or 'topic' in row:
                continue
            topic = classify(row['question'],course)
            if topic not in ('dns', 'tcp', 'oop', 'loops', 'unknown'):
                raise ValueError
            db.classified(course,uid,mid,topic)
        except Exception as exc:
            logging.warning('Classification failure (%s)', type(exc).__name__)
            failed.append({'itemIdentifier':record['messageId']})
    return {'batchItemFailures':failed}
