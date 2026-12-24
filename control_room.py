"""Control room deep in the ship: one big display, one set of target keypads, one row of switches for all launchers, and a second helm."""
from .keys import Keys, sign
from .micro import micro
from .vehicle import IDENTITY, rot

FACE_AFT = rot(x="+x", y="-z")
WIDE = rot(y="-z", z="-x")                 # keypads: long side level

# names of the numbers the display shows, in the order of its inputs
NUMBERS = ("speed", "lever", "fuel", "sea", "water", "wind", "chaff", "pantsir away", "pantsir spare away", "rack 1 left", "rack 2 left", "compass", "wind bearing", "fourth left")
FLAGS = ("bay up", "bay shut", "power", "radar", "missiles", "guns", "auto", "raise", "guillotine", "fourth", "alarm", "evade", "engines")

SELECT = """
-- chooses the page: touch a tab at the foot of the screen, or press Next page. Out: on/off 1..5 = picture 1..5, 6.. = the flags, numbers passed on
p,held=1,false
function onTick()
 local touch,x,y,h=input.getBool(1),input.getNumber(3),input.getNumber(4),input.getNumber(2)
 local b=input.getBool(17) local press=(touch or b) and not held held=touch or b
 if press then if b then p=p%5+1 elseif y>h-11 then p=math.max(1,math.min(5,math.floor(x/(input.getNumber(1)/5))+1)) end end
 for i=1,5 do output.setBool(i,p==i) end
 for i=1,13 do output.setBool(i+5,input.getBool(17+i)) end
 for i=1,14 do output.setNumber(i,input.getNumber(6+i)) end output.setNumber(15,p)
end"""

