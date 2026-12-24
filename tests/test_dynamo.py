import unittest
from unittest.mock import Mock

from backend.dynamo import Dynamo
from backend.reports import report
from test_reports import classroom, teacher
from moto import mock_aws
import boto3


@mock_aws
class DynamoTests(unittest.TestCase):
    def setUp(self):
        self.client = boto3.client('dynamodb',region_name='us-east-1',
                                   aws_access_key_id='testing',aws_secret_access_key='testing')
        self.client.create_table(TableName='Temp', BillingMode='PAY_PER_REQUEST',
            KeySchema=[dict(AttributeName='pk',KeyType='HASH'),dict(AttributeName='sk',KeyType='RANGE')],
            AttributeDefinitions=[dict(AttributeName=k,AttributeType='S') for k in ('pk','sk')])
        self.db = classroom(Dynamo(self.client,'Temp',page=1))

    def test_multiple_pages(self):
        self.client.scan = Mock(side_effect=AssertionError('unexpected scan'))
        self.client.query = Mock(wraps=self.client.query)
        for uid in ('a','b','c'):
            self.db.put('stats:net','2025-04-02:'+uid, {'total':2})
        data = report(self.db,teacher,'net','2025-04-02','2025-04-02')
        self.assertEqual(data['questions'],6)
        self.assertGreaterEqual(self.client.query.call_count,7)

    def test_duplicate_message_does_not_increment_counts(self):
        msg = {'day':'2025-04-02','question':'example','answer':'first'}
        self.assertTrue(self.db.submit('net','a','id',msg))
        self.assertFalse(self.db.submit('net','a','id',dict(msg,answer='second')))
        self.assertEqual(self.db.get('chat:net:a','id')['answer'],'first')
        self.assertEqual(self.db.get('stats:net','2025-04-02:a'),{'total':1})

    def test_idempotent_topic(self):
        self.db.submit('net','a','id',{'day':'2025-04-02','question':'q'})
        for _ in range(2):
            self.db.classified('net','a','id','dns')
        self.assertEqual(self.db.get('stats:net','2025-04-02:a'),{'total':1,'dns':1})

    def test_profile_patch_preserves_unrelated_attributes(self):
        self.db.put('person:a','profile',{'other':'value'})
        self.db.put('person:a','profile',{'interest':'music'})
        self.assertEqual(self.db.get('person:a','profile')['other'],'value')

    def test_history_uses_valid_nonempty_bounds(self):
        from backend.api import Service
        from backend.access import Actor
        from backend.retrieval import answer
        svc = Service(self.db,answer)
        svc.call(Actor('a'),'ask',dict(course='net',question='DNS',requestId='q'))
        self.assertEqual(len(svc.call(Actor('a'),'history',dict(course='net'))),1)

    def test_aggregate_excludes_next_day(self):
        self.db.put('stats:net','2025-04-03:a',{'total':9})
        self.assertEqual(report(self.db,teacher,'net','2025-04-02','2025-04-02')['questions'],0)
