import cairo, math, random, os
W,H=1080,1920
def C(ctx,c,a=1): ctx.set_source_rgba(c[0],c[1],c[2],a)
def rect(ctx,x,y,w,h,c,a=1):
    C(ctx,c,a); ctx.rectangle(x,y,w,h); ctx.fill()
def poly(ctx,pts,c,a=1):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.close_path(); C(ctx,c,a); ctx.fill()
def ell(ctx,x,y,rx,ry,c,a=1):
    ctx.save();ctx.translate(x,y);ctx.scale(rx,ry);ctx.arc(0,0,1,0,math.tau);ctx.restore();C(ctx,c,a);ctx.fill()
def glow(ctx,x,y,r,c=(1,.72,.3),a=.5):
    g=cairo.RadialGradient(x,y,2,x,y,r);g.add_color_stop_rgba(0,c[0],c[1],c[2],a);g.add_color_stop_rgba(1,c[0],c[1],c[2],0)
    ctx.set_source(g);ctx.arc(x,y,r,0,math.tau);ctx.fill()
def line(ctx,x1,y1,x2,y2,w,c,a=1):
    C(ctx,c,a);ctx.set_line_width(w);ctx.set_line_cap(cairo.LINE_CAP_ROUND);ctx.move_to(x1,y1);ctx.line_to(x2,y2);ctx.stroke()
def plate(ctx,path,dx=0,dy=0,scale=1.0):
    img=cairo.ImageSurface.create_from_png(path)
    ctx.save();ctx.translate(dx,dy);ctx.scale(W*scale/img.get_width(),H*scale/img.get_height());ctx.set_source_surface(img,0,0);ctx.paint();ctx.restore()
def vignette(ctx,a=.32):
    g=cairo.RadialGradient(W/2,H*.46,H*.28,W/2,H*.5,H*.78)
    g.add_color_stop_rgba(0,0,0,0,0);g.add_color_stop_rgba(1,0,0,0,a);ctx.set_source(g);ctx.rectangle(0,0,W,H);ctx.fill()
def lamp(ctx,x,y,s=1):
    glow(ctx,x,y,150*s,(1,.7,.3),.55);line(ctx,x,y+18*s,x,y+330*s,13*s,(.05,.06,.09))
    ell(ctx,x,y,34*s,42*s,(1,.82,.45));ell(ctx,x,y,20*s,28*s,(1,.95,.75))
    poly(ctx,[(x-48*s,y-38*s),(x+48*s,y-38*s),(x+24*s,y-78*s),(x-24*s,y-78*s)],(.06,.07,.1))
def tree(ctx,x,y,s=1):
    line(ctx,x,y,x,y-190*s,20*s,(.16,.1,.06))
    for dx,dy,r in [(-55,-230,78),(45,-255,88),(0,-330,95),(-75,-300,62),(80,-315,66)]:
        ell(ctx,x+dx*s,y+dy*s,r*s,r*.82*s,(.05,.22,.13));ell(ctx,x+(dx-18)*s,y+(dy-20)*s,r*.55*s,r*.42*s,(.1,.38,.2),.8)
def car(ctx,x,y,s,col,flip=1):
    ell(ctx,x,y+78*s,190*s,20*s,(0,0,0),.45)
    # body + cabin, simple shaded cartoon car
    ctx.save();ctx.translate(x,y);ctx.scale(flip*s,s)
    poly(ctx,[(-185,55),(-170,0),(-95,-12),(-55,-62),(70,-62),(125,-8),(185,8),(190,55)],col)
    poly(ctx,[(-48,-55),(58,-55),(105,-12),(-82,-12)],(.62,.8,.92))
    line(ctx,5,-55,5,-12,8,(.05,.06,.08));rect(ctx,-185,42,375,18,tuple(c*.55 for c in col))
    ell(ctx,168,28,20,13,(1,.9,.55));ell(ctx,-172,28,16,12,(.9,.2,.15))
    for wx in (-112,118):
        ell(ctx,wx,62,42,42,(.04,.04,.05));ell(ctx,wx,62,20,20,(.65,.68,.72));ell(ctx,wx,62,8,8,(.2,.2,.22))
    ctx.restore()
