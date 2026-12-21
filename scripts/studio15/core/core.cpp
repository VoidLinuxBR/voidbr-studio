#include <cmath>
#include <algorithm>
#include <utility>
using namespace std;
using B=unsigned char;
struct V{float x,y,u,v;};
using P=pair<float,float>;
float curve(float y,initializer_list<P> pts){
 P a=*pts.begin();for(auto b:pts){if(y<=b.first)return b.first==a.first?a.second:a.second+(b.second-a.second)*(y-a.first)/(b.first-a.first);a=b;}return a.second;
}
extern "C" void draw(B* dst,B* src,float t,float yaw,float pitch,float roll,float shift,float lift,float left,float right,float look){
auto tri=[&](V a,V b,V c){
float x=b.x-a.x,y=b.y-a.y,X=c.x-a.x,Y=c.y-a.y,d=x*Y-y*X;if(d<.001)return;
int top=ceil(min({a.y,b.y,c.y})),bot=min(800,(int)max({a.y,b.y,c.y})),l=ceil(min({a.x,b.x,c.x})),r=max({a.x,b.x,c.x});
for(int j=top;j<=bot;j++) for(int i=l;i<=r;i++){
float p=((i-a.x)*Y-(j-a.y)*X)/d,q=((j-a.y)*x-(i-a.x)*y)/d;
if(p<-.0002||q<-.0002||p+q>1.0002)continue;
float u=a.u+p*(b.u-a.u)+q*(c.u-a.u)+520,v=a.v+p*(b.v-a.v)+q*(c.v-a.v)+80;
int U=u,W=v; u-=U;v-=W;
B* s=src+3*(W*1672+U);
 B* o=dst+3*(j*1672+i);
for(int k=0;k<3;k++)o[k]=((1-u)*s[k]+u*s[k+3])*(1-v)+((1-u)*s[k+5016]+u*s[k+5019])*v+.5;
}};
auto mesh=[&](int start,int end,auto vert){
V prev[101],row[101];for(int j=start;j<=end;j+=2){
for(int i=0;i<=100;i++){
row[i]=vert(i*.02f-1,(float)j);if(j>start&&i){tri(prev[i-1],prev[i],row[i]);tri(prev[i-1],row[i],row[i-1]);}}
copy(row,row+101,prev);}};
float cx=837+shift,cy=400+lift;
mesh(244,744,[&](float f,float y){
float w=curve(y,{{244,92},{280,118},{301,118},{330,150},{400,180},{500,200},{600,202},{680,198},{744,180}});
float edge=curve(y,{{244,96},{300,116},{330,127},{360,118},{400,140},{460,159},{510,172},{590,192},{650,198},{720,188}});
float x=f*w,u=abs(x);if(u>edge)u=edge-0.04*(u-edge);
return V{837+shift*(720-y)/400+x,cy+y-320,317+copysignf(u,x),min(y,719.f)};});
for(int j=335;j<577;j++){float y=j+cy-320;float edge=curve(j,{{335,98},{365,116},{400,132},{460,152},{510,165},{577,178}});for(int x=edge;x<205;x++){B* o=dst+3*(1672*(int)y+int(837+shift*(720-j)/400+x));float a=clamp((x-edge)/7,0.f,1.f)*clamp((j-335)/20.f,0.f,1.f)*clamp((577-j)/35.f,0.f,1.f);if(x>curve(j,{{330,150},{400,180},{500,200},{600,202}})-1) continue; for(int k=0;k<3;k++)o[k]=o[k]*(1-a)+a*(16+3*k+0.32*(x-edge));}}
for(int side:{-1,1}){
float ang=side<0?left:right;
mesh(390,784,[&](float f,float y){
float outer=curve(y,{{324,135},{338,153},{361,175},{392,199},{432,230},{480,257},{530,277},{580,290},{640,298},{682,297},{720,291},{760,282},{784,266}});
float inner=curve(y,{{324,126},{335,124},{354,126},{390,141},{427,153},{460,163},{510,183},{560,199},{610,218},{680,242},{720,254},{760,257},{784,266}});
float x=(outer+inner+side*f*(outer-inner))*.5;
float dx=x-166,dy=y-396,theta=ang;
float u=y>719?272+side*f*17:x;
return V{cx-shift*.19f+side*(166+dx*cosf(theta)+dy*sinf(theta)),cy+76+dy*cosf(theta)-dx*sinf(theta),317+side*u,min(718.f,y)};});
 // Mancal solidário ao tronco, carenagem metálica sobre a raiz da asa
 float px=cx-shift*.19f+side*166,py=cy+76;
 for(int j=int(py)-78;j<py+47;j++)for(int i=int(px)-61;i<px+61;i++){
 float x=(i-px)*side,y=j-py,r=hypotf(x*1.08f,y);
 float u=(x-.52f*(y+28))/43, b=(y+29)/46;
 float shell=hypotf(u,b);
 if(r>46 && shell>1)continue;
 float n=(-side*x*.42f-y*.86f)/max(1.f,r);
 float spec=powf(max(0.f,n),7);
 float a=clamp(46-r,0.f,1.f);
 float v=10;
 if(r<43)v=48+24*n+62*spec;
 if(r<40)v=23+8*n;
 if(r<37)v=7;
 if(r<33)v=40+24*n+32*spec;
 if(r<30)v=22+12*n+16*spec;
 if(r<20)v=9;
 if(r<14)v=32+18*n+50*spec;
 float led=expf(-powf((r-17)/1.45f,2))+.15f*expf(-powf((r-17)/6,2));
 if(shell<=1 && (r>43)){
 float light=expf(-powf((u+.22f)*1.85f,2)-powf((b+.62f)*2.1f,2));
 v=28+87*light+18*(1-u*u)-12*b;
 if(shell>.91)v=12;
 if(shell>.95)v=42+87*max(0.f,-b);
 if(shell>.985)v=8;
 if(r<45)v=10;
 led=0; a=1;
 }
 B* o=dst+3*(j*1672+i);
 for(int k=0;k<3;k++)o[k]=clamp(o[k]*(1-a)+a*(v*(k==2?1.11f:1.f)+led*(k==0?15:k==1?218:75)),0.f,255.f);
 }
}
mesh(12,306,[&](float f,float y){
float w=curve(y,{{12,15},{16,40},{28,71},{48,99},{75,123},{102,137},{132,146},{148,159},{175,166},{208,165},{232,157},{245,138},{264,127},{280,111},{290,90},{300,57},{306,12}});
float x=w*f,h=y-161,z=145*sqrtf(max(0.f,(1-f*f)*(1-h*h/22801)))+64*expf(-x*x/1550-(y-244)*(y-244)/1560);
float u=x*cosf(yaw)+z*sinf(yaw),v=h*cosf(pitch)+(z*cosf(yaw)-x*sinf(yaw))*sinf(pitch);
float eye=expf(-powf((abs(x)-65)/20,4)-powf((y-184)/16,4));
return V{cx+u*cosf(roll)-v*sinf(roll)+roll*98,cy-159+u*sinf(roll)+v*cosf(roll),317+x-look*eye,y};});
}
