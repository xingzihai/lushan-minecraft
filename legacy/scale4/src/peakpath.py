"""Western Five Peaks. Sampled grid controls from ShanGu and the OSM footway.
OSM © OpenStreetMap contributors / ODbL; the two short summit approaches
are scenic interpretations, not surveyed tracks. The stone treads follow
the preceding edition's terrain profile and preserve the two marked heights.
"""
import draw as d
import numpy as np
import math, random
# x,z,absolute tread
ROUTES=[
    [[13583, -7700, 5150], [13585, -7710, 5147], [13588, -7719, 5145], [13590, -7729, 5144], [13593, -7739, 5143], [13595, -7748, 5141], [13597, -7758, 5140], [13599, -7768, 5141], [13600, -7778, 5141], [13600, -7788, 5142], [13598, -7798, 5144], [13596, -7808, 5146], [13593, -7817, 5148], [13591, -7827, 5150], [13589, -7837, 5153], [13587, -7846, 5155], [13586, -7856, 5157], [13586, -7866, 5158], [13588, -7876, 5160], [13591, -7885, 5161], [13595, -7895, 5161], [13599, -7904, 5162], [13602, -7913, 5163], [13606, -7922, 5164], [13611, -7931, 5164], [13617, -7940, 5165], [13623, -7947, 5166], [13630, -7954, 5167], [13637, -7961, 5168], [13645, -7968, 5169], [13652, -7975, 5171], [13660, -7981, 5172], [13667, -7987, 5174], [13675, -7994, 5175], [13684, -7999, 5177], [13692, -8003, 5177], [13702, -8007, 5178], [13711, -8011, 5179], [13721, -8014, 5180], [13730, -8017, 5180], [13739, -8020, 5181], [13749, -8024, 5182], [13758, -8027, 5182], [13768, -8029, 5183], [13778, -8032, 5183], [13787, -8035, 5184], [13797, -8037, 5184], [13807, -8039, 5185], [13816, -8041, 5185], [13826, -8044, 5185], [13836, -8046, 5185], [13846, -8048, 5186], [13855, -8050, 5186], [13865, -8053, 5187], [13875, -8055, 5187], [13885, -8057, 5188], [13894, -8059, 5189], [13904, -8060, 5190], [13914, -8061, 5191], [13924, -8061, 5193], [13934, -8061, 5194], [13944, -8060, 5196], [13954, -8059, 5198], [13964, -8058, 5199], [13974, -8056, 5201], [13984, -8054, 5203], [13993, -8052, 5205], [14003, -8049, 5207], [14013, -8047, 5209], [14022, -8045, 5211], [14032, -8041, 5214], [14041, -8037, 5217], [14050, -8038, 5220], [14060, -8042, 5223], [14069, -8045, 5225], [14078, -8048, 5228], [14088, -8052, 5230], [14097, -8055, 5231], [14107, -8058, 5232], [14116, -8062, 5232], [14125, -8066, 5233], [14134, -8070, 5233], [14143, -8074, 5233], [14152, -8079, 5233], [14161, -8084, 5234], [14169, -8089, 5235], [14177, -8095, 5236], [14185, -8101, 5238], [14192, -8109, 5240], [14199, -8116, 5242], [14205, -8124, 5244], [14212, -8131, 5246], [14219, -8138, 5247], [14227, -8144, 5249], [14235, -8149, 5250], [14244, -8155, 5252], [14252, -8160, 5253], [14260, -8166, 5254], [14268, -8173, 5255], [14275, -8180, 5256], [14281, -8188, 5257], [14287, -8196, 5257], [14292, -8204, 5257], [14298, -8212, 5258], [14304, -8221, 5258], [14309, -8229, 5258], [14316, -8237, 5258], [14322, -8244, 5258], [14330, -8251, 5259], [14337, -8257, 5260], [14345, -8263, 5260], [14353, -8269, 5261], [14362, -8275, 5262], [14371, -8279, 5263], [14380, -8282, 5264], [14390, -8284, 5265], [14400, -8286, 5266], [14409, -8287, 5268], [14419, -8289, 5269], [14429, -8290, 5270], [14439, -8291, 5271], [14449, -8293, 5272], [14459, -8295, 5273], [14468, -8298, 5273], [14478, -8301, 5274], [14487, -8304, 5275], [14497, -8308, 5276], [14506, -8312, 5277], [14515, -8315, 5278], [14524, -8319, 5279], [14534, -8322, 5281], [14543, -8326, 5282], [14552, -8330, 5284], [14562, -8333, 5286], [14571, -8337, 5288], [14580, -8340, 5289], [14590, -8344, 5292], [14599, -8348, 5294], [14608, -8352, 5296], [14617, -8357, 5299], [14626, -8361, 5301], [14634, -8366, 5304], [14643, -8371, 5306], [14652, -8376, 5309], [14660, -8381, 5311], [14669, -8386, 5313], [14678, -8391, 5314], [14687, -8396, 5316], [14695, -8400, 5317], [14704, -8404, 5318], [14714, -8409, 5320], [14723, -8413, 5321], [14732, -8417, 5322], [14740, -8423, 5324], [14750, -8425, 5325]],
    [[13583, -7700, 5150], [13586, -7691, 5152], [13588, -7681, 5154], [13591, -7672, 5156], [13593, -7663, 5158], [13596, -7653, 5160], [13599, -7644, 5162], [13601, -7635, 5163], [13604, -7626, 5163], [13607, -7616, 5164], [13609, -7607, 5165], [13612, -7598, 5166], [13614, -7588, 5167], [13617, -7579, 5168]],
    [[13546, -7633, 5163], [13553, -7626, 5163], [13560, -7618, 5163], [13567, -7612, 5163], [13576, -7607, 5164], [13586, -7604, 5164], [13595, -7599, 5165], [13602, -7593, 5166], [13610, -7586, 5166], [13617, -7579, 5168]],
    [[13708, -7541, 5157], [13706, -7531, 5162], [13705, -7521, 5164], [13700, -7512, 5166], [13691, -7511, 5169], [13682, -7516, 5172], [13674, -7522, 5175], [13666, -7528, 5176], [13659, -7535, 5176], [13652, -7542, 5176], [13645, -7549, 5175], [13638, -7557, 5173], [13631, -7564, 5171], [13624, -7572, 5170], [13617, -7579, 5168]],
]