DRAW = """
-- after the look of a naval combat system: thin cyan lines on black, one pip per round, red only for what is armed or dangerous. Page 1 has it all: radar and list (their own script), and here the strip on the right: how she sails, what is loaded
N={} B={} t=0
T={"MAIN","CHART","TURRET","AHEAD","DAMAGE"} L={"COMBAT AND NAVIGATION","CHART","TURRET CAMERA","FORWARD CAMERA","DAMAGE CONTROL"}
SEG={[0]=119,36,93,109,46,107,123,37,127,111}
function onTick() for i=1,15 do N[i]=input.getNumber(i) end for i=1,13 do B[i]=input.getBool(i+5) end t=(t+1)%60 end
function c(k,a) local q=({c={0,200,230},d={0,60,75},g={40,220,110},r={255,45,30},y={255,180,0},w={200,225,235},k={2,7,11}})[k] screen.setColor(q[1],q[2],q[3],a or 255) end
function w(x,y,s) screen.drawText(x,y,s) end
function R(x,y,a,b) screen.drawRectF(x,y,a,b) end
function big(x,y,n) n=math.abs(n)<1e6 and math.floor(math.abs(n)+.5) or 0 for k=2,0,-1 do local m,a=SEG[math.floor(n/10^k)%10],x+(2-k)*9 local function on(b) return m>>b&1==1 end
 if on(0) then R(a,y,7,2) end if on(1) then R(a,y,2,7) end if on(2) then R(a+5,y,2,7) end if on(3) then R(a,y+5,7,2) end if on(4) then R(a,y+5,2,7) end if on(5) then R(a+5,y+5,2,7) end if on(6) then R(a,y+10,7,2) end end end
function pips(x,y,left,all,row,a,b) for i=0,all-1 do c(i<left and "c" or "d") R(x+(i%row)*(a+1),y+math.floor(i/row)*(b+1),a,b) end end
function bar(x,y,a,v,k) c("d") screen.drawRect(x,y,a,4) c(k) R(x+1,y+1,(a-1)*math.max(0,math.min(1,v)),3) end
function arm(x,y,s,on) if on then c("r",t<45 and 255 or 120) R(x,y-1,64,7) c("k") else c("c") end w(x+1,y,s) if not on then c("g") end w(x+44,y,on and "ARM" or "SAFE") end
function onDraw() local s,p=screen,N[15] if not p then return end local W,H,f=s.getWidth(),s.getHeight(),string.format
 if p==1 then local x=W-66 c("k") R(x-2,8,68,H-17) c("d") s.drawLine(x-3,8,x-3,H-9) s.drawLine(x-2,83,W,83)
  c("w") big(x+1,11,N[1]) big(x+37,11,(-N[12]-0.25)*360%360) c("c",170) w(x+6,25,"KNOTS") w(x+43,25,"HDG")
  c("c") w(x,33,"LEVER") c("d") s.drawRect(x+27,33,36,4) c(N[2]<0 and "y" or N[2]>55 and "w" or "c") local q=N[2]/100*17 R(q<0 and x+45+q or x+45,34,math.abs(q)+1,3)
  c("c") w(x,41,"FUEL") bar(x+27,41,36,N[3]/100,N[3]<20 and "r" or "g") c("c") w(x,49,"FLOOD") bar(x+27,49,36,N[5]/20000,N[5]>150 and "r" or "g")
  c("w") w(x,58,f("SEA %.1f",N[4])) w(x+38,58,f("CHF%2.0f",N[7])) w(x,66,f("WIND %2.0f",N[6])) local a,u,v=N[13]*6.28318,x+55,70 s.drawCircle(u,v,4) local m,n=math.sin(a),math.cos(a) s.drawLine(u+m*4,v-n*4,u-m*2,v+n*2) c("c") R(u-1,v-1,2,2)
  if B[12] then c("g") w(x,77,"EVADE ON") else c("c",150) w(x,77,"EVADE OFF") end if B[13] then c("g") else c("r") end w(x+48,77,B[13] and "ENG" or "OFF")
  arm(x,86,"MISSILE",B[5]) pips(x+1,93,12-N[8],12,12,4,5) pips(x+1,99,12-N[9],12,12,4,5) arm(x,106,"GUN",B[6])
  arm(x,114,"GUILLOT",B[9]) if not B[1] then c("k") R(x+43,113,22,7) c("y",(B[2] or t%20<12) and 255 or 60) w(x+44,114,B[2] and "SHUT" or "MOVE") end pips(x+1,121,N[10],8,8,7,4) pips(x+1,126,N[11],8,8,7,4)
  arm(x,133,"NAME4",B[10]) PIPS4
  if not B[3] or not B[4] then c("k") R(20,70,102,21) c("y",t<45 and 255 or 90) s.drawRect(20,70,101,20) w(24,74,"RADAR IS OFF  PRESS") w(24,82,B[3] and "PANTSIR RADAR" or "PANTSIR POWER") end
 elseif p==3 or p==4 then c("c") for i=0,1 do for j=0,1 do local a,b,u,v=2+i*(W-5),10+j*(H-22),1-2*i,1-2*j s.drawLine(a,b,a+9*u,b) s.drawLine(a,b,a,b+9*v) end end end
 if B[11] then if t%30<18 then c("r") s.drawRect(0,0,W-1,H-1) R(0,0,W,8) c("w") w(3,2,"RADAR LOCK - ENEMY IS AIMING") end else c("d") R(0,0,W,8) c("c") w(3,2,L[p]) if B[7] then c("y",t%20<12 and 255 or 90) w(W-52,2,"AUTO FIRE") else c("g") w(W-52,2,"MANUAL") end end
 local n=W/5 for i=1,5 do if i==p then c("c") else c("d",110) end R((i-1)*n,H-9,n-1,9) if i==p then c("k") else c("c") end w((i-1)*n+2,H-7,T[i]) end
end"""

