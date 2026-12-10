"""G1 design oracle. Unfunded, intentionally unspendable data outputs; NOT Bitcoin Script enforcement."""
import hashlib, os, sqlite3, struct, sys, tempfile, multiprocessing as mp, socket
from contextlib import closing
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
H=lambda b:hashlib.sha256(b).digest()
D=lambda b:H(H(b))
u=lambda n:struct.pack('<I',n)
q=lambda n:struct.pack('<Q',n)
B=lambda b: bytes([len(b)])+b if len(b)<253 else b'\xfd'+struct.pack('<H',len(b))+b
TAG=b'BoxSV/QPS2\x00'; BOX=H(b'synthetic box'); NET=b'\x00'; PW=b'public fixture only'; F=b'\xff'*4
class Denied(Exception): pass
def need(ok):
    if not ok: raise Denied('verification refused')
def offline(event,args):
    if event.startswith('socket.'): raise RuntimeError('network disabled')
def blocks(b): return [b[i:i+32] for i in range(0,len(b),32)]
def pub(sk): return b''.join(map(H,blocks(sk)))
def ids(secret):
    need(len(secret)==32768);return H(pub(secret[:16384]))+H(pub(secret[16384:]))
def chosen(msg): return [2*i+((msg[i//8]>>(7-i%8))&1) for i in range(256)]
def wallet(path):
    sk=os.urandom(32768);path.write_bytes(sk);return ids(sk)
def backup(dev,out):
    salt=os.urandom(16);nonce=os.urandom(12);key=hashlib.scrypt(PW,salt=salt,n=16384,r=8,p=1,dklen=32);out.write_bytes(salt+nonce+AESGCM(key).encrypt(nonce,dev.read_bytes(),BOX))
def restore(archive,target,expected,pw=PW):
    b=archive.read_bytes();k=hashlib.scrypt(pw,salt=b[:16],n=16384,r=8,p=1,dklen=32);sk=AESGCM(k).decrypt(b[16:28],b[28:],BOX);need(ids(sk)==expected);target.write_bytes(sk)
def script(gen,pair):return b'\x00\x6a'+b'\x4c\x69'+NET+BOX+q(gen)+pair
# Each role spends vout r of the same parent. Exactly two one-sat outputs. No fee input in fixture.
def fields(parent,gen,old,new):
    need(len(set(blocks(old)+blocks(new)))==4 and all(x!=bytes(32) for x in blocks(old)+blocks(new)));ins=[parent+u(r) for r in range(2)];outs=(q(1)+B(script(gen+1,new)))*2; msgs=[]
    for r in range(2):
        pre=u(2)+D(b''.join(ins))+D(F*2)+ins[r]+B(script(gen,old))+q(1)+F+D(outs)+u(0)+u(65)
        msgs.append(H(TAG+NET+BOX+q(gen)+bytes([2,r])+new+D(pre)))
    return ins,outs,msgs
def intent(parent,gen,old,new):return H(b'order'+b''.join(fields(parent,gen,old,new)[2]))
def raw(ins,outs,w):return u(2)+b'\x02'+b''.join(p+B(s)+F for p,s in zip(ins,w))+b'\x02'+outs+u(0)
def validate(parent,gen,old,new,tx):
    ins,outs,msgs=fields(parent,gen,old,new); ws=[];offset=5
    for r in range(2):
        s=tx[offset+39:offset+39+24576];pk=s[:16384];sig=s[16384:];need(len(sig)==8192 and H(pk)==blocks(old)[r]);p=blocks(pk);need(all(H(v)==p[j] for v,j in zip(blocks(sig),chosen(msgs[r]))));ws.append(s);offset+=36+3+24576+4
    need(tx==raw(ins,outs,ws));return D(tx)
def db(d):return sqlite3.connect('file:'+d.as_posix()+'?mode=rw',uri=True,timeout=15)
def setup(d):
    with closing(sqlite3.connect(d)) as c:c.executescript('CREATE TABLE used(k BLOB PRIMARY KEY,i BLOB NOT NULL);CREATE TABLE archive(i BLOB PRIMARY KEY,b BLOB NOT NULL);')
def sign(d,dev,parent,gen,old,new,crash=''):
    ins,outs,msgs=fields(parent,gen,old,new);i=intent(parent,gen,old,new)
    with closing(db(d)) as c:
        with c:
            c.execute('BEGIN IMMEDIATE');c.executemany('INSERT INTO used VALUES(?,?)',[(k,i) for k in blocks(old)])
        if crash=='reserved':os._exit(71)
        sk=dev.read_bytes();need(ids(sk)==old);ws=[]
        for r in range(2):
            s=sk[16384*r:16384*(r+1)];a=blocks(s);ws.append(pub(s)+b''.join(a[j] for j in chosen(msgs[r])))
        tx=raw(ins,outs,ws);validate(parent,gen,old,new,tx)
        with c:c.execute('INSERT INTO archive VALUES(?,?)',(i,tx))
        if crash=='saved':os._exit(72)
    return fetch(d,parent,gen,old,new)
def fetch(d,parent,gen,old,new):
    i=intent(parent,gen,old,new)
    with closing(db(d)) as c:
        need(set(c.execute('SELECT k FROM used WHERE i=?',(i,)).fetchall())=={(k,) for k in blocks(old)});row=c.execute('SELECT b FROM archive WHERE i=?',(i,)).fetchone();need(row);validate(parent,gen,old,new,row[0]);return row[0]
def worker(d,dev,args,crash,bar=None):
    sys.addaudithook(offline)
    if bar:bar.wait(15)
    try:sign(d,dev,*args,crash)
    except sqlite3.IntegrityError:sys.exit(13)
def rejected(fn,exc=(Denied,)):
    try:fn()
    except exc:return
    raise AssertionError('expected rejection')
def sale(d,dev,parent,old,recipient,archive,clean,pw=PW):
    restore(archive,clean,recipient,pw);clean.unlink();return sign(d,dev,parent,0,old,recipient)
def run(root):
    sys.addaudithook(offline);d=root/'independent-record';setup(d);a,b,c=[root/x for x in 'abc'];A=wallet(a);B0=wallet(b);p=H(b'synthetic parent');bak=root/'backup';clean=root/'clean';rejected(lambda:sale(d,a,p,A,B0,bak,clean),(FileNotFoundError,));backup(b,bak);rejected(lambda:sale(d,a,p,A,B0,bak,clean,b'wrong'),(InvalidTag,));rejected(lambda:sale(d,a,p,A,A,bak,clean));tx=sale(d,a,p,A,B0,bak,clean);p1=validate(p,0,A,B0,tx);seller_copy=root/'old-seller-device';seller_copy.write_bytes(a.read_bytes());a.unlink();b.unlink();restore(bak,b,B0);C=wallet(c);cbak=root/'c-backup';backup(c,cbak);restore(cbak,clean,C);clean.unlink();args=(p1,1,B0,C);tx2=sign(d,b,*args);validate(*args,tx2);rejected(lambda:validate(*args,tx));print('PASS missing / wrong-password / wrong-recipient backup blocks sale; verified backup releases sale')
    print('PASS seller removed; restored buyer transfers to newly generated C; old signed bytes rejected; network denied')
    rejected(lambda:sign(d,seller_copy,p1,1,A,C),(sqlite3.IntegrityError,));seller_copy.unlink()
    # Cross-domain replay check; restore the network selector before continuing.
    globals()['NET']=b'\x01';rejected(lambda:validate(*args,tx2));globals()['NET']=b'\x00'
    rejected(lambda:validate(*args,tx2[:90]+bytes([tx2[90]^1])+tx2[91:]));print('PASS former seller device denied before signing; wrong network and modified proof rejected')
    # Wrong-owner cryptographic rejection on new parent (unused sacrificial wrong pair).
    X=wallet(a);Y=wallet(root/'y');bad=sign(d,a,p1,1,X,C);rejected(lambda:validate(*args,bad));restore(bak,b,B0);rejected(lambda:sign(d,b,*args),(sqlite3.IntegrityError,));print('PASS wrong owner proof and copied backup refused; both roles bound')
    ctx=mp.get_context('spawn');bar=ctx.Barrier(2);copy=root/'copy';copy.write_bytes(c.read_bytes());other=wallet(root/'other');p2=D(tx2);choices=[(p2,2,C,Y),(p2,2,C,other)];ps=[ctx.Process(target=worker,args=(d,dev,k,'',bar)) for dev,k in zip((c,copy),choices)]
    for proc in ps:proc.start()
    for proc in ps:proc.join(30)
    need(sorted(x.exitcode for x in ps)==[0,13]);win=[k for proc,k in zip(ps,choices) if proc.exitcode==0][0];fetch(d,*win);print('PASS two processes / two copies / distinct destinations: one pair reservation, one verifiable transaction')
    for fault,exitcode in [('reserved',71),('saved',72)]:
        old=wallet(b);new=wallet(c);ar=(p,0,old,new);proc=ctx.Process(target=worker,args=(d,b,ar,fault));proc.start();proc.join(30);need(proc.exitcode==exitcode);b.unlink();rejected(lambda:sign(d,b,*ar),(sqlite3.IntegrityError,))
        if fault=='reserved':rejected(lambda:fetch(d,*ar))
        else:
            t=fetch(d,*ar);need(fetch(d,*ar)==t);validate(*ar,t);rejected(lambda:fetch(d,p,0,old,other))
    print('PASS process death before archive: quarantine; after commit: byte-identical full transaction retrieval, signer absent; no re-sign')
    d.rename(root/'unavailable');rejected(lambda:sign(d,b,*args),(sqlite3.OperationalError,));print('PASS unavailable record fails closed; model transfer wire bytes:',len(tx2))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('no -O')
    with tempfile.TemporaryDirectory() as tmp:run(Path(tmp))
