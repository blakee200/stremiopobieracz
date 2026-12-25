import os,subprocess,sys,threading,time,urllib.request as U,json
from pathlib import Path
from static_ffmpeg import run
ff,fp=run.get_or_fetch_platform_executables_else_raise();os.environ['PATH']=str(Path(ff).parent)+os.pathsep+os.environ['PATH']
print(subprocess.run([ff,'-version'],capture_output=True,text=True).stdout[:900])
import napisy,odtwarzacz,offline
napisy._FFMPEG=(ff,fp);odtwarzacz.programy=lambda:(ff,fp)
d=Path(os.environ['RUNNER_TEMP'])/"Mój folder, z 'apostrofem' [1]";d.mkdir()
H='[Script Info]\nPlayResX: 1280\nPlayResY: 720\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, Bold, Alignment, MarginV, Outline\nStyle: Default,Arial,90,&H0000FFFF,1,2,40,3\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\nDialogue: 0,0:00:01.00,0:00:04.00,Default,,0,0,0,,Zażółć gęślą jaźń\n'
(d/'a.ass').write_text(H,'utf-8');(d/'a.srt').write_text('1\n00:00:01,000 --> 00:00:04,000\nZażółć gęślą\n','utf-8')
odtwarzacz.otworz(d/'o.json');offline.otworz(d/'offline.json',lambda:str(d/'.kinomat-offline'),lambda:None)
for ext in('ass','srt'):
    f=str(d/f'film {ext}.mkv')
    subprocess.run([ff,'-v','error','-y','-f','lavfi','-i','color=black:s=1280x720:r=24:d=8','-f','lavfi','-i','sine=d=8','-i',str(d/f'a.{ext}'),'-attach',r'C:\Windows\Fonts\arial.ttf','-metadata:s:t','mimetype=font/ttf','-metadata:s:t','filename=arial.ttf','-map','0','-map','1','-map','2','-c:v','libx264','-pix_fmt','yuv420p','-c:s','copy','-metadata:s:s:0','language=pol',f],check=True)
    for burn in(True,False):
        z=dict(id='x',path=f,name='Zażółć: film',lang='pl',sub='auto',audio=-1,burn=burn,q=1080 if burn else 0)
        out=offline.przygotuj(z);print(ext,burn,z['note'],out.stat().st_size)
        s=json.loads(subprocess.check_output([fp,'-v','error','-show_streams','-of','json',str(out)]));print([a['codec_name'] for a in s['streams']])
        if burn:
            for t in(2,6):
                b=subprocess.check_output([ff,'-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-f','rawvideo','-pix_fmt','gray','-']);n=sum(x>100 for x in b);print('jasnych pikseli',t,n);assert (n>2000)==(t==2)
        else:assert s['streams'][2]['codec_name']=='mov_text'
offline.nie_usypiaj(True);offline.nie_usypiaj(False);print('DOBRZE')