CHART = """
-- chart: north up, she stays in the middle. in: 1-24 six contacts a tick, 26 compass, 28-30 own east, height, north; on/off 17 range button. The line ahead is where she will be in one minute
C={} t=0 S={2,5,10,20,40} k=2 held=false O={0,0,0} H=0 V={0,0}
function onTick() t=t+1 local N=input.getNumber for i=1,24,4 do local id=N(i+3)%1000 if id>0 then C[id]={N(i),N(i+1),t} end end for id,c in pairs(C) do if t-c[3]>60 then C[id]=nil end end
 local x,z=N(28),N(30) if t>1 then V[1]=V[1]+.03*((x-O[1])*60-V[1]) V[2]=V[2]+.03*((z-O[2])*60-V[2]) end O={x,z} H=(-N(26)-0.25)*6.28318 local b=input.getBool(17) if b and not held then k=k%#S+1 end held=b end
function onDraw() local s=screen local W,Y,f=s.getWidth(),s.getHeight(),string.format local x,y=W/2,Y/2 local m=(map.mapToScreen(O[1],O[2],S[k],W,Y,O[1]+1000,O[2])-x)/1000
 s.setMapColorOcean(4,16,26) s.setMapColorShallows(8,34,48) s.setMapColorLand(58,64,56) s.setMapColorGrass(50,62,48) s.setMapColorSand(86,80,60) s.setMapColorSnow(110,116,120)
 s.drawMap(O[1],O[2],S[k]) s.setColor(0,110,130,120) for i=1,3 do s.drawCircle(x,y,W*i/6) end
 s.setColor(255,190,40) for id,c in pairs(C) do local u,v=x+(c[1]-O[1])*m,y-(c[2]-O[2])*m if u>2 and u<W-12 and v>10 and v<Y-14 then s.drawRectF(u-1,v-1,3,3) s.drawText(u+4,v-2,f("%.0f",id)) end end
 local a,b=math.sin(H),math.cos(H) s.setColor(0,200,230) s.drawLine(x,y,x+V[1]*60*m,y-V[2]*60*m) s.setColor(240,250,255) s.drawTriangleF(x+a*9,y-b*9,x-a*5+b*4,y+b*5+a*4,x-a*5-b*4,y+b*5-a*4)
 local function box(u,v,w) s.setColor(2,7,11,200) s.drawRectF(u,v,w,16) s.setColor(200,225,235) end
 box(2,Y-28,78) s.drawText(4,Y-26,f("X %.0f",O[1])) s.drawText(4,Y-19,f("Y %.0f",O[2])) box(W-78,Y-28,76) s.drawText(W-76,Y-26,f("%3.0fKN  HDG %03.0f",math.sqrt(V[1]^2+V[2]^2)*1.944,math.deg(H)%360)) s.drawText(W-76,Y-19,f("RING %.1fKM",S[k]/6)) end"""

