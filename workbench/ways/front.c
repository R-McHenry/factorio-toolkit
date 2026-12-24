#include <stdlib.h>
/* rows of a (n x d, less is better, already sorted so a row can only be beaten by one before it, or an equal one); ids of the rows no kept row beats within tol */
long front(const double *a, long n, int d, double eps, long *ids){ long m=0; double *k=malloc(sizeof(double)*d*(n?n:1));
 for(long i=0;i<n;i++){ const double *x=a+i*d; int bad=0; for(long j=0;j<m;j++){ const double *y=k+j*d; int t=0; while(t<d && y[t]<=x[t]+eps) t++; if(t==d){ bad=1; if(j>8){ for(int c=0;c<d;c++){ double z=k[j/2*d+c]; k[j/2*d+c]=k[j*d+c]; k[j*d+c]=z; } } break; } }
  if(!bad){ for(int c=0;c<d;c++) k[m*d+c]=x[c]; ids[m++]=i; } } free(k); return m; }
