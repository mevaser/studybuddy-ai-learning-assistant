"""Small bilingual course pack. Lexical ranking plus curated concept matching."""
from dataclasses import dataclass
from collections import Counter
import math
import re


@dataclass(frozen=True)
class Note:
    course: str
    topic: str
    page: int
    aliases: str
    en: str
    he: str


NOTES = (
    Note('net','dns',1,'resolver|lookup|domain|מתחם|דומיין|רזולבר',
         'DNS maps a domain name to records such as an IP address. A resolver can reuse a cached answer until its TTL expires.',
         'DNS מתרגם שם מתחם לרשומות כמו כתובת IP. אפשר להשתמש בתשובה ששמורה במטמון עד שתוקף הרשומה פג.'),
    Note('net','tcp',2,'retransmission|delivery|packets|אמינות|חבילות|שידור חוזר',
         'TCP delivers bytes in order. Sequence numbers identify missing data and acknowledgements help the sender decide when to retransmit.',
         'TCP מוסר בתים לפי הסדר. מספרי רצף ואישורי קבלה עוזרים לזהות מה חסר ומתי לשדר אותו שוב.'),
    Note('cs','oop',1,'object|class|inheritance|instance|ירושה|מחלקה|אובייקט',
         'A C# class describes state and behavior. Each object is an instance. A derived class can inherit members from a base class.',
         'מחלקה בשפת C# מגדירה מצב והתנהגות. אובייקט הוא מופע של המחלקה. מחלקה נגזרת יכולה לרשת חברים ממחלקת בסיס.'),
    Note('cs','loops',2,'iteration|repetition|loop|foreach|לולאה|לולאות|חזרות',
         'A foreach loop visits the elements of a collection. A while loop repeats while its condition is true.',
         'לולאת foreach עוברת על איברי אוסף. לולאת while חוזרת על הפעולה כל עוד התנאי מתקיים.'),
)

EXAMPLES = {
    'music': ('song','שיר'), 'sports': ('match','משחק'), 'cooking': ('recipe','מתכון')
}


def words(text):
    return [w for w in re.findall(r'[a-z0-9א-ת]+',text.lower())
            if len(w)>2 and w not in ('how','what','the','and','can','its','של','כמו','איך','does','while')]


def rank(course, question):
    pool = [n for n in NOTES if n.course == course]
    if not pool:
        return []
    docs = [Counter(words(n.en+' '+n.he)) for n in pool]
    avg = sum(sum(d.values()) for d in docs)/len(docs)
    query = set(words(question))
    terms = set(re.findall(r'[a-z0-9א-ת]+',question.lower()))
    scores = []
    for note, doc in zip(pool,docs):
        # BM25, with a separate boost for course-specific terminology.
        score = 0
        for word in sorted(query.intersection(doc)):
            freq = doc[word]
            df = sum(word in other for other in docs)
            score += math.log(1+(len(pool)-df+.5)/(df+.5))*freq*2.2/(
                freq+1.2*(.25+.75*sum(doc.values())/avg))
        if note.topic in terms or any(set(alias.split()) <= terms for alias in note.aliases.split('|')):
            score += 4
        if score > .35:
            scores.append((score,note))
    return [n for _,n in sorted(scores,key=lambda pair:-pair[0])]


def classify(question,course=None):
    for name in ([course] if course else ['net','cs']):
        hits = rank(name,question)
        if hits:
            return hits[0].topic
    return 'unknown'


def answer(course,question,interest='none',lang='en'):
    hits = rank(course,question)
    he = lang == 'he'
    if not hits:
        return dict(answer='לא מצאתי מקור מתאים בחומרי הקורס.' if he else
                    'I could not find a source in this course.',sources=[])
    note = hits[0]
    text = note.he if he else note.en
    if interest in EXAMPLES:
        obj = EXAMPLES[interest][he]
        analogies = {
            'dns': (f'Imagine looking up a {obj} by name to find its file.',f'דמיינו חיפוש קובץ של {obj} לפי שם.'),
            'tcp': (f'Imagine receiving numbered pieces of a {obj} and requesting a missing piece.',f'דמיינו קבלת חלקים ממוספרים של {obj} ובקשה חוזרת לחלק החסר.'),
            'oop': (f'One {obj} can be an object with a title.',f'כל {obj} יכול להיות אובייקט עם כותרת.'),
            'loops': (f'Use foreach to print each {obj} in a list.',f'אפשר להדפיס כל {obj} ברשימה בעזרת foreach.')}
        text += ('\nדוגמה להמחשה: ' if he else '\nIllustration: ') + analogies[note.topic][he]
    return dict(answer=text,sources=[dict(course=course,page=note.page,topic=note.topic)])