RADAR = """
-- big-number radar picture. in: 1-24 six contacts a tick from the launcher's own radar computer (east, north, height, number + 1000 x mark), 25 compass (as it is mounted it reads a quarter turn off, measured), 26 the number the Pantsir gets, 27-28 one item a tick from the number keys (slot, value: carrier/keys.py), 29-31 own east, height, north; on/off 17 range button, 18 mark friend: colours the typed number green. Colour only, it stops nothing from being fired at it
-- upper left corner: east (X) and north (Y) of the contact whose number is being typed; looked at for a second it stays there while its coordinates are typed in. Crosses G and the first letter of the fourth weapon: where the coordinates held by those two lie.
-- R4: the record for finding faults, {number, X, Y, tick} of each weapon as it stood when it was typed (a number: where that contact was then; coordinates: which contact was being looked at). Only for the eye, nothing here goes back to a weapon.
-- north is up. It only shows what the launcher's computer reports; numbers are the ones to type in. SCALES in km: the widest is a little more than the radar's reach
I,f=input.getNumber,string.format
C={} t=0 S={SCALES} k=1 held=false O={0,0,0} H=0 typed=0 long=0
M={} mheld=false K={0,0,0,0,0,0,0,0,0,0,1,0} F={} R4={{0,0,0,0},{0,0,0,0},{0,0,0,0},{0,0,0,0}} for i=1,12 do F[i]=-999 end
SEG={[0]=119,36,93,109,46,107,123,37,127,111}
function onTick() t=t+1 for i=1,24,4 do local q=I(i+3) local id=q%1000 if id>0 then local f=M[id] if f then if (f[1]-I(i))^2+(f[2]-I(i+1))^2>2250000 then M[id]=nil else f[1],f[2],f[3]=I(i),I(i+1),t end end C[id]={I(i),I(i+1),I(i+2),t,math.floor(q/1000)%10==2} end end
 for id,c in pairs(C) do if t-c[4]>60 then C[id]=nil end end
 for id,f in pairs(M) do if t-f[3]>220 then M[id]=nil end end
 O={I(29),I(31),I(30)} H=I(25) typed=I(26) local q,v=I(27),I(28) if q>=1 and q<=12 then if v~=K[q] then K[q]=v if q==3 and v%27==3 and C[K[8+K[11]]] then pin=K[8+K[11]] end if t>60 then F[q]=t end if q==9 or q==10 then local c=C[v] or {0,0} R4[q-8]={v,c[1],c[2],t} elseif q>3 and q<8 then local g=q<6 and 4 or 6 R4[g/2+1]={pin or 0,K[g],K[g+1],t} end end end local b=input.getBool(17) if b and not held then k=k%#S+1 end held=b
 local w=K[3]==0 and K[2]>0 and K[2]<3 and K[1] or -1 long=w==was and long+1 or 0 was=w if long>60 and C[w] then pin=w end if pin and not C[pin] then pin=nil end
 local m=input.getBool(18) if m and not mheld and C[typed] then M[typed]=not M[typed] and {C[typed][1],C[typed][2],t} or nil end mheld=m end
function tx(...) screen.drawText(...) end
function col(r,g,b,a) screen.setColor(r,g,b,a or 255) end
function digit(x,y,n) local s,m=screen,SEG[n] local function on(b) return m>>b&1==1 end
 if on(0) then s.drawRectF(x,y,5,1) end if on(1) then s.drawRectF(x,y,1,5) end if on(2) then s.drawRectF(x+4,y,1,5) end if on(3) then s.drawRectF(x,y+4,5,1) end
 if on(4) then s.drawRectF(x,y+4,1,5) end if on(5) then s.drawRectF(x+4,y+4,1,5) end if on(6) then s.drawRectF(x,y+8,5,1) end end
function big(x,y,n) if n>9 then digit(x,y,math.floor(n/10)%10) end digit(x+6,y,math.floor(n)%10) end
function onDraw() local s=screen local W,Y=s.getWidth(),s.getHeight() local E=W>200 and W-68 or W local R=math.floor((Y-19)/2) local cx,cy,m=R+1,R+9,S[k]*1000
 col(1,5,8) s.drawClear() col(0,70,60) for i=1,4 do s.drawCircle(cx,cy,R*i/4) end s.drawLine(cx-R,cy,cx+R,cy) s.drawLine(cx,cy-R,cx,cy+R)
 col(0,120,100) tx(cx-2,10,"N") local a=(-H-0.25)*6.28318 col(0,200,230) s.drawLine(cx,cy,cx+math.sin(a)*R*.3,cy-math.cos(a)*R*.3) s.drawRectF(cx-1,cy-1,3,3)
 local a2=(t*.04)%6.28318 for i=0,8 do col(0,220,120,90-i*10) local b=a2-i*.05 s.drawLine(cx,cy,cx+math.sin(b)*R,cy-math.cos(b)*R) end
 local L={} for id,c in pairs(C) do local dx,dy=c[1]-O[1],c[2]-O[2] L[#L+1]={id,math.sqrt(dx*dx+dy*dy),math.floor(math.deg(math.atan(dx,dy))%360),c[3],c[5],dx,dy} end table.sort(L,function(p,q) if p[5]~=q[5] then return p[5] end return p[2]<q[2] end) typing(2*R+5,Y-69,E) local many=#L>5
 local now=K[3]==0 and K[2]>0 and K[2]<3 and K[1] or -1 local off=t%20>=11 for i=#L,1,-1 do local c=L[i] local d=math.min(1,c[2]/m) local e=math.atan(c[6],c[7]) local x,y=cx+math.sin(e)*d*(R-2),cy-math.cos(e)*d*(R-2) local hot=c[1]==now if hot then local r=4+t%20/2 col(255,255,255) s.drawCircle(x,y,r) end if not (hot and off) then
  if c[5] then col(255,45,30) s.drawRect(x-3,y-3,6,6) elseif M[c[1]] then col(40,230,90) s.drawCircle(x,y,3) else col(255,190,40) end s.drawRectF(x-1,y-1,3,3)
  local w=c[1]>9 and 11 or 5 local u=x+4 if u+w>2*R+1 then u=x-5-w end local v=math.max(9,math.min(Y-19,y-4)) col(1,5,8,200) s.drawRectF(u-1,v-1,w+2,11) if c[5] then col(255,90,70) elseif M[c[1]] then col(40,230,90) elseif c[1]==typed then col(255,255,255) else col(255,190,40) end if many and not c[5] and c[1]~=typed then tx(u,v+2,f("%.0f",c[1])) else big(u-(c[1]>9 and 0 or 6),v,c[1]) end end end
 local x=2*R+5 col(0,60,75) s.drawLine(x-2,9,x-2,Y-10) col(0,150,170) if K[12]==1 then tx(x,10,"DEBUG") tx(x+38,10,"AGE") tx(x+61,10,"NO") else tx(x,10,"NO") tx(x+17,10," KM") tx(x+40,10,"DIR") tx(x+58,10,"ALT") end
 local rows,step=many and math.floor((Y-92)/7) or 5,many and 7 or 14 local fix=many and L[1][5] and 1 or 0 local per=rows-fix local pages=math.max(1,math.ceil((#L-fix)/per)) local pg=math.floor(t/240)%pages
 if K[12]==1 then for i,l in ipairs({"MISSILE","GUN","GUILLOT","NAME4"}) do local r,y=R4[i],17+(i-1)*18 col(0,40,52) s.drawRectF(x-1,y-1,E-x,7) col(255,190,40) tx(x,y,l) tx(x+38,y,r[4]>0 and f("%3.0fS",math.min(999,(t-r[4])/60)) or "")
  col(200,225,235) tx(x+61,y,f("%2.0f",r[1])) tx(x,y+8,f("%7.0f%7.0f",r[2],r[3])) end rows=0 end
 for q=1,rows do local i=q<=fix and q or q+pg*per local c,y=L[i],17+(q-1)*step if c and not (c[1]==now and off) then if c[5] or c[1]==now then if c[1]==now then col(0,90,110) else col(130,15,10) end s.drawRectF(x-1,y-1,E-x,step-1) end
  if M[c[1]] then col(40,230,90) elseif c[5] or c[1]==typed then col(255,255,255) else col(255,190,40) end if many then tx(x+(c[1]>9 and 0 or 5),y,f("%.0f",c[1])) else big(x,y,c[1]) end
  local v=many and y or y+2 if M[c[1]] then col(40,230,90) else col(200,225,235) end tx(x+15,v,f("%4.1f",c[2]/1000)) tx(x+40,v,f("%03.0f",c[3])) tx(x+58,v,f("%3.1f",math.max(0,c[4])/1000)) end end
 if #L==0 then col(0,120,100) tx(x,30,"NO CONTACTS") end
 local z=C[now] and now or pin or L[1] and L[1][5] and L[1][1] if z then local c=C[z] if z==now or z==pin then col(255,255,255) else col(255,90,70) end tx(1,10,f("X%.0f",c[1])) tx(1,17,f("Y%.0f",c[2])) tx(1,24,f("NO%.0f",z)) end
 local bad for i,l in ipairs({"G","LETTER4"}) do local u,v=K[2+2*i],K[3+2*i] if u~=0 or v~=0 then local dx,dy=u-O[1],v-O[2] local d=math.sqrt(dx*dx+dy*dy) if d<500 then bad="POINT IS NEAR US" end for id in pairs(M) do local c=C[id] if c and (c[1]-u)^2+(c[2]-v)^2<250000 then bad="POINT IS NEAR A FRIEND" end end
  if d<m then local a,b=cx+dx/m*(R-2),cy-dy/m*(R-2) col(220,120,255) s.drawLine(a-3,b,a+4,b) s.drawLine(a,b-3,a,b+4) tx(a+3,b+2,l) end end end
 if L[1] and L[1][5] and M[L[1][1]] then if t%30<20 then col(255,45,30) s.drawRectF(0,9,E,9) col(255,255,255) tx(30,11,"FRIEND SELECTED - DO NOT FIRE") end return end
 if bad and t%30<20 then col(255,45,30) s.drawRectF(0,Y-19,2*R+3,9) col(255,255,255) tx(math.floor(R-#bad*2.5),Y-17,bad) return end
 col(0,150,170) tx(2,Y-16,f("%.0fKM",S[k])) if pages>1 then tx(2,Y-23,f("%.0f/%.0f",pg+1,pages)) end end
-- the number keys: what is being typed, and below it what each launcher holds; a new entry is lit up for three seconds
function typing(x,y,E) local s=screen col(0,60,75) s.drawRectF(x-1,y,E-x,11)
 local n,g=K[2],K[3] local neg=n>=10 and n<20 local d=neg and n-10 or n local a=K[1] col(255,255,255)
 if d==9 then tx(x,y+3,"MAP POINT") elseif d>0 or neg then local u=x if neg then s.drawRectF(u,y+5,4,1) u=u+6 end if d>0 then local w=f("%.0f",math.abs(a)) for i=1,d-#w do digit(u,y+1,0) u=u+6 end for i=1,#w do digit(u,y+1,tonumber(string.sub(w,i,i))) u=u+6 end end if t%30<15 then s.drawRectF(u,y+9,4,1) end  else col(0,150,170) local h=C[pin] h=g>0 and g~=20 and h and (g%27==3 and h[1] or h[2]) tx(x,y+3,h and f("%.0f",h) or "TYPE") end
 local m=g==3 and "GUILLOT X" or g==30 and "SHORT4 X" or g==1 and "GUILLOT Y" or g>=20 and "ISK ALT" or g>=10 and "SHORT4 Y" if m and t%60<45 then col(255,190,40) local z=d+(neg and 1 or 0) if z>0 then m=string.sub(m,#m-(g>=20 and 2 or 0)) end tx(E-3-#m*5,y+3,m) end
 local function row(yy,h,...) local on=false for _,i in ipairs({...}) do on=on or t-F[i]<180 end if on then col(0,200,230) s.drawRectF(x-1,yy-1,E-x,h) col(2,7,11) else col(0,200,230) end return on end
 for i=1,2 do local yy,u=y+5+i*8,K[8+i] local on=row(yy,7,8+i) local z=C[u] tx(x,yy,(i==1 and "MISSILE" or "GUN")) if not on then col(255,255,255) end if u>0 then tx(x+40,yy,f("%2.0f",math.min(99,u))) end
  local q=u<1 and "" or not z and "NONE" or M[u] and "FRND" or z[5] and "LOCK" or "SEEN" if not on then if q=="NONE" or q=="LOCK" then col(255,60,40) elseif q=="FRND" then col(40,230,90) else col(255,190,40) end end tx(x+54,yy,q) if K[11]==i then col(0,200,230) s.drawRectF(x-2,yy,1,5) end end
 local function head(yy,a) col(0,40,52) s.drawRectF(x-1,yy-1,E-x,7) col(200,225,235) tx(x,yy,a) end
 head(y+29,"GUILLOT   X   Y") row(y+37,7,4,5) tx(x,y+37,f("%7.0f%7.0f",K[4],K[5]))
 head(y+45,HEAD4) row(y+53,7,6,7,8) tx(x,y+53,f("%7.0f%7.0f",K[6],K[7])) end"""

