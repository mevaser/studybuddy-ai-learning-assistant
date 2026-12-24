"""The cloud entry point trusts only a JWT authorizer on API Gateway v2."""
import json
import re
from dataclasses import dataclass


class Denied(Exception):
    pass


def key(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', value):
        raise ValueError('Invalid identifier')
    return value


@dataclass(frozen=True)
class Actor:
    sub: str
    teacher: bool = False

    def __post_init__(self):
        key(self.sub)


def principal(event):
    try:
        claims = event['requestContext']['authorizer']['jwt']['claims']
        if claims.get('token_use') != 'access':
            raise Denied()
        groups = claims.get('cognito:groups', [])
        if isinstance(groups, str):
            try:
                groups = json.loads(groups)
            except ValueError:
                groups = groups.strip('[]').replace(',', ' ').split()
        return Actor(claims['sub'], isinstance(groups, list) and 'Teachers' in groups)
    except (TypeError, ValueError, KeyError, AttributeError):
        raise Denied() from None


class Policy:
    def __init__(self, db):
        self.db = db

    def require(self, actor, course, role):
        if role not in ('teacher', 'student') or (role == 'teacher' and not actor.teacher):
            raise Denied()
        member = self.db.get('class:' + key(course), 'member:' + actor.sub)
        if not member or member.get('role') != role:
            raise Denied()

    def profile(self, actor, changes=None):
        pk = 'person:' + actor.sub
        if changes is not None:
            if (not isinstance(changes, dict) or set(changes) != {'interest'}
                    or changes['interest'] not in ('music', 'sports', 'cooking', 'none')):
                raise ValueError('Invalid preference')
            self.db.put(pk, 'profile', {'interest': changes['interest']})
        row = self.db.get(pk, 'profile') or {}
        return {'interest': row['interest']} if 'interest' in row else {}
