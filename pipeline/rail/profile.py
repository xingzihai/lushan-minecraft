"""Engineering profile from surveyed heights, cabin route and pier footings."""
from section import u,top
from common import *
c=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1450 740" width="1450" height="740" role="img" aria-labelledby="t d"><title id="t">W1 花径听泉线纵断面</title><desc id="d">花荫巷高架起步，避开树冠，沿听泉北至如琴湖南岸和花径东缓降。剖面保留四站及地形，显示桥墩和轨高。</desc><rect width="1450" height="740" fill="#F7F4EC"/><g font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif" fill="#173B32">']
def label(x,y,s,size=16,color='#173B32',a='start',w=400):
 c.append(f'<text x="{x}" y="{y}" font-weight="{w}" text-anchor="{a}" font-size="{size}" fill="{color}">{s}</text>')
def seg(x,y,i,j,color,width=1):
 c.append(f'<path d="M{x:.1f} {y:.1f} L{i:.1f} {j:.1f}" fill="none" stroke="{color}" stroke-width="{width}"/>')
def X(m):return 104+(m+65)*.842
def Y(h):return 577-(h-1010)*3.65
def trace(v):
 return ' '.join(('L'if j else 'M')+f'{X(s):.1f},{Y(h):.1f}' for j,(s,h) in enumerate(v))
label(60,60,'W1  花径听泉线',35,w=700)
label(60,96,'花荫巷至花径东  ·  4 站  ·  59 座桥墩  ·  150 处接地  ·  最大纵坡 68.6‰',19)
for j,(name,color) in enumerate([('轨面','#B5502D'),('地表最高点','#88AE94'),('自然地面','#5C826B'),('桥墩','#345F56')]):
 x=778+j*149
 seg(x,59,x+27,59,color,5);label(x+35,64,name,15)
for h in range(1020,1121,20):
 seg(104,Y(h),1375,Y(h),'#CECDC2');label(90,Y(h)+5,str(h),15,'#51665B','end')
for m in range(0,1450,200):
 seg(X(m),Y(1120),X(m),577,'#D6D6CC');label(X(m),604,str(m),15,'#51665B','middle')
for k,color in [(7,'#A4C3A8'),(0,'#668974')]:
 a=[(s,top(round(x),round(z))[k]) for s,x,y,z,n in u[::2]]
 c.append(f'<path d="{trace(a)} L{X(a[-1][0]):.1f},577 L{X(a[0][0]):.1f},577Z" fill="{color}"/>')
for row in read_rows('W1-piers.csv')[1:]:
 s,h,b=float(row[0]),float(row[4]),float(row[7])
 seg(X(s),Y(h),X(s),Y(b),'#345F56',2)
c.append(f'<path d="{trace([(s,y)for s,x,y,z,n in u[::3]])}" fill="none" stroke="#B5502D" stroke-width="4"/>')
for s,h,name in [(0,1112,'花荫巷'),(591.6,1087,'听泉北'),(1235.6,1053,'如琴湖南岸'),(1428,1045,'花径东')]:
 x=X(s);y=Y(h)
 seg(x,y-53,x,y-10,'#B5502D',1.6)
 c.append(f'<circle cx="{x}" cy="{y}" r="6.8" stroke="#B5502D" fill="#F7F4EC" stroke-width="3"/>')
 label(x,y-82,name,19,'#6E301F','middle',700);label(x,y-60,f'Y {h}',15,'#6E301F','middle')
label(60,655,'横轴为线路里程，单位为米。花荫巷站心为 0，左端含库线。纵轴为项目绝对海拔，垂直方向约放大 4.3 倍。',17)
label(60,691,'沿轴每隔约 1 米取样。淡绿色含树冠和建筑，深绿色为自然地面。桥墩按实际支点投影，悬臂未按横向距离绘出。',17)
c.append('</g></svg>')
Path('profile.svg').write_text('\n'.join(c))