def building_side(ctx,x,y,w,h,col,seed,sign=None):
    rnd=random.Random(seed);rect(ctx,x,y,w,h,col)
    rect(ctx,x,y,w,14,tuple(min(1,c*1.5) for c in col))
    for r in range(int(h//105)):
        for cix in range(max(1,int(w//72))):
            wx=x+16+cix*72;wy=y+34+r*105
            if wx+42>x+w-8: continue
            lit=rnd.random()<.62
            rect(ctx,wx,wy,42,62,(1,.72,.38) if lit else (.16,.28,.42),.95 if lit else .9)
            line(ctx,wx+21,wy,wx+21,wy+62,4,(.08,.08,.1),.7)
    if sign:
        rect(ctx,x+8,y+h-92,w-16,54,(.55,.08,.1));C(ctx,(1,.9,.65));ctx.select_font_face('Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD);ctx.set_font_size(30)
        ext=ctx.text_extents(sign);ctx.move_to(x+w/2-ext.width/2,y+h-55);ctx.show_text(sign)

def frame_a(ctx,plate_path):
    plate(ctx,plate_path,dx=-70,scale=1.07)  # slight offset crop = three-quarter feel, cached Cycles plate
    # distant skyline + side shops/buildings for street depth
    building_side(ctx,-30,300,150,760,(.07,.1,.18),3)
    building_side(ctx,965,270,150,790,(.1,.08,.14),7)
    # soften checker sidewalk
    rect(ctx,0,1245,W,180,(.32,.3,.34),.34)
    # road markings
    for i,x in enumerate(range(60,1080,190)):
        poly(ctx,[(x,1815),(x+105,1815),(x+88,1842),(x-14,1842)],(.92,.9,.8),.75)
    tree(ctx,72,1330,.82);tree(ctx,1012,1320,.9)
    lamp(ctx,132,1010,.92);lamp(ctx,952,990,1.0)
    car(ctx,150,1548,.88,(.16,.3,.55),1);car(ctx,935,1568,.92,(.5,.12,.12),-1)
    glow(ctx,540,760,620,(1,.66,.3),.16)
    rect(ctx,0,0,W,H,(.05,.1,.3),.07)  # night colour match
    vignette(ctx,.3)

def frame_b(ctx):
    # warm bank lobby, one-point perspective, vault at end
    g=cairo.LinearGradient(0,0,0,H);g.add_color_stop_rgb(0,.23,.16,.11);g.add_color_stop_rgb(.45,.48,.34,.2);g.add_color_stop_rgb(1,.2,.14,.1)
    ctx.set_source(g);ctx.rectangle(0,0,W,H);ctx.fill()
    # ceiling + lights
    poly(ctx,[(0,0),(W,0),(860,430),(220,430)],(.3,.21,.13))
    for i,(y,w) in enumerate([(120,560),(255,420),(365,300)]):
        glow(ctx,540,y,190-i*30,(1,.75,.4),.45);poly(ctx,[(540-w/4,y-34),(540+w/4,y-34),(540+w/2.6,y+8),(540-w/2.6,y+8)],(.12,.1,.08));ell(ctx,540,y+10,w/3.4,17,(1,.88,.58))
        line(ctx,540,y-90,540,y-18,7,(.1,.08,.06))
    # back wall + vault door
    rect(ctx,220,430,640,760,(.55,.42,.3))
    for x in range(240,850,102): rect(ctx,x,430,8,760,(.36,.25,.16),.55)
    ell(ctx,540,800,205,205,(.16,.2,.26));ell(ctx,540,800,182,182,(.55,.58,.62));ell(ctx,540,800,150,150,(.35,.4,.47));ell(ctx,540,800,112,112,(.62,.64,.66))
    for a in range(0,360,30):
        x=540+math.cos(math.radians(a))*166;y=800+math.sin(math.radians(a))*166;ell(ctx,x,y,13,13,(.85,.62,.2))
    # locking wheel
    C(ctx,(.12,.13,.16));ctx.set_line_width(17);ctx.arc(540,800,72,0,math.tau);ctx.stroke()
    for a in range(0,360,60): line(ctx,540,800,540+math.cos(math.radians(a))*72,800+math.sin(math.radians(a))*72,13,(.12,.13,.16))
    ell(ctx,540,800,24,24,(.85,.62,.2))
    rect(ctx,438,548,204,44,(.2,.14,.09));C(ctx,(1,.85,.5));ctx.select_font_face('Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD);ctx.set_font_size(30)
    ext=ctx.text_extents('VAULT');ctx.move_to(540-ext.width/2,580);ctx.show_text('VAULT')
    # side walls wood panels
    poly(ctx,[(0,240),(220,430),(220,1190),(0,1560)],(.42,.27,.15))
    poly(ctx,[(W,240),(860,430),(860,1190),(W,1560)],(.38,.24,.14))
    for i in range(4):
        y1=430+i*190;poly(ctx,[(0,y1),(220,430+i*150),(220,520+i*150),(0,y1+120)],(.3,.18,.1),.65)
        poly(ctx,[(W,y1),(860,430+i*150),(860,520+i*150),(W,y1+120)],(.27,.16,.09),.65)
    # wall clock + security camera
    ell(ctx,150,560,58,58,(.95,.92,.84));C(ctx,(.1,.08,.06));ctx.set_line_width(8);ctx.arc(150,560,58,0,math.tau);ctx.stroke()
    line(ctx,150,560,150,522,7,(.1,.08,.06));line(ctx,150,560,178,574,7,(.1,.08,.06))
    poly(ctx,[(905,500),(985,535),(975,575),(900,545)],(.12,.13,.16));ell(ctx,975,556,17,17,(.25,.5,.75));line(ctx,930,500,930,452,8,(.1,.1,.12))
    ell(ctx,985,520,6,6,(1,.15,.1))
    # marble floor perspective, muted
    poly(ctx,[(0,1560),(220,1190),(860,1190),(W,1560),(W,H),(0,H)],(.62,.56,.48))
    for i in range(7):
        t=i/6;y=1190+t*730;w=320+t*760;line(ctx,540-w,y,540+w,y,5,(.38,.33,.28),.55)
    for i in range(-4,5): line(ctx,540+i*78,1190,540+i*185,H,5,(.38,.33,.28),.45)
    glow(ctx,540,1500,560,(1,.72,.38),.2)
    # teller counters both sides (perspective), glass, documents, lamps
    for side in (-1,1):
        x0=540+side*540;x1=540+side*300
        poly(ctx,[(x0,1260),(x1,1130),(x1,1390),(x0,1660)],(.34,.2,.11))
        poly(ctx,[(x0,1260),(x1,1130),(x1,1195),(x0,1360)],(.52,.34,.18))
        poly(ctx,[(x0,1080),(x1,985),(x1,1130),(x0,1260)],(.65,.82,.9),.34)
        for i in range(3):
            t=i/2;xx=x0+(x1-x0)*t;yy=1215+(1085-1215)*t
            rect(ctx,xx-34,yy,68,44,(.94,.9,.8));line(ctx,xx-24,yy+14,xx+24,yy+14,4,(.45,.45,.5));line(ctx,xx-24,yy+28,xx+16,yy+28,4,(.45,.45,.5))
        glow(ctx,540+side*405,1040,130,(1,.75,.4),.42);ell(ctx,540+side*405,1040,34,20,(1,.85,.5))
    # desks/chairs foreground edges
    for side in (-1,1):
        x=90 if side<0 else 830;rect(ctx,x,1660,190,26,(.3,.18,.1));rect(ctx,x+16,1686,18,150,(.2,.12,.07));rect(ctx,x+156,1686,18,150,(.2,.12,.07))
        rect(ctx,x+42,1618,105,42,(.94,.9,.8))
    vignette(ctx,.26)

def gold_stack(ctx,x,y,s=1,n=3):
    for i in range(n):
        yy=y-i*34*s
        poly(ctx,[(x-78*s,yy),(x-55*s,yy-32*s),(x+55*s,yy-32*s),(x+78*s,yy)],(.96,.7,.15))
        poly(ctx,[(x-55*s,yy-32*s),(x+55*s,yy-32*s),(x+42*s,yy-44*s),(x-42*s,yy-44*s)],(1,.86,.35))
def cash_stack(ctx,x,y,s=1):
    for i in range(3):
        yy=y-i*26*s;rect(ctx,x-72*s,yy-24*s,144*s,24*s,(.78,.86,.72));rect(ctx,x-14*s,yy-24*s,28*s,24*s,(.72,.14,.14))
        line(ctx,x-72*s,yy-12*s,x+72*s,yy-12*s,3,(.3,.5,.32))
def shelf(ctx,x,y,w,flip=1):
    rect(ctx,x,y,w,560,(.13,.15,.19),.92)
    for i in range(4):
        yy=y+128+i*132;rect(ctx,x-8,yy,w+16,16,(.42,.3,.16))
        if i%2==0: gold_stack(ctx,x+w*.32,yy-6,.72,2);cash_stack(ctx,x+w*.74,yy-8,.72)
        else:
            cash_stack(ctx,x+w*.3,yy-8,.72);rect(ctx,x+w*.58,yy-78,w*.32,72,(.3,.34,.4));rect(ctx,x+w*.66,yy-52,w*.16,10,(.85,.65,.25))
    rect(ctx,x,y,w,14,(.5,.36,.18))

def frame_c(ctx,plate_path):
    plate(ctx,plate_path,dx=-12,scale=1.03)
    # soften checker floor
    rect(ctx,0,1420,W,500,(.36,.3,.26),.42)
    shelf(ctx,-18,760,205);shelf(ctx,895,760,205)
    # plate already has central locking wheel
    # gold table right, character reaches to it
    rect(ctx,690,1446,300,28,(.3,.19,.1));rect(ctx,716,1474,24,220,(.18,.11,.06));rect(ctx,940,1474,24,220,(.18,.11,.06))
    gold_stack(ctx,790,1446,.95,3);gold_stack(ctx,925,1446,.8,2);cash_stack(ctx,855,1342,.8)
    # warm light beam + dust
    poly(ctx,[(470,330),(620,330),(920,1500),(180,1500)],(1,.78,.42),.10)
    rnd=random.Random(5)
    for _ in range(90):
        x=rnd.uniform(260,840);y=rnd.uniform(380,1450);ell(ctx,x,y,rnd.uniform(1.5,4),rnd.uniform(1.5,4),(1,.85,.55),rnd.uniform(.25,.7))
    glow(ctx,545,420,430,(1,.72,.35),.3)
    vignette(ctx,.3)
