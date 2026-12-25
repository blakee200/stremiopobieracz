"""Przykładowe mangi: CBZ, EPUB, PDF, folder i webtoon. Argument: folder docelowy"""
import sys,os,io,zipfile,random

from PIL import Image,ImageDraw,ImageFont
out=sys.argv[1];os.makedirs(out,exist_ok=True)
F=lambda s:ImageFont.load_default(s)
def page(txt,w=1100,h=1600,seed=0,marg=110):
    r=random.Random(seed);im=Image.new('L',(w,h),255);d=ImageDraw.Draw(im);y=marg
    while y<h-marg-150:
        ph=min(r.randint(260,480),h-marg-y);x=marg;n=r.choice([1,2,2]);pw=(w-2*marg-20*(n-1))//n
        for k in range(n):
            d.rectangle([x,y,x+pw,y+ph],outline=0,width=6,fill=r.randint(120,235))
            for _ in range(14):
                a=r.randint(x+10,x+pw-10);d.line([a,y+8,x+pw//2,y+ph-8],fill=r.randint(0,110),width=2)
            d.ellipse([x+pw*.3,y+ph*.2,x+pw*.7,y+ph*.8],fill=r.randint(20,250),outline=0,width=4);x+=pw+20
        y+=ph+20
    d.rectangle([w//2-190,h//2-70,w//2+190,h//2+70],fill=255,outline=0,width=5);d.text((w//2,h//2),txt,font=F(64),fill=0,anchor='mm');return im
def b(im,f='JPEG'):
    o=io.BytesIO();im.save(o,f,quality=85);return o.getvalue()
def cbz(p,pages,extra={}):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with zipfile.ZipFile(p,'w') as z:
        for n,x in pages:z.writestr(n,x)
        for n,x in extra.items():z.writestr(n,x)
for v in (1,2,10):
    pg=[(f'Chapter {(v-1)*3+k//4+1}/{k+1}.jpg',b(page(f'T{v} s{k+1}',seed=v*100+k) if k!=5 else page(f'T{v} s{k+1}',2200,1600,seed=k))) for k in range(12)]
    cbz(f'{out}/Berserk/Berserk v{v:02d} (2003) (Digital).cbz',pg,{'ComicInfo.xml':'<ComicInfo><Manga>YesAndRightToLeft</Manga></ComicInfo>'})
def strip(t,seed):
    r=random.Random(seed);im=Image.new('RGB',(800,2600),(250,248,255));d=ImageDraw.Draw(im)
    for k in range(3):
        y=80+k*860;d.rectangle([40,y,760,y+640],fill=tuple(r.randint(60,240) for _ in'rgb'));d.ellipse([200,y+100,600,y+540],fill=tuple(r.randint(60,240) for _ in'rgb'));d.text((400,y+320),f'{t}.{k+1}',font=F(70),fill=(0,0,0),anchor='mm')
    return im
for c in (1,2,3): cbz(f'{out}/Solo Leveling/Solo Leveling - Chapter {c:03d}.cbz',[(f'{k:02d}.'+('webp' if k%2 else 'png'),b(strip(f'R{c}-{k}',c*10+k),'WEBP' if k%2 else 'PNG')) for k in range(1,9)])
for c in (1,2):
    os.makedirs(f'{out}/Vinland Saga/Rozdział {c}',exist_ok=True)
    for k in range(1,12): open(f'{out}/Vinland Saga/Rozdział {c}/{k}.jpg','wb').write(b(page(f'{c}/{k}',seed=c*50+k)))
ims=[page(f'PDF {k+1}',seed=900+k) for k in range(6)];ims[0].save(f'{out}/Akira 01.pdf',save_all=True,append_images=ims[1:])
im=''.join(f'<item id="p{k}" href="t/{k}.xhtml" media-type="application/xhtml+xml"/><item id="i{k}" href="i/{k}.jpg" media-type="image/jpeg"/>' for k in range(6))
with zipfile.ZipFile(f'{out}/Yotsuba v01.epub','w') as z:
    z.writestr('mimetype','application/epub+zip');z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>')
    z.writestr('O/c.opf',f'<package><manifest>{im}<item id="n" properties="nav" href="nav.xhtml"/></manifest><spine page-progression-direction="rtl">'+''.join(f'<itemref idref="p{k}"/>' for k in range(6))+'</spine></package>')
    z.writestr('O/nav.xhtml','<nav epub:type="toc"><ol><li><a href="t/0.xhtml">Yotsuba &amp; przeprowadzka</a></li><li><a href="t/3.xhtml">Yotsuba i sąsiedzi</a></li></ol></nav>')
    for k in range(6): z.writestr(f'O/t/{k}.xhtml',f'<html><body><svg><image xlink:href="../i/{k}.jpg"/></svg></body></html>');z.writestr(f'O/i/{k}.jpg',b(page(f'E{k+1}',seed=700+k)))
