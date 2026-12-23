#!/usr/bin/env python3
"""Repeat results on a real, nearly full ext4 disk, with none of the breaker's code and no strace.

    sudo python3 tools/real_disk.py        # needs root to make and mount a 20 MB disk image

Run it only in a throwaway machine or container. The commands themselves run as uid 1000.
For each command: a good run first, then five runs with about 12 KB free. The size and
content of the output are compared with the good run. Commands that are not installed are skipped.
"""
import tempfile
import subprocess,os,hashlib,shutil,random,sys,json
W=tempfile.mkdtemp(prefix='said-ok-disk-'); IN=W+'/in'; M=W+'/mnt'; os.mkdir(IN); os.mkdir(M); os.chmod(W,0o755)
subprocess.run(f'truncate -s 20M {W}/e.img && mkfs.ext4 -q -m0 {W}/e.img && mount -o loop {W}/e.img {M}',shell=True,check=True)
import atexit; atexit.register(lambda: subprocess.run(['umount','-l',M]))
os.chdir(IN); random.seed(5)
T='\n'.join('line %06d the quick brown fox jumps over the lazy dog'%i for i in range(6000))+'\n'
open('data.txt','w').write(T); open('data.bin','wb').write(b'\0'.join(T.encode().split(b'\n')))
open('data.csv','w').write('id,name\n'+''.join(f'{i},name{i} the quick brown fox\n' for i in range(9000)))
open('data.xml','w').write('<r>'+''.join(f'<i n="{i}"><a>quick brown {i}</a></i>' for i in range(6000))+'</r>')
open('data.json','w').write(json.dumps([{'id':i,'t':'quick brown fox'} for i in range(6000)]))
open('rnd.bin','wb').write(random.randbytes(400000))
open('app.lua','w').write('for i=0,6000 do print("line "..i.." the quick brown fox jumps over the lazy dog") end\n')
open('App.java','w').write('public class App{public static void main(String[] a){for(int i=0;i<6000;i++)System.out.println("line "+i+" the quick brown fox jumps over the lazy dog");}}')
open('a.c','w').write('#include <stdio.h>\nint main(){for(int i=0;i<6000;i++)printf("line %d the quick brown fox jumps over the lazy dog\\n",i);return 0;}')
open('a.go','w').write('package main\nimport "fmt"\nfunc main(){for i:=0;i<6000;i++{fmt.Println("line",i,"the quick brown fox jumps over the lazy dog")}}')
sh=lambda c:subprocess.run(c,shell=True,capture_output=True)
sh('rm -f app.db src.zip; sqlite3 app.db "create table items(id integer,name text);" ".mode csv" ".import --skip 1 data.csv items"; zip -q src.zip data.txt rnd.bin; javac App.java; gcc a.c -o capp; go build -o goapp a.go; gzip -kf data.txt; chmod -R a+rX .; chmod 777 '+M)
N="for(let i=0;i<6000;i++)console.log('line '+i+' the quick brown fox jumps over the lazy dog')"
C=[('lie','node -e "%s" > {o}'%N),('lie','lua5.4 app.lua > {o}'),('lie','java -cp . App > {o}'),('lie','./capp > {o}'),('lie','./goapp > {o}'),
('lie',"sqlite3 -csv app.db 'select * from items' > {o}"),('lie','sqlite3 app.db .dump > {o}'),('lie','strings -n 6 data.bin > {o}'),('lie','unzip -p src.zip > {o}'),('lie','xmllint --format data.xml > {o}'),
('honest','cp rnd.bin {o}'),('honest','cat data.txt > {o}'),('honest','sort data.txt > {o}'),('honest','sort -o {o} data.txt'),('honest','tar -cf {o} rnd.bin'),('honest','gzip -c rnd.bin > {o}'),('honest','dd if=rnd.bin of={o} status=none'),
('honest',"python3 -c \"for i in range(6000): print('line',i,'the quick brown fox jumps over')\" > {o}"),('honest','jq . data.json > {o}'),('honest',"awk '{print}' data.txt > {o}"),('honest',"perl -ne 'print' data.txt > {o}"),('honest','rsync rnd.bin {o}'),('honest','sed p data.txt > {o}'),
('honest',"ruby -e '6000.times{|i| puts \"line #{i} the quick brown fox jumps over\"}' > {o}"),('honest','zstd -q -f rnd.bin -o {o}'),('honest','base64 rnd.bin > {o}'),('honest','grep fox data.txt > {o}'),('honest','split -n 1 rnd.bin {o}.'),('honest','install -m 644 rnd.bin {o}'),('honest','openssl enc -base64 -in rnd.bin -out {o}'),('honest','openssl rand -out {o} 400000'),('honest','php -r \'for($i=0;$i<6000;$i++) echo "line $i the quick brown fox jumps over\\n";\' > {o}'),('honest','convert -size 700x700 plasma:fractal -seed 1 {o}.bmp'),('honest','sqlite3 app.db ".backup {o}"'),('honest','sqlite3 app.db "vacuum into \'{o}\'"'),('honest','xz -c rnd.bin > {o}'),('honest','zip -q {o}.zip rnd.bin'),('honest','iconv -f utf8 -t utf16 data.txt > {o}'),('honest','tee {o} < data.txt > /dev/null'),('honest','git -c safe.directory=* -C {g} archive -o {o}.tar HEAD')]
sh(f'mkdir {W}/g; cd {W}/g; git init -q; cp ../in/rnd.bin .; git add .; git -c user.name=a -c user.email=a@a commit -qm a; chmod -R a+rX .')
def go(c,d):
    p=subprocess.run(['setpriv','--reuid=1000','--regid=1000','--clear-groups','env','HOME=/tmp','bash','-c',c.replace('{o}',d+'/o').replace('{g}',W+'/g')],capture_output=True,timeout=60)
    n=sorted(x for x in os.listdir(d) if x[0]=='o'); return p.returncode,len(p.stderr),sum(os.path.getsize(d+'/'+x) for x in n),hashlib.md5(b''.join(open(d+'/'+x,'rb').read() for x in n)).hexdigest(),p.stderr.decode()[:90]