HELMS = "function onTick() for i=1,2 do output.setNumber(i,math.max(-1,math.min(1,input.getNumber(i)+input.getNumber(i+2)))) end for i=1,4 do output.setBool(i,input.getBool(i) or input.getBool(i+4)) end end"


def fourth(text, last):
    """Fills in the name, the heading and the pips of the fourth weapon. last: name, numbers to type, rounds."""
    name, count, rounds = last; short = {"Iskander": "ISK"}.get(name, name.upper()); label = {"Iskander": "ISKANDR"}.get(name, name.upper())
    return (lean(text).replace("NAME4", label).replace("LETTER4", label[0]).replace("SHORT4", short).replace("HEAD4", f'f("{label} ALT%4.0f",K[8])' if count == 3 else f'"{label:<10}X   Y"')
            .replace("PIPS4", f"pips(x+1,140,N[14],{rounds}," + ("2,14,4)" if rounds < 7 else "8,7,4)" if rounds == 8 else f"{(rounds + 1) // 2},4,2)")))


def lean(text): return "\n".join(l for l in text.strip().split("\n") if not l.startswith("--"))


def two_helms(pos): return micro("Two helms", {**{f"{n} {k}": "number" for n in "AB" for k in ("Turn", "Lever")}, **{f"{n} {k}": "bool" for n in "AB" for k in range(1, 5)}}, {"Turn": "number", "Lever": "number", **{str(k): "bool" for k in range(1, 5)}}, HELMS, pos, width=5)


