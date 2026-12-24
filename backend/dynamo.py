"""All reads use exact keys or bounded, paginated partition queries."""
from boto3.dynamodb.types import TypeSerializer, TypeDeserializer

encode = TypeSerializer().serialize
decode = TypeDeserializer().deserialize


def values(row):
    return {k:encode(v) for k,v in row.items()}


def unpack(item):
    return {k:decode(v) for k,v in item.items() if k not in ('pk','sk')}


class Dynamo:
    def __init__(self, client, table, page=100):
        self.client, self.table, self.page = client, table, page

    def target(self, pk, sk):
        return dict(TableName=self.table, Key=values(dict(pk=pk, sk=sk)))

    def get(self, pk, sk):
        raw = self.client.get_item(**self.target(pk,sk), ConsistentRead=True)
        return unpack(raw['Item']) if 'Item' in raw else None

    def put(self, pk, sk, item):
        names = {'#k'+str(i):k for i,k in enumerate(item)}
        args = {':v'+str(i):v for i,v in enumerate(item.values())}
        self.client.update_item(**self.target(pk,sk),
            UpdateExpression='SET '+', '.join(f'{k}={v}' for k,v in zip(names,args)),
            ExpressionAttributeNames=names, ExpressionAttributeValues=values(args))

    def query(self, pk, start, end):
        params = dict(TableName=self.table, ConsistentRead=True, Limit=self.page,
                      KeyConditionExpression='pk=:p AND sk BETWEEN :a AND :b',
                      ExpressionAttributeValues=values({':p':pk, ':a':start, ':b':end}))
        while True:
            page = self.client.query(**params)
            for item in page['Items']:
                sk = decode(item['sk'])
                if sk < end:
                    yield sk, unpack(item)
            if not page.get('LastEvaluatedKey'):
                return
            params['ExclusiveStartKey'] = page['LastEvaluatedKey']

    def _commit(self, change, course, uid, day, metric):
        counter = dict(**self.target('stats:'+course, day+':'+uid),
                       UpdateExpression='ADD #field :one',
                       ExpressionAttributeNames={'#field':metric},
                       ExpressionAttributeValues=values({':one':1}))
        try:
            self.client.transact_write_items(TransactItems=[change, {'Update':counter}])
        except self.client.exceptions.TransactionCanceledException as exc:
            reasons = exc.response.get('CancellationReasons') or [{}]
            if reasons[0].get('Code') == 'ConditionalCheckFailed':
                return False
            raise
        return True

    def submit(self, course, uid, mid, msg):
        row = dict(msg, pk=f'chat:{course}:{uid}', sk=mid)
        change = dict(TableName=self.table, Item=values(row),
                      ConditionExpression='attribute_not_exists(pk)')
        return self._commit({'Put':change}, course, uid, msg['day'], 'total')

    def classified(self, course, uid, mid, topic):
        pk = f'chat:{course}:{uid}'
        row = self.get(pk, mid)
        change = dict(**self.target(pk,mid),
                      UpdateExpression='SET topic=:t',
                      ConditionExpression='attribute_exists(pk) AND attribute_not_exists(topic)',
                      ExpressionAttributeValues=values({':t':topic}))
        return self._commit({'Update':change}, course, uid, row['day'], topic)
