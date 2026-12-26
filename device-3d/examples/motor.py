"""Generate the educational outrunner example. Geometry choices are illustrative, not product measurements."""
import json
import math
import sys
from pathlib import Path

steel, dark, blue, copper, brass = '#acbed1', '#35495d', '#1178b4', '#ef7b2d', '#ecaf58'
parts = []


def part(id, name, info, color, z, **opts):
    p = dict(id=id, name=name, info=info, basis='concept', color=color, shift=[0, 0, z], items=[], **opts)
    parts.append(p)
    return p['items']


def ring(inner, r, z, h, **kw):
    return dict(type='ring', inner=inner, r=r, h=h, at=[0, 0, z], metal=.68, **kw)


def box(size, at, **kw):
    return dict(type='box', size=size, at=at, **kw)


def radial(items, i, n):
    return dict(type='group', rot=[0, 0, 360*i/n], items=items)


def pin(x,y,z,r,h,col):
    return dict(type='cylinder', r=r, h=h, at=[x,y,z], color=col, metal=.76)


# Shared datums: front face z = 11, stator and magnet center z = 0.
shaft_r, bore, seat, back, face = 3, 7, 8.8, -14, 11
a = part('can','پوسته و درپوش گردان','پوستهٔ بیرونی با آهنرباها و محور می‌چرخد. بازشوهای جلویی در این طرح برای گردش هوا در نظر گرفته شده‌اند.',blue,68,shell=True,motion='spin')
a.extend([ring(28,30,.5,21,tag='rim'),ring(25.5,30,12.5,3),ring(shaft_r,10,12.5,3,tag='hub'),
          ring(shaft_r,7,15,2,color=dark),ring(shaft_r,5,16.4,.8,color=steel),ring(27,27.5,14.1,.2,color=steel),
          ring(29.96,30.15,-9,.8,color=steel),ring(29.96,30.15,9.5,.8,color=steel)])
for i in range(6):
    a.append(radial([dict(type='plate',outline=[[9,-3],[26,-.6],[26,5.7],[9,2.1]],h=2.9,at=[0,0,12.46],metal=.62),
                     pin(13,.7,14.28,1.35,.72,steel),pin(13,.7,14.67,.63,.12,dark),
                     box([7,.55,.13],[20,1.3,13.95],rot=[0,0,9],color='#5dbadd')],i,6))
for i in range(36):
    a.append(radial([box([.25,.6,13],[30,0,0],radius=.1,color='#235378',metal=.6)],i,36))

a=part('magnets','آهنرباهای دائم','چهارده قطعهٔ قوسی درون پوسته قرار دارند. دو رنگ برای نمایش تناوب قطب‌هاست، نه رنگ واقعی آهنربا.', '#829cb3',34,motion='spin')
for i in range(14):
    a.append(radial([ring(25.6,28,0,18,arc=23.8,start=-11.9,color=('#afc8d6' if i%2 else '#4e657c'),**({'tag':'mag'} if not i else {})),
                     ring(26.35,27.45,9.08,.16,arc=13,start=-6.5,color=('#49c2df' if i%2 else '#ff755c'))],i,14))

a=part('winding','سیم‌پیچ‌های مسی','حلقه‌های مسی دور دندانه‌های ثابت قرار می‌گیرند. تعداد دور، اتصال فازها و مسیر سربندی در این مدل آموزشی واقعی نیست.',copper,4)
# Each turn is a rounded rectangle in the local YZ plane. The radial interval is clear of the yoke and shoes.
for i in range(12):
    loops=[]
    for j in range(9):
        x=13.85+j*1.12
        points=[[x,y,z] for y,z in [(0,8.05),(2.35,8.05),(3.13,7.28),(3.13,0),(3.13,-7.28),(2.35,-8.05),(0,-8.05),(-2.35,-8.05),(-3.13,-7.28),(-3.13,0),(-3.13,7.28),(-2.35,8.05)]]
        loops.append(dict(type='path',r=.535,points=points,closed=True,color=('#ff9248' if j%2 else '#e76b27'),rough=.265,metal=.64))
    a.append(radial(loops,i,12))

a=part('core','هستهٔ ثابت و دندانه‌ها','هستهٔ استاتور از دوازده دندانه تشکیل شده است. نوارهای تیره فقط لایه‌لایه بودن فولاد را نشان می‌دهند.', '#75889a',-28)
a.extend([ring(seat,13,0,14,tag='core'),ring(seat,10.1,7.15,.3,color=dark)])
for i in range(12):
    tooth=[box([11.3,4.3,14],[18.35,0,0],metal=.63),ring(23.65,25,0,14,arc=26,start=-13)]
    for z in [-5.5,-3.5,-1.5,.5,2.5,4.5,6.5]:
        tooth.append(ring(24.97,25.03,z,.17,arc=25.96,start=-12.98,color=dark))
    a.append(radial(tooth,i,12))

