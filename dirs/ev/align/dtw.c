#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#include <float.h>
/* banded DTW. rows i in [0,n), allowed cols [lo[i],hi[i]). returns path length; path written to pi,pj (reverse order) */
int dtw(const float* A,int n,const float* B,int m,int d,const int* lo,const int* hi,int* pi,int* pj){
  long* off=malloc(sizeof(long)*(n+1)); off[0]=0;
  for(int i=0;i<n;i++) off[i+1]=off[i]+(hi[i]-lo[i]);
  uint8_t* bp=malloc(off[n]); double* prev=malloc(sizeof(double)*m); double* cur=malloc(sizeof(double)*m);
  for(int j=0;j<m;j++){prev[j]=DBL_MAX;cur[j]=DBL_MAX;}
  for(int i=0;i<n;i++){
    int pl=i>0?lo[i-1]:0, ph=i>0?hi[i-1]:0;
    if(lo[i]>0) cur[lo[i]-1]=DBL_MAX;
    for(int j=lo[i];j<hi[i];j++){
      double c=0; const float* a=A+(long)i*d; const float* b=B+(long)j*d;
      for(int k=0;k<d;k++){double t=a[k]-b[k];c+=t*t;} c=sqrt(c);
      double best; uint8_t dir;
      if(i==0&&j==0){cur[j]=c;bp[off[i]]=3;continue;}
      double dg=(i>0&&j>0&&j-1>=pl&&j-1<ph)?prev[j-1]:DBL_MAX;
      double up=(i>0&&j>=pl&&j<ph)?prev[j]:DBL_MAX;
      double lf=(j>lo[i])?cur[j-1]:DBL_MAX;
      best=dg;dir=0; if(up<best){best=up;dir=1;} if(lf<best){best=lf;dir=2;}
      if(best==DBL_MAX){cur[j]=DBL_MAX;bp[off[i]+j-lo[i]]=3;continue;}
      cur[j]=best+c; bp[off[i]+j-lo[i]]=dir;
    }
    double* t=prev;prev=cur;cur=t;
  }
  int i=n-1,j=m-1,L=0;
  while(1){ pi[L]=i;pj[L]=j;L++; if(i==0&&j==0)break;
    if(j<lo[i]||j>=hi[i]) break;
    uint8_t dir=bp[off[i]+j-lo[i]];
    if(dir==0){i--;j--;} else if(dir==1){i--;} else if(dir==2){j--;} else break; }
  free(off);free(bp);free(prev);free(cur); return L;
}