STAIRS=['stone_bricks','polished_andesite','cracked_stone_bricks','andesite','polished_tuff','mossy_stone_bricks']
DECK=[(13546,-7633,5163,1),(13708,-7541,5157,2)]

def layout():
    ground={}
    trails=[]
    for branch,path in enumerate(ROUTES):
        walk=[];w=4.2 if branch<2 else 3.45;s=0.
        for (x,z,y),(u,v,h) in zip(path,path[1:]):
            dx=u-x;dz=v-z
            n=math.hypot(dx,dz)
            for k in range(int(n*3+2)):
                t=k/int(n*3+1)
                col=(round(x+t*dx),round(z+t*dz))
                if not walk or col!=walk[-1]:walk.append(col)
            for i in range(min(x,u)-7,max(x,u)+8):
                for j in range(min(z,v)-7,max(z,v)+8):
                    if i>=14746:continue
                    t=min(1,max(0,((i-x)*dx+(j-z)*dz)/(n*n)))
                    r=math.hypot(i-x-t*dx,j-z-t*dz)
                    a=s+t*n
                    wid=w+.18*math.cos(a*.083)
                    if (i>=14739 and r>3.25) or r>wid+1.5 or ((i,j) in ground and ground[i,j][0]<=r):continue
                    g=round(y+(h-y)*t)
                    if i>=14743:g=5325
                    if branch==3 and a<=7:g=5157
                    if branch==3 and 7<a<21:g=5157+round((a-7)*.5)
                    ground[i,j]=(r,g,wid,a,branch)
            s+=n
        trails.append(walk)
    return ground,trails

