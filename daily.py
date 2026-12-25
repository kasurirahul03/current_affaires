"""SSC CGL digest. Default mode is preview only."""
import concurrent.futures as cf
import datetime as dt
import email.utils as eu
from email.message import EmailMessage
import gzip, html, json, os, random, re, smtplib, ssl, subprocess, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PIB = 'https://www.pib.gov.in/allRel.aspx?reg=3&lang=1'
FEEDS = {
    'PIB': PIB,
    'Indian Express': 'https://indianexpress.com/section/india/feed/',
    'Express Sports': 'https://indianexpress.com/section/sports/feed/',
    'The Hindu': 'https://www.thehindu.com/news/national/feeder/default.rss',
    'Hindu Science': 'https://www.thehindu.com/sci-tech/feeder/default.rss',
    'Hindu Economy': 'https://www.thehindu.com/business/Economy/feeder/default.rss',
    'UN News': 'https://news.un.org/feed/subscribe/en/news/all/rss.xml',
}
TOPICS = {
    'Science & defence': r'ISRO|DRDO|NASA|satellite|spacecraft|missile|navy|naval|launch vehicle|armed forces|military exercise|space mission|quantum|astronauts?',
    'Economy': r'RBI|SEBI|GDP|inflation|repo rate|exports?|GST|fiscal deficit|World Bank|IMF|monetary policy|forex|reserve bank',
    'Environment': r'Ramsar|national park|biosphere|climate|biodiversity|tiger reserve|new species|wildlife sanctuary|renewable energy',
    'Sports': r'gold medal|wins? (?:the )?(?:title|gold|silver|bronze)|world record|champion(?:ships?)?|Olympic gold|world cup final|grandmaster',
    'International': r'UNESCO|UNICEF|United Nations|WHO report|G20|BRICS|ASEAN|summit|treaty|UN Security Council|bilateral agreement',
    'Government & awards': r'appoint(?:ed|s|ment)|inaugurates?|cabinet approves?|scheme|yojana|abhiyan|award(?:ed|s)?|honou?red|first ever|first woman|foundation day|national .* day|birth anniversary|Padma|Supreme Court rules|parliament passes|new policy|launches|unveils|MoU|index|rankings?',
}
SKIP = r'\b(?:alleges?|slams?|opinion|explained|watch|preview|rumou?r|likely|may soon|to be held|expected to|vs|predicts?|urges?|criticises|accuses?|row|controversy|calls for|calls upon|year. end review|year.end review|parliament question|standing committee|press release on|addresses|participates in|pays tribute|greets|congratulates|to inaugurate|to launch|to address|to visit|to attend|green humour|cartoon|underscores|highlights)\b|\?'
POOLS = [
    'ISRO DRDO NASA ESA JAXA', 'RBI SEBI IRDAI NABARD', 'UNICEF UNESCO WHO UNDP IMF',
    'G20 BRICS ASEAN SAARC', 'cricket hockey badminton chess tennis football',
    'Assam|Kerala|Gujarat|Punjab|Karnataka|Telangana|Maharashtra|Tamil Nadu|Odisha|Rajasthan|Bihar|Andhra Pradesh|Uttar Pradesh|West Bengal',
    'New Delhi|Mumbai|Chennai|Kolkata|Hyderabad|Bengaluru|Pune|Ahmedabad|Jaipur|Kochi',
    'India|China|Japan|Brazil|France|Russia|Germany|Australia|South Africa|Pakistan|Nepal|Bangladesh|Sri Lanka|Canada',
]
POOLS = [p.split('|') if '|' in p else p.split() for p in POOLS]

def get(url, data=None):
    req = Request(url, data=data, headers={'User-Agent':'SSC-Daily-Reader/1.0'})
    with urlopen(req, timeout=18) as res:
        raw = res.read(5000001)
    if len(raw)>5000000:
        raise ValueError('Feed too large')
    if raw.startswith(b'\x1f\x8b'):
        raw = gzip.GzipFile(fileobj=__import__('io').BytesIO(raw)).read(5000000)
    return raw