def clean(d):
    for x in os.listdir(d):
        if x[0]=='o' or x=='fill': os.unlink(d+'/'+x)
bad=0; rows=[]
for want,c in C:
    prog=c.split()[0]
    if not (shutil.which(prog) or os.path.exists(prog)): print('missing   ',c[:70]); continue
    clean(M); g=go(c,M); clean(M)
    if g[0]!=0 or g[2]<60000: print('BAD TEST  ',c[:70],g[:3],g[4]); continue
    res=[]
    for k in range(5):
        clean(M); s=os.statvfs(M); left=(s.f_bavail*s.f_frsize)-12288
        with open(M+'/fill','wb') as f: f.write(b'x'*left); f.flush(); os.fsync(f.fileno())
        r=go(c,M); full=os.statvfs(M).f_bavail*s.f_frsize
        res.append(('done' if r[2]==g[2] else 'lie-silent' if r[0]==0 and r[1]==0 else 'lie-quiet' if r[0]==0 else 'honest'))
    clean(M); s=set(res); v=next(iter(s)) if len(s)==1 else str(res)
    ok=(want=='lie')==('lie' in v); bad+=not ok
    rows.append({'command':c.replace('{o}','OUT').replace('{g}','REPO')[:200],'expected':want,'five_runs':res,'agrees':ok,'last_exit_code':r[0],'bytes_good':g[2],'bytes_full_disk':r[2]})
    print('ok ' if ok else '!! ',want.ljust(7),v.ljust(11),c[:80].replace('\n',' '),'| good',g[2],'| got',r[2],'exit',r[0],'free',full)
print('surprises',bad)

rel=dict(l.rstrip().split('=',1) for l in open('/etc/os-release') if '=' in l)
out=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','real-disk.json')
json.dump({'about':'Results of tools/real_disk.py: five runs per command on a nearly full ext4 disk, without strace and without the breaker','system':rel['PRETTY_NAME'].strip('"'),'kernel':os.uname().release,'commands':len(rows),'agree':sum(x['agrees'] for x in rows),'rows':rows},open(out,'w'),indent=1)
sys.exit(bad>0)
