// Cyber: juntas independentes, visor digital e mandíbula. Coordenadas em meia resolução.
#include <cmath>
#include <algorithm>
using namespace std;
using B=unsigned char;
struct Color {float r,g,b,a;};
inline float sat(float a){return clamp(a,0.f,1.f);}
inline float sq(float a){return a*a;}
inline float neck(float x){
 const float xx[]={149,158,173,194,215,243,280,327,375,405,432,454,475,498,516};
 const float yy[]={202,206,234,259,272,279,285,290,291,290,288,279,267,238,225};
 for(int i=1;i<15;i++)if(x<xx[i])return yy[i-1]+(yy[i]-yy[i-1])*(x-xx[i-1])/(xx[i]-xx[i-1]);
 return 225;
}
inline int part(float x,float y){
 if(y<205 || (x>150 && x<515 && y<neck(x)))return 3;
 if(y<395 && x<min(208.f,207-.63f*(y-270)))return 1;
 if(y<410 && x>max(419.f,412+.54f*(y-290)))return 2;
 return 0;
}
inline Color readpix(B* s,float x,float y){
 float u=2*x,v=2*y;
 int i=u,j=v;
 if(i<0||j<0||i>=1253||j>=1253)return {};
 float a=u-i,b=v-j;
 B* p=s+4*(1254*j+i);
 auto channel=[&](int k){return (1-b)*((1-a)*p[k]+a*p[k+4])+b*((1-a)*p[k+5016]+a*p[k+5020]);};
 return {channel(0),channel(1),channel(2),channel(3)};
}
extern "C" void render(B* src,B* dst,int n,float zoom,float offset,float opacity,float tilt,float yaw,float nod,float blink,float smile,float open,float a1,float a2,float breath){
 float ct=cosf(tilt),st=sinf(tilt),c1=cosf(a1),s1=sinf(a1),c2=cosf(a2),s2=sinf(a2);
 for(int j=0;j<n;j++)for(int i=0;i<n;i++){
 float x=(i-n*.5f)/zoom+313,y=(j-n*.5f-offset)/zoom+313;
 B* d=dst+4*(j*n+i);
 d[0]=d[1]=d[2]=d[3]=0;
 // Disco óptico de 120 mm, furo de 15 mm. Reflexos sob a luz da sala.
 if(j>630 && opacity>0){
   float X=(i-381.f)/252.f,Y=(j-711.f)/48.f;
   float r=hypotf(X,Y), a=atan2f(Y,X), rb=hypotf(X,Y-.087f);
   float cover=sat((1-r)*90)*sat((r-.125f)*85);
   float side=sat((1-rb)*90)*sat((rb-.125f)*85);
   float glow=expf(-sq((rb-1)/.057f));
   float shadow=1-.91f*expf(-sq((abs(X)-.32f)/.245f)-sq((Y+.125f)/.37f));
   float sector=sinf(3*a+.55f+.025f*breath);
   float band=expf(-sq(sector/.49f));
   float phase=sector*8.5f+.6f*r;
   float silver=143+46*cosf(4*a+.3f)+24*sinf(8*a-.15f)+3*cosf(104*r);
   float shine=53*expf(-sq((r-.963f)/.014f))+48*expf(-sq((r-.36f)/.018f));
   for(int k=0;k<3;k++){
     float tint=k==0?0:k==1?16:28;
     float green=k==0?26:k==1?255:162;
     float col=silver+tint+shine+band*(94*cosf(phase-2.0944f*k)+27);
     if(r<.354f)col=55+tint+36*cosf(3*a)+90*expf(-sq((r-.31f)/.018f));
     if(r<.245f)col=117+tint+60*cosf(2*a);
     if(r<.15f)col=220+tint;
     if(r>.978f)col=green;
     float base=side*(.47f*green+40)+glow*.47f*green;
     d[k]=clamp((base*(1-cover)+col*cover)*shadow,0.f,255.f);
   }
   d[3]=255*sat(cover+side+.45f*glow)*opacity;
 }
 if(x<0||x>626||y<0||y>625)continue;
 Color col{};
 float by=y+breath*sat((545-y)/225);
 if(by>235 && x>137&&x<473){
   if(by>275 && (by>400 || (x>208-(by-280)*.49 && x<409+(by-280)*.425)))col=readpix(src,x,by);
   else if(sq((x-314)/115)+sq((by-351)/105)<1){
     float light=145+56*sat((by-255)/40);
     col={light,light,light+7,255};
   }
 }
 Color torso=col; col={};
 // Asas giram por trás das juntas circulares.
 if(by>270&&by<500&&(x<245||x>370)){
   bool left=x<245;
   float px=left?164:448,py=left?330:337;
   float dx=x-px,dy=by-py;
   float c=left?c1:c2,s=left?s1:s2;
   float u=(left?178:427)+c*dx+s*dy,v=(left?306:328)-s*dx+c*dy;
   if(part(u,v)==(left?1:2) && (left?v>215:v>263)){
      Color arm=readpix(src,u,v);
      if((left?u<202:(v>268 && u>max(419.f,440.f-.43f*(v-290)))) && arm.a>135 && (left?x<240:x>371))col=arm;
   }
   if(hypotf(dx,dy)<31)col={20,22,24,255};
   if(dx*dx+dy*dy<sq(left?25:26))col=readpix(src,(left?178:427)+dx,(left?306:328)+dy);
   if(col.a<40 && sq((dx+(left?-16:16))/14)+sq(dy/21)<1)col={29,32,35,255};
 }
 if(torso.a>40){
   if(by>282 && by<378 && x>390+.48*(by-313)){
    float v=20+22*sat((x-400)/44);float w=sat((x-390-.48f*(by-313))/9)*sat((378-by)/10);torso={v*w+torso.r*(1-w),(v+1)*w+torso.g*(1-w),(v+5)*w+torso.b*(1-w),255};
   }
   col=torso;
 }
 if(by<330 && x>101&&x<550){
   float dx=x-330,dy=by-270;
   float u=330+ct*dx+st*dy,v=270-st*dx+ct*dy;
   float depth=sqrtf(sat(1-sq((u-330)/190)-sq((v-160)/145)));
   u-=yaw*depth;v-=nod*depth;
   if(part(u,v)==3 && v>0){
     Color h=readpix(src,u,v);
     if(h.a>12){
      // Visor: recolhe a íris e acende uma linha curva na piscada.
      bool l=u<306;
      float ex=l?232:381,ey=l?161:179;
      float X=u-ex,Y=v-ey-.115f*X;
      if(abs(X)<47&&abs(Y)<49){
        float lid=1-blink;
        float ly=Y+smile*4;
        float radius=1-sq(X/46)-sq(ly/50);
        if(radius>0){
          float z=ly/max(.07f,lid);
          Color iris=abs(z)<45?readpix(src,u-5.f*sat(radius*2),ey+.115f*X+z+3.f*sat(radius*2)):Color{8,11,12,255};
          float k=sat(radius*5);
          float line=blink*sat((31-abs(X))/5)*expf(-sq((Y+6-.011f*X*X)/3));
          h.r=h.r*(1-k)+iris.r*k+line*60;
          h.g=h.g*(1-k)+iris.g*k+line*242;
          h.b=h.b*(1-k)+iris.b*k+line*127;
        }
      }
      // Mandíbula: dobradiça ao longo da linha do bico superior.
      float mx=u-298, hinge=200+.119f*mx+.001f*mx*mx;
      float my=v-hinge;
      if(abs(mx)<49&&my>=0&&v<261){
         float ratio=.18f+.82f*open;
         float sy=hinge+my/ratio;
         Color lower=sy<257?readpix(src,u,sy):Color{12,10,12,255};
         float weight=sat((49-abs(mx))*.25f)*sat((261-v)*.32f);
         h.r+=(lower.r-h.r)*weight;h.g+=(lower.g-h.g)*weight;h.b+=(lower.b-h.b)*weight;
      }
      col=h;
     }
   }
 }
 if(col.a<36)continue;
 auto byte=[](float f){return (B)clamp(f+.5f,0.f,255.f);};
 d[0]=byte(col.r);d[1]=byte(col.g);d[2]=byte(col.b);d[3]=byte(opacity*col.a);
 }}