class Releases(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.fields, self.links, self.select = {}, [], ''
        self.feed(data.decode('utf-8-sig'))
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag=='select':
            self.select=a.get('name','')
        if tag=='option' and 'selected' in a and self.select:
            self.fields[self.select]=a.get('value','')
        if tag=='input' and a.get('type')=='hidden' and 'name' in a:
            self.fields[a['name']]=a.get('value','')
        if tag=='a' and a.get('title'):
            match=re.search(r'[?&]PRID=(\d+)',a.get('href',''))
            if match:
                self.links.append((a['title'],'https://www.pib.gov.in/PressReleasePage.aspx?PRID='+match[1]+'&lang=1&reg=3'))
    def date(self):
        parts={k.split('$')[-1].lower():v for k,v in self.fields.items()}
        return dt.date(*(int(parts[k]) for k in ['ddlyear','ddlmonth','ddlday']))

def pib(now):
    page=Releases(get(PIB))
    yesterday=now.date()-dt.timedelta(days=1)
    rows=[]
    if page.date()==now.date():
        rows=[(now.date(),t,u) for t,u in page.links]
        fields=page.fields.copy()
        for key in list(fields):
            val={'ddlday':yesterday.day,'ddlmonth':yesterday.month,'ddlyear':yesterday.year}.get(key.split('$')[-1].lower())
            if val:
                fields[key]=str(val)
        fields.update(__EVENTTARGET='ctl00$ContentPlaceHolder1$ddlday',__EVENTARGUMENT='')
        try:
            page=Releases(get(PIB,urlencode(fields).encode()))
        except Exception:
            print('PIB archive unavailable',file=sys.stderr)
    if page.date()==yesterday:
        rows.extend((yesterday,t,u) for t,u in page.links)
    return rows

def rss(raw,url,now):
    rows=[]
    for item in ET.fromstring(raw).findall('.//item'):
        try:
            when=eu.parsedate_to_datetime(item.findtext('pubDate'))
            link=item.findtext('link','').strip()
            if when.tzinfo and when<=now and urlsplit(link).hostname==urlsplit(url).hostname and link.startswith('https://'):
                rows.append((when.astimezone(IST).date(),item.findtext('title',''),link))
        except (ValueError,TypeError,AttributeError):
            continue
    return rows

def collect(now):
    def read(pair):
        name,url=pair
        try:
            rows=pib(now) if name=='PIB' else rss(get(url),url,now)
            print(name,len(rows),'entries',file=sys.stderr)
            return [(d,t,name,u) for d,t,u in rows]
        except Exception as error:
            print(name,type(error).__name__,file=sys.stderr)
            return []
    with cf.ThreadPoolExecutor(7) as pool:
        return sum(pool.map(read,FEEDS.items()),[])

def select(rows,today):
    ranked=[]
    for day,title,source,url in rows:
        title=' '.join(html.unescape(title).split())
        age=(today-day).days
        if age not in (0,1) or len(title)>225 or re.search(SKIP,title,re.I) or re.search('[\u0900-\u0dff]',title):
            continue
        for topic,pattern in TOPICS.items():
            hits=re.findall(r'\b(?:'+pattern+r')\b',title,re.I)
            if hits:
                score=3*(source=='PIB')+len(hits)+int(bool(re.search(r'\d',title)))
                ranked.append((-score,topic,title,source,url,day))
                break
    points,seen,links,counts=[],[],set(),{}
    for limit in [1,2,4]:
        for _,topic,title,source,url,day in sorted(ranked):
            words=set(re.findall('[a-z0-9]{3,}',title.lower()))
            if not words or url in links or counts.get(topic,0)>=limit or any(len(words&s)/min(len(words),len(s))>=.75 for s in seen):
                continue
            points.append([topic+' · '+day.strftime('%d %b'),title,source,url])
            seen.append(words)
            links.add(url)
            counts[topic]=counts.get(topic,0)+1
            if len(points)==12:
                return points
    if not points:
        raise RuntimeError('No fresh matching reports. No email sent.')
    return points

def questions(points,day):
    rng=random.Random(day.isoformat())
    quiz=[]
    for _,fact,_,_ in points:
        for pool in POOLS:
            match=re.search(r'\b(?:'+'|'.join(pool)+r')\b',fact)
            if match:
                answer=match[0]
                opts=[answer]+rng.sample([x for x in pool if x not in fact],3) if sum(x not in fact for x in pool)>=3 else []
                if not opts:
                    continue
                rng.shuffle(opts)
                quiz.append([re.sub(r'\b'+answer+r'\b','____',fact),opts,answer])
                break
        if len(quiz)==5:
            break
    return quiz

def build(rows,day):
    points=select(rows,day)
    quiz=questions(points,day)
    issue=dict(title=day.strftime('%d %b %Y')+' · Current affairs headlines',points=points,quiz=quiz)
    body=subprocess.run(['node','digest.cjs'],input=json.dumps(issue),capture_output=True,text=True,check=True).stdout
    return body

def send(body,day):
    sender=os.environ['GMAIL_USER'].strip()
    dest=os.environ['DIGEST_TO'].strip()
    pwd=os.environ['GMAIL_APP_PASSWORD'].replace(' ','').strip()
    if not all(re.fullmatch(r'[a-zA-Z0-9._+-]+@gmail\.com',x) for x in (sender,dest)) or len(pwd)!=16:
        raise ValueError('Check Gmail addresses and app password')
    msg=EmailMessage()
    msg['From'],msg['To']=sender,dest
    msg['Subject']='SSC CGL Current Affairs | '+day.strftime('%d %b %Y')
    msg['Date']=eu.format_datetime(dt.datetime.now(IST))
    msg['Message-ID']=eu.make_msgid()
    msg.set_content(body,subtype='html')
    try:
        with smtplib.SMTP_SSL('smtp.gmail.com',465,timeout=30,context=ssl.create_default_context()) as server:
            server.login(sender,pwd)
            server.send_message(msg)
    except Exception as error:
        raise RuntimeError('Gmail submission failed or uncertain: '+type(error).__name__+'. Check Sent before retrying.') from None
    print('Gmail accepted the message.')

if __name__=='__main__':
    now=dt.datetime.now(IST)
    body=build(collect(now),now.date())
    Path('issue.html').write_text(body,encoding='utf8')
    if sys.argv[1:]==['--send']:
        send(body,now.date())
