import json
import unittest
from unittest.mock import patch
from pathlib import Path
import boto3
from moto import mock_aws

from backend import cloud
from backend.store import Memory
from test_reports import classroom


def request(sub, route, data):
    return dict(requestContext={'authorizer':{'jwt':{'claims':{
        'sub':sub,'token_use':'access','cognito:groups':'[Teachers]' if sub=='t' else '[]'}}}},
        pathParameters={'action':route},body=json.dumps(data))


class Integration(unittest.TestCase):
    def test_no_credentials_no_request(self):
        with patch('backend.cloud.database') as db:
            self.assertEqual(cloud.api({},None)['statusCode'],403)
            db.assert_not_called()

    @mock_aws
    def test_question_through_queue_to_dashboard(self):
        db = classroom(Memory())
        sqs = boto3.client('sqs',region_name='us-east-1',
                            aws_access_key_id='testing',aws_secret_access_key='testing')
        url = sqs.create_queue(QueueName='demo')['QueueUrl']
        with patch('backend.cloud.database',return_value=db), patch('backend.cloud.sender',return_value=(
                lambda body:sqs.send_message(QueueUrl=url,MessageBody=body))):
            response = cloud.api(request('a','ask',dict(course='net',question='DNS',requestId='q')),None)
            self.assertEqual(response['statusCode'],200)
            stamp = db.get('chat:net:a','q')['day']
            stream = dict(eventName='INSERT',dynamodb=dict(SequenceNumber='7',Keys={
                'pk':{'S':'chat:net:a'},'sk':{'S':'q'}}))
            cloud.publish({'Records':[stream]},None)
            msg = sqs.receive_message(QueueUrl=url)['Messages'][0]
            self.assertNotIn('DNS',msg['Body'])
            self.assertEqual(cloud.worker({'Records':[dict(body=msg['Body'],messageId='1')]},None),
                             {'batchItemFailures':[]})
            q = dict(course='net',start=stamp,end=stamp)
            res = json.loads(cloud.api(request('t','report',q),None)['body'])
            self.assertEqual(res['topics'],{'dns':1})
            self.assertEqual(res['inactive'],2)
            self.assertEqual(cloud.api(request('a','report',q),None)['statusCode'],403)

    def test_template(self):
        spec = Path('template.yaml').read_text()
        for token in ['GenerateSecret: false', 'ReportBatchItemFailures','RedrivePolicy',
                      'KEYS_ONLY', 'AuthorizationScopes', 'TimeToLiveSpecification']:
            self.assertIn(token,spec)
        self.assertNotIn('dynamodb:Scan',spec)