a=part('bearings','یاتاقان‌های محور','دو بلبرینگ، محور گردان را نسبت به پایهٔ ثابت هم‌مرکز نگه می‌دارند. قفسه و روانکار نمایش داده نشده‌اند.',steel,-58)
parts[-1]['shift'][1]=24
for z in (-10,7.5):
    a.extend([ring(shaft_r,4.03,z,4),ring(6.02,bore,z,4,**({'tag':'bearing'} if z>0 else {})),ring(4.03,6.02,z-1.6,.33,color=dark)])
    for i in range(11):
        t=math.tau*i/11
        a.append(dict(type='sphere',r=.99,at=[5.025*math.cos(t),5.025*math.sin(t),z],metal=.8,rough=.21))

a=part('base','فلنج و نگهدارندهٔ ثابت','فلنج، نشیمن بلبرینگ‌ها و تکیه‌گاه استاتور را یکپارچه می‌کند. محل پیچ‌ها فرضی است.', '#3a627d',-90)
a.extend([ring(bore,seat,-2,24,tag='seat'),ring(bore,23,back-2,4,tag='base'),ring(20,23,back+.3,.6,color=dark)])
for i in range(4):
    a.append(radial([dict(type='plate',outline=[[21,-6],[29,-6],[33,-3],[33,3],[29,6],[21,6]],holes=[[28,0,2.45]],h=3.9,at=[0,0,-16.02],metal=.67),
                     dict(type='ring',r=3.45,inner=2.45,h=.28,color=steel,at=[28,0,-13.95]),
                     box([10,2.3,2.5],[14,0,-12.75],radius=.4,metal=.64)],i,4))

a=part('shaft','محور خروجی','محور مرکزی به توپیِ درپوش متصل است و به همراه پوسته می‌چرخد. شیار و حلقه برای خواناتر شدن هندسه نشان داده شده‌اند.', '#d2ddea',109,motion='spin')
a.extend([dict(type='cylinder',r=shaft_r,h=52,at=[0,0,7],metal=.78,rough=.22,tag='shaft'),
          ring(shaft_r,3.45,29.5,.95,color=brass),ring(shaft_r,4.1,-18.6,.8,color=dark),
          box([1.6,.85,9],[0,3.28,23.1],metal=.54,radius=.18),pin(0,0,33.025,1,.05,dark)])

data=dict(title='موتور براشلس با روتور بیرونی',subtitle='نمونهٔ مفهومی  ·  ۱۲ دندانه و ۱۴ قطب',
          note='این نمونه برای آموزش اجزای یک موتور بدون جاروبک طراحی شده است و به مدل تجاری مشخصی تعلق ندارد. تمام ابعاد، شکل قطعات، تعداد دور سیم و فاصله‌ها فرضی‌اند. مدار راه‌انداز، اتصالات سیم‌پیچ و جزئیات نصب حذف شده‌اند. حرکت، فقط نمایش هندسی است. نمای تفکیک‌شده ترتیب باز کردن دستگاه نیست.',
          mode='explode',spread=87,view=[1.65,1.08,.90],
          views=[dict(name='داخل پوسته',mode='glass',**{'from':[.55,.7,1]}),dict(name='مقطع طولی',mode='cut',**{'from':[1.45,1,.35]}),dict(name='سر محور',mode='solid',at=[0,0,16],radius=12,**{'from':[1,.6,1]})],
          motions=[dict(id='spin',type='rotate',name='زاویهٔ روتور',axis=[0,0,1],max=360)],
          fits=[dict(name='shaft in hub',bore='hub',insert='shaft',minDepth=3),
                dict(name='bearing inside carrier',bore='seat',insert='bearing',minDepth=4),
                dict(name='carrier inside core',bore='core',insert='seat',minDepth=14)],
          joints=[dict(name='magnet / can',a='mag',pa=[28,0,0],b='rim',pb=[28,0,-.5]),
                  dict(name='shaft / hub',a='shaft',pa=[shaft_r,0,5.5],b='hub',pb=[shaft_r,0,0]),
                  dict(name='bearing / carrier',a='bearing',pa=[bore,0,0],b='seat',pb=[bore,0,9.5]),
                  dict(name='stator / carrier',a='core',pa=[seat,0,0],b='seat',pb=[seat,0,2])], parts=parts)
if __name__ == '__main__':
    path = Path(sys.argv[1] if len(sys.argv)>1 else 'motor.json')
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',',':'))
    print(path)
