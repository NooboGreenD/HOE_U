const fs=require('fs'),sharp=require('sharp')
let q='<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="960" viewBox="0 0 1800 960"><rect width="1800" height="960" fill="#171f22"/>'
function L(x,y,X,Y,s='#bd9865',w=1){q+='<path d="M'+x+' '+y+' L'+X+' '+Y+'" fill="none" stroke="'+s+'" stroke-width="'+w+'"/>'}
function R(x,y,w,h,f,s='none'){q+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+f+'" stroke="'+s+'"/>'}
function T(x,y,s,n=23,c='#f4e3bf',a='middle'){q+='<text x="'+x+'" y="'+y+'" fill="'+c+'" font-family="Segoe UI" text-anchor="'+a+'" font-size="'+n+'">'+s+'</text>'}
function C(x,y,r,f,s){q+='<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+f+'" stroke="'+s+'"/>'}
let gold='#d5ac71',cyan='#79cabc'
T(60,60,'ЧЕРНОКОРЬЕ    /    ПРИМЫКАНИЯ СТЕНЫ 610',33,gold,'start')
T(1740,58,'План • метры • рабочая схема',21,cyan,'end')
function dim(x,X,y,s){L(x,y,X,y);for(let t of [x,X])L(t,y-8,t,y+8);T((x+X)/2,y-14,s,20)}
let u=12,x=900,y=316
R(x-210,y-159.48,420,318.96,'#625848',gold);R(x-72,y-159.48,144,318.96,'#26383a')
T(x,301,'Проезд');T(x,336,'12 м',27,cyan);dim(690,1110,134,'Ворота 35 × 26,58')
for(let s of [-1,1]){
 let tx=x+s*52.1*u,lo=Math.min(x+s*18.7*u,x+s*43.7*u)
 R(lo,y-46.08,300,92.16,'#846f50',gold);R(lo,y-38.88,300,77.76,'#33504f')
 for(let j=1;j<4;j++)L(lo+j*75,y-46,lo+j*75,y+46,'#738e82')
 dim(lo,lo+300,232,'25 м • 4 × 6,25')
 T(lo+150,324,'Ход +23,00',22,cyan)
 let a=Math.min(x+s*17.5*u,x+s*18.7*u)
 R(a,y-38,14.4,76,'#d7ad74');L(a+7,y+39,a+7,410);T(a+7,440,'1,20',20)
 C(tx,y,112.8,'#615749',gold);C(tx,y,76.8,'#192629',gold)
 R(tx+(s>0?-113:76),y-13.33,37,26.66,'#33504f')
 T(tx,310,'Башня',20);T(tx,342,'Ø 18,80',21,cyan)
 T(tx,470,(s<0?'−':'+')+'52,10',20)
}
L(60,516,1740,516)
T(60,568,'Узел башни • вид сверху',25,gold,'start')
C(573,751,183.3,'#615749',gold);C(573,751,124.8,'#192629',gold)
R(64,676,345.2,150,'#796849',gold);R(64,688,345.2,126,'#33504f');R(389.7,729.3,60,43.4,'#33504f')
L(409.2,645,409.2,862,cyan,2);L(389.7,648,389.7,854,gold)
dim(409.2,573,712,'8,40');T(210,758,'6,48 м',25);T(581,764,'R 6,40');T(221,885,'Осевая врезка 1,00 м',20,cyan)
T(851,575,'Контроль привязки',27,gold,'start')
let ls=['Торцы от оси ворот ±18,70 и ±43,70 м.','У ворот две ступени по 0,20 м, ход стены ниже на 0,40 м.','Башня R 9,40 / 6,40 м. Проём внутри 2,22 × 2,60 м.','Ось проходит через дверной сектор без нового порога.','4 × 6,25 м — предложение раскладки по заданной длине.','Повороты и переходы высоты согласовать с осью башни.']
ls.forEach((s,i)=>T(851,629+i*48,s,22,i===4?cyan:'#e5dfce','start'))
q+='</svg>';fs.writeFileSync('00_Reference/sockets.svg',q);sharp(Buffer.from(q)).png().toFile('00_Reference/sockets.png')
