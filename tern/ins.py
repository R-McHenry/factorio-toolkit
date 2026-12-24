f='C:/fk/tern/make_plan.py'; s=open(f).read()
a="[ when built heavy and built eciask1\n"; assert s.count(a)==1
s=s.replace(a,a+"  # (its one asking chest and the silo's are the pole makers' two: none can be made before the packs from orbit)\n  decon 12,3,12,3\n  decon 12,7,12,7\n"); open(f,'w').write(s)
