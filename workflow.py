import os,time,logging,json
from threading import RLock
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_
from fastapi import HTTPException
from domain import normalize,LeadInput,transition,contacts,Qualification
from db import Session,Lead,Activity,Review,Outbox,Error,Audit,Receipt
from rules import safety,score,enrich,evidence,R

lock=RLock()
def move(s,l,state):
 old=l.status
 l.status=transition(old,state)
 s.add(Activity(lead_id=l.id,detail=f'{old} → {state}'))

class SupabaseCRM:
 def __init__(self,s):self.s=s
 def identify(self,x):
  email,phone=contacts(x)
  filters=[]
  if email:filters.append(Lead.email==email)
  if phone:filters.append(Lead.phone==phone)
  matches=self.s.query(Lead).filter(or_(*filters)).all() if filters else []
  conflict=len(matches)>1 or any((email and l.email and l.email!=email) or (phone and l.phone and l.phone!=phone) for l in matches)
  if conflict:
   for l in matches:
    if safety(x)=='opt-out' and l.status!='OPTED_OUT':move(self.s,l,'OPTED_OUT')
   email=phone=None
  duplicate=bool(matches and not conflict)
  l=matches[0] if duplicate else Lead(source=x.source)
  l.email=l.email or email
  l.phone=l.phone or phone
  self.s.add(l)
  self.s.flush()
  return l,duplicate,'identity conflict' if conflict else None if filters else 'identity unknown'

def simulate(row):
 row.state='simulated'

def process(s,r,manager,version,retry):
 x=LeadInput(**r.data)
 flag=safety(x)
 l,dup,reason=SupabaseCRM(s).identify(x)
 r.lead_id=l.id
 s.add(Activity(lead_id=l.id,detail='Captured '+r.key))
 meta={'provider':'rules','prompt':version}
 if flag or l.status=='OPTED_OUT':q=evidence(x)
 else:
  try:q,meta=manager.qualify(x,version)
  except Exception:q,meta=None,dict(provider='unavailable',prompt=version,attempts=[['manager','error']])
 failed=q is None
 q=enrich(q or Qualification(confidence=0),x)
 sc=score(q,x)
 reason=flag or reason or ('qualification failed' if failed else 'low confidence' if q.confidence<R['min_confidence'] else None)
 if failed:s.add(Error(event_id=r.id,kind='qualification'))
 if retry:
  # Successful retry refreshes evidence but leaves release to an operator.
  for review in s.query(Review).filter_by(lead_id=l.id,resolution=None):
   review.resolution='reprocessed'
  reason=reason or 'recovered qualification awaiting human decision'
 if l.status not in ['OPTED_OUT','CLOSED','HANDED_OVER']:
  move(s,l,'QUALIFYING')
  move(s,l,'SCORED')
 route='park'
 if flag=='opt-out' or l.status=='OPTED_OUT':
  if l.status!='OPTED_OUT':move(s,l,'OPTED_OUT')
  route='suppress'
 elif reason or l.status=='HANDED_OVER':
  if l.status!='HANDED_OVER' and l.status!='CLOSED':move(s,l,'HANDED_OVER')
  s.add(Review(lead_id=l.id,reason=reason or 'existing handover'))
  route='review'
 elif l.status=='CLOSED':route='closed'
 elif sc.category!='COLD':
  count=s.query(Outbox).filter_by(lead_id=l.id).count()
  if count>=int(os.getenv('MAX_FOLLOWUPS','2')):route='cap'
  else:
   hot=sc.category=='HOT'
   route='consult' if hot else 'follow-up'
   slots=os.getenv('DEMO_SLOTS')
   message='Thanks for asking about '+evidence(x).need+'. '
   if hot:message+=('Which demo slot suits you? '+slots if slots else 'What time would suit you for a consultation?')+' '+' '.join(q.questions[:1])
   else:message+=' '.join(q.questions) or 'Would you like to discuss next steps?'
   row=Outbox(lead_id=l.id,event_id=r.id,message=message,booking='awaiting preference' if hot else None)
   s.add(row)
   try:simulate(row)
   except Exception:
    row.state='failed'
    s.add(Error(event_id=r.id,kind='delivery'))
    route='delivery failed'
   else:move(s,l,'FOLLOW_UP_SENT')
 l.profile=q.model_dump()
 l.score=sc.model_dump()
 l.route=route
 result=dict(id=l.id,source=x.source,event=r.id,profile=l.profile,score=l.score,route=route,status=l.status,duplicate=dup,replay=False,model=meta,reason=reason)
 r.result=result
 s.add(Audit(event_id=r.id,detail=result))
 return result

def ingest(data,factory=Session,manager=None,version='v2',retry=False):
 x=normalize(data)
 key=x.source+':'+x.event_id
 if manager is None:
  from providers import ProviderManager
  manager=ProviderManager()
 with lock:
  for i in range(3):
   try:
    with factory.begin() as s:
     r=s.query(Receipt).filter_by(key=key).first()
     if not r:
      r=Receipt(key=key,raw=data.model_dump(),data=x.model_dump())
      s.add(r)
     elif r.raw!=data.model_dump():raise HTTPException(409,'Event key reused with different payload')
     elif r.result and not retry:return dict(r.result,replay=True)
    with factory.begin() as s:
     r=s.query(Receipt).filter_by(key=key).with_for_update().one()
     if r.result and not retry:return dict(r.result,replay=True)
     return process(s,r,manager,version,retry)
   except SQLAlchemyError:
    logging.error(json.dumps(dict(error='storage',attempt=i+1)))
    if i<2:time.sleep(.05*2**i)
  raise HTTPException(503,'Storage unavailable. Replay the same event key.')