def cap(name):
    """The button itself: red if it fires something, grey otherwise. What is round it keeps the colour of the wall."""
    return "E01010" if "fire" in name.split() else "8C9298"


class Console:
    """Everything on the forward wall of the room. `spot` places small microcontrollers."""

    def __init__(self, ship, x, floor, wall, spot, last=("Iskander", 3, 2), pad=False):
        self.ship, self.x, self.floor, self.wall, self.spot = ship, x, floor, wall, spot; self.electric = []; self.made = {}
        self.screen = ship.add("monitor_9", (x, floor + 6, wall), FACE_AFT); on = ship.add("gate_bool_constant", spot(1, 1), IDENTITY); ship.link(on, "On", self.screen, "Power Switch"); self.electric += [self.screen]
        self.keys = k = Keys(ship, x - 1, floor + 2, wall, spot, (x + 6, floor + 6, wall) if pad else None, cap, last[:2]); self.electric += k.electric; self.last = last; self.made |= k.made
        for y, icon in ((8, "power"), (7, "air"), (6, "gun"), (5, "ship"), (4, "missile")): sign(ship, (x - 9, floor + y, wall), icon)          # whose row it is

    def button(self, name, kind, dx, dy):
        b = self.made[name] = self.ship.add("button_" + kind, (self.x + dx, self.floor + dy, self.wall), FACE_AFT, attrs=dict(custom_name=name, glow=cap(name))); self.electric.append(b); return b, "Toggled" if kind == "toggle" else "Pressed"

    def radar(self, contacts, compass, motion, scales=(20, 10, 5)):
        """The launcher's own contacts with numbers large enough to read. contacts: cell of its data output; scales in km."""
        v = self.ship; m = v.add(micro("Radar picture", {"contacts": "composite", "compass": "number", "typed": "number", "slot": "number", "value": "number", "range": "bool", "friend": "bool"}, {"Video": "video"}, fourth(RADAR, self.last).replace("SCALES", ",".join(map(str, scales))), self.spot(4, 3), width=4, first_number=25, first_bool=17, taps={"motion": [1, 2, 3]}))
        v.links.append((5, tuple(contacts), m.node("contacts")[0])); v.link(*compass, m, "compass"); v.link(*motion, m, "motion"); k = self.keys.computer; v.link(k, "pantsir", m, "typed"); v.link(k, "slot", m, "slot"); v.link(k, "value", m, "value"); b = self.button("Radar range", "push", -7, 3); v.link(*b, m, "range"); self.range = b; v.link(*self.button("Mark friend", "push", -5, 8), m, "friend"); return m, "Video"

    def chart(self, contacts, compass, motion):
        v = self.ship; m = v.add(micro("Chart", {"contacts": "composite", "compass": "number", "none": "number", "range": "bool"}, {"Video": "video"}, lean(CHART), self.spot(3, 2), first_number=26, first_bool=17, taps={"motion": [1, 2, 3]}))
        v.links.append((5, tuple(contacts), m.node("contacts")[0])); v.link(*compass, m, "compass"); v.link(*motion, m, "motion"); v.link(*self.range, m, "range"); return m, "Video"

    def display(self, pictures, numbers, flags):
        """pictures: [(part, output) or cell] for pages 1-5; numbers / flags: {name: (part, output) or cell}"""
        v = self.ship; names = NUMBERS
        m = v.add(micro("Integrated display", {"touch": "composite", **{n: "number" for n in names}, "next": "bool", **{n: "bool" for n in FLAGS}, **{f"picture {i + 1}": "video" for i in range(5)}}, {"Video": "video"}, lean(SELECT), self.spot(6, 6), width=6, first_number=7, first_bool=17, overlay=fourth(DRAW, self.last)))
        def feed(src, label, t):
            if src is None: return
            cell = m.node(label)[0]
            if isinstance(src[0], int): v.links.append((t, tuple(src), cell))
            else: v.link(*src, m, label)
        for n in names: feed(numbers.get(n), n, 1)
        for n in FLAGS: feed(flags.get(n), n, 0)
        for i, p in enumerate(pictures): feed(p, f"picture {i + 1}", 6)
        feed(self.button("Next page", "push", -8, 3), "next", 0); v.link(self.screen, "Touch Output", m, "touch"); v.link(m, "Video", self.screen, "Video Signal"); self.computer = m
