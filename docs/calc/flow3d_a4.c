// SPDX-License-Identifier: CC-BY-SA-4.0
// D3Q19 lattice Boltzmann solver, regularized, with Smagorinsky eddy viscosity and an anisotropic Darcy drag.
// Compiled and called by flow3d_a4.py.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define Q 19
static const int C[Q][3]={{0,0,0},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1},{1,1,0},{-1,-1,0},{1,-1,0},{-1,1,0},{1,0,1},{-1,0,-1},{1,0,-1},{-1,0,1},{0,1,1},{0,-1,-1},{0,1,-1},{0,-1,1}};
static const int O[Q]={0,2,1,4,3,6,5,8,7,10,9,12,11,14,13,16,15,18,17};
#define W(i) ((i)==0?1.f/3.f:(i)<7?1.f/18.f:1.f/36.f)

// Mirror of each direction at a wall across z, across y and across both
static const int M[3][Q]={{0,1,2,3,4,6,5,7,8,9,10,13,14,11,12,17,18,15,16},{0,1,2,4,3,5,6,9,10,7,8,11,12,13,14,18,17,16,15},{0,1,2,4,3,6,5,9,10,7,8,13,14,11,12,16,15,18,17}};
// nb[n*Q+i]: cell the population i comes from, or -1 wall, -2 fan inlet, -3 open air,
// -4, -5, -6 wall without friction across z, y, both (fin core: the Darcy drag already holds the friction of these walls)
// kind[n]: 0 free air, 1 fin core, 2 damped zone next to the open boundary.
// f, g: populations (deviation from rest). u, rho: last step. um, pm: sums over the averaged steps. Returns the top speed.
double run(long N,float*f,float*g,const int*nb,const unsigned char*kind,const float*uin,float nu,float nucore,float cs2,const float*K,
         long t0,long steps,long ramp,int avg,float*u,float*rho,double*um,double*pm){
  float*F0=f;
  for(long t=t0;t<t0+steps;t++){
    float s=t<ramp?0.5f*(1.f-cosf(3.14159265f*t/ramp)):1.f;
    #pragma omp parallel for schedule(static)
    for(long n=0;n<N;n++){
      float h[Q]; const int*b=nb+n*Q; const float*un=u+3*n; float uu=un[0]*un[0]+un[1]*un[1]+un[2]*un[2];
      for(int i=0;i<Q;i++){
        int m=b[i];
        if(m>=0)h[i]=f[(long)m*Q+i];
        else if(m==-1)h[i]=f[n*Q+O[i]];
        else if(m==-2)h[i]=f[n*Q+O[i]]+6.f*W(i)*s*(C[i][0]*uin[3*n]+C[i][1]*uin[3*n+1]+C[i][2]*uin[3*n+2]);
        else if(m<=-4)h[i]=f[n*Q+M[-4-m][i]];
        else{float cu=C[i][0]*un[0]+C[i][1]*un[1]+C[i][2]*un[2];h[i]=W(i)*(3.f*cu+4.5f*cu*cu-1.5f*uu);}   // open air: rest density, own velocity
      }
      float r=0,v[3]={0,0,0};
      for(int i=0;i<Q;i++){r+=h[i];for(int a=0;a<3;a++)v[a]+=C[i][a]*h[i];}
      float R=1.f+r,F[3]={0,0,0};
      if(kind[n]==1)for(int a=0;a<3;a++){v[a]/=R*(1.f+0.5f*K[a]);F[a]=-K[a]*R*v[a];}
      else for(int a=0;a<3;a++)v[a]/=R;
      float vv=v[0]*v[0]+v[1]*v[1]+v[2]*v[2],P[6]={0,0,0,0,0,0},e[Q];
      for(int i=0;i<Q;i++){
        float cu=C[i][0]*v[0]+C[i][1]*v[1]+C[i][2]*v[2];
        e[i]=W(i)*(r+R*(3.f*cu+4.5f*cu*cu-1.5f*vv)); float q=h[i]-e[i];
        P[0]+=C[i][0]*C[i][0]*q;P[1]+=C[i][1]*C[i][1]*q;P[2]+=C[i][2]*C[i][2]*q;P[3]+=C[i][0]*C[i][1]*q;P[4]+=C[i][0]*C[i][2]*q;P[5]+=C[i][1]*C[i][2]*q;
      }
      float tau0=0.5f+3.f*(kind[n]==1?nucore:kind[n]==2?0.12f:nu),S=sqrtf(2.f*(P[0]*P[0]+P[1]*P[1]+P[2]*P[2]+2.f*(P[3]*P[3]+P[4]*P[4]+P[5]*P[5])));
      float tau=kind[n]==1?tau0:0.5f*(tau0+sqrtf(tau0*tau0+18.f*cs2*S/R)),k=1.f-1.f/tau,tr=(P[0]+P[1]+P[2])/3.f;
      // Limiter: where the stress part grows far beyond a resolved flow, damp it so that a sharp corner cannot blow up
      float lim=S/(R*(0.02f+0.3f*vv)); if(lim>1.f&&k>0)k/=lim;
      for(int i=0;i<Q;i++){
        float x=C[i][0],y=C[i][1],z=C[i][2],cu=x*v[0]+y*v[1]+z*v[2];
        float q=4.5f*W(i)*(x*x*P[0]+y*y*P[1]+z*z*P[2]+2.f*(x*y*P[3]+x*z*P[4]+y*z*P[5])-tr);
        // Drag: the regularized step keeps only the stresses, so the full second half of the momentum change is added here
        float d=0;if(kind[n]==1){float cf=x*F[0]+y*F[1]+z*F[2];d=W(i)*(1.5f*cf+(1.f-0.5f/tau)*(9.f*cu*cf-3.f*(v[0]*F[0]+v[1]*F[1]+v[2]*F[2])));}
        g[n*Q+i]=e[i]+k*q+d;
      }
      for(int a=0;a<3;a++)u[3*n+a]=v[a]; rho[n]=r;
      if(avg){for(int a=0;a<3;a++)um[3*n+a]+=v[a];pm[n]+=r/3.;}
    }
    float*w=f;f=g;g=w;
  }
  if(f!=F0)memcpy(F0,f,sizeof(float)*Q*N);          // always hand the state back in the first array
  double top=0;
  #pragma omp parallel for reduction(max:top)
  for(long n=0;n<N;n++){double q=u[3*n]*u[3*n]+u[3*n+1]*u[3*n+1]+u[3*n+2]*u[3*n+2];if(!(q<1e3))q=1e3;if(q>top){top=q;}}
  return sqrt(top);
}

// Steady air temperature on the averaged flow: upwind advection, diffusion, heat from the fins. Returns the last change.
double heat(long N,const int*nb,const unsigned char*kind,const float*u,float al,float alcore,float ntu,float Tin,float Tw,float*T,int sweeps){
  double d=0;
  for(int s=0;s<sweeps;s++){ d=0;
    for(long j=0;j<N;j++){ long n=s&1?j:N-1-j; const int*b=nb+n*Q; const float*v=u+3*n;
      float a=kind[n]==1?alcore:al,A=0,B=0;
      for(int i=1;i<7;i++){ int m=b[i]; if(m==-1||m<=-4)continue;  // the cell on the side the population i comes from
        float vn=v[0]*C[i][0]+v[1]*C[i][1]+v[2]*C[i][2],w=(vn>0?vn:0)+(m==-3?0:a); float Tm=m>=0?T[m]:m==-2?Tin:T[n];
        A+=w;B+=w*Tm; }
      if(kind[n]==1){float h=ntu*fabsf(v[0]);A+=h;B+=h*Tw;}
      if(A>0){float x=B/A;double e=fabs(x-T[n]);if(e>d)d=e;T[n]=x;}
    } }
  return d;
}