def platform(cx,cz,y,n):
    # Irregular cut stone shelf backed by a small red stripe marker.
    for i in range(-9,10):
        for j in range(-8,9):
            if abs(i)+abs(j)>14:continue
            x=cx+i;z=cz+j
            d.floor(x,z,y,'polished_andesite' if max(abs(i),abs(j)+1)==9 else 'stone_bricks' if j%4 else 'andesite')
            d.box(x,y-9,z,x,y-1,z,'tuff')
            if abs(i)+abs(j)==14 or abs(i)==9 or abs(j)==8:
                for dy in range(1,10):
                    mat='polished_tuff' if dy%4==1 else 'mossy_cobblestone' if (x+z*5+dy)%11<3 else 'andesite'
                    d.put(x,y-dy,z,mat)
            d.box(x,y+1,z,x,y+13,z,'air')
    side=-1 if n==1 else 1
    for a,b in [(-5,5)]:
        x=cx+side*9
        for z in [cz+a,cz,cz+b]:
            d.box(x,y+1,z,x,y+4,z,'chiseled_stone_bricks')
        for h in (2,4):d.line(x,y+h,cz+a,x,y+h,cz+b,'stripped_spruce_log:axis=z')
    if n==2:
        # Low rail returns on the outer edge of the steeper shelf.
        for end in [-1,1]:
            for xx,zz in [(9,5),(6,8),(0 if end<0 else 5,8)]:
                d.box(cx+xx,y+1,cz+end*zz,cx+xx,y+4,cz+end*zz,'chiseled_stone_bricks')
            for h in (2,4):
                d.line(cx+9,y+h,cz+end*5,cx+6,y+h,cz+end*8,'spruce_wood')
                d.line(cx+6,y+h,cz+end*8,cx+(0 if end<0 else 5),y+h,cz+end*8,'stripped_spruce_log:axis=x')
    # one and two simple raised vermilion strokes on a rock face.
    x=cx+4*side;z=cz-6
    d.box(x-3,y+1,z-1,x+3,y+1,z+1,'polished_tuff')
    d.box(x-2,y+2,z-1,x+2,y+8,z,'stone')
    d.box(x-2,y+9,z-1,x+1,y+9,z,'andesite')
    for j in ([5] if n==1 else [4,6]):d.line(x-1,y+j,z,x+1,y+j,z,'red_terracotta')
    d.box(x-2,y+1,z+2,x+2,y+1,z+2,'moss_carpet')

def build():
    ground,trails=layout()
    rng=random.Random(13546)
    for (x,z),(r,h,w,s,b) in ground.items():
        e=r-w
        if e>0:
            mat=rng.choice(['tuff','mossy_cobblestone','moss_block','andesite','gravel'])
        elif e>-.87:
            mat=rng.choice(['polished_tuff','andesite','andesite','tuff'])
        elif int(s)%8==0:
            mat='polished_andesite'
        else:
            mat=rng.choices(STAIRS,[68,8,6,10,6,2])[0]
        d.floor(x,z,h,mat)
        d.box(x,h-3,z,x,h-1,z,'tuff')
        d.box(x,h+1,z,x,h+12,z,'air')
        if e>.12 and mat=='moss_block' and rng.random()<.45:d.put(x,h+1,z,rng.choice(['fern','moss_carpet','short_grass']))
    for p in DECK:platform(*p)
    # Low recessed stone benches set at three sheltered clearings.
    for x,z,y in [(13836,-8057,5185),(14152,-8086,5233),(14390,-8291,5265)]:
        for i in range(-7,8):
            for j in range(-3,5):
                if (x+i,z+j) in ground:continue
                d.floor(x+i,z+j,y,'andesite' if j==-3 or abs(i)>5 else 'polished_tuff')
                d.box(x+i,y+1,z+j,x+i,y+10,z+j,'air')
        for i in [-4,4]:
            d.box(x+i,y+1,z-1,x+i,y+1,z,'stone_bricks')
        d.box(x-5,y+2,z-1,x+5,y+2,z,'stripped_spruce_log:axis=x')
        for i in [-6,6]:
            d.box(x+i,y+1,z-2,x+i,y+2,z-1,'mossy_cobblestone')
            d.put(x+i,y+3,z-1,'moss_carpet')
            d.put(x+i,y+3,z-2,'azalea_leaves:persistent=true')
    print('peak steps',list(map(len,trails)),'road columns',len(ground))
