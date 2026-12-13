# Pair ports of the corpus, sorted (pass 37)

Made by `tools/measurements/lanes/pair_rewrite.py --sort` from the designs as they stood before the pass. Before it, an edge of two lanes was one port, every net that named it took both lanes, and nets meeting there joined: so a pair port of one item (`x | x`) could only ever be one net's, a whole belt. The sort follows the owner's rules (G14, J7): one net over `x | x` is a whole belt, written `in x`; `a | b` is two ports, a lane each, and its nets one a lane.

- same item, one net, whole belt: 175 port lines
- two items, two ports (a net a lane): 95 port lines
- same item, two nets: 0 port lines (none can be written before the pass: two nets naming one port joined into one)
- doubtful (marked below; written as a whole belt, the reading that keeps the elaborated nets as they route today): 16

## Doubtful, for the owner

- bay-blubay:88 `port cu_in: in copper-plate | copper-plate @(9, 10, s)`: net c1/rm/cu5, c2/rm/cu5 is laid lane by lane today (`net=c1/rm/cu5|c1/rm/cu5`): a net a lane was a possible reading
- bay-blubay:89 `port cu_out: out copper-plate | copper-plate @(9, 0, n)`: net c1/rm/cu5, c2/rm/cu5 is laid lane by lane today (`net=c1/rm/cu5|c1/rm/cu5`): a net a lane was a possible reading
- bay-ldsbay:83 `port cu_in: in copper-plate | copper-plate @(3, 3, s)`: net c1/cu12, c2/cu12 is laid lane by lane today (`net=c1/cu12|c1/cu12`): a net a lane was a possible reading
- bay-ldsbay:84 `port cu_out: out copper-plate | copper-plate @(3, 0, n)`: net c1/cu12, c2/cu12 is laid lane by lane today (`net=c1/cu12|c1/cu12`): a net a lane was a possible reading
- bay-pubay:147 `port g_in: in electronic-circuit | electronic-circuit @(9, 3, s)`: net c1/green, c2/green is laid lane by lane today (`net=c1/green|c1/green`): a net a lane was a possible reading
- bay-pubay:148 `port g_out: out electronic-circuit | electronic-circuit @(9, 0, n)`: net c1/green, c2/green is laid lane by lane today (`net=c1/green|c1/green`): a net a lane was a possible reading
- bay-purbay:53 `port c_in: in $c | $c @(9, 3, s)`: net c1/rails, c2/rails is laid lane by lane today (`net=c1/rails|c1/rails`): a net a lane was a possible reading
- bay-purbay:54 `port c_out: out $c | $c @(9, 0, n)`: net c1/rails, c2/rails is laid lane by lane today (`net=c1/rails|c1/rails`): a net a lane was a possible reading
- chain-bluchain:87 `port cu_in: in copper-plate | copper-plate @(9, 10, s)`: net c/rm/cu5 is laid lane by lane today (`net=c/rm/cu5|c/rm/cu5`): a net a lane was a possible reading
- chain-bluchain:88 `port cu_out: out copper-plate | copper-plate @(9, 0, n)`: net c/rm/cu5 is laid lane by lane today (`net=c/rm/cu5|c/rm/cu5`): a net a lane was a possible reading
- chain-puchain:145 `port g_in: in electronic-circuit | electronic-circuit @(9, 3, s)`: net green is laid lane by lane today (`net=green|green`): a net a lane was a possible reading
- chain-puchain:146 `port g_out: out electronic-circuit | electronic-circuit @(9, 0, n)`: net green is laid lane by lane today (`net=green|green`): a net a lane was a possible reading
- chain-purchain:53 `port c_in: in $c | $c @(9, 3, s)`: net rails is laid lane by lane today (`net=rails|rails`): a net a lane was a possible reading
- chain-purchain:54 `port c_out: out $c | $c @(9, 0, n)`: net rails is laid lane by lane today (`net=rails|rails`): a net a lane was a possible reading
- mod-redmod:83 `port cu_in: in copper-plate | copper-plate @(9, 10, s)`: net cu5 is laid lane by lane today (`net=cu5|cu5`): a net a lane was a possible reading
- mod-redmod:84 `port cu_out: out copper-plate | copper-plate @(9, 0, n)`: net cu5 is laid lane by lane today (`net=cu5|cu5`): a net a lane was a possible reading

## Same item: whole belt (written `in x`)

- balancer-4x4-rory:16 `port i0: in $item | $item @(0, 14, s)` (net a0)
- balancer-4x4-rory:17 `port i1: in $item | $item @(1, 14, s)` (net a0)
- balancer-4x4-rory:18 `port i2: in $item | $item @(2, 14, s)` (net a0)
- balancer-4x4-rory:19 `port i3: in $item | $item @(3, 14, s)` (net a0)
- balancer-4x4-rory:20 `port o0: out $item | $item @(0, 0, n)` (net a0)
- balancer-4x4-rory:21 `port o1: out $item | $item @(1, 0, n)` (net a0)
- balancer-4x4-rory:22 `port o2: out $item | $item @(2, 0, n)` (net a0)
- balancer-4x4-rory:23 `port o3: out $item | $item @(3, 0, n)` (net a0)
- balancer-4x4-rory:27 `port i0: in iron-plate | iron-plate @(0, 16, s) rate=15/s` (net a0)
- balancer-4x4-rory:28 `port i1: in iron-plate | iron-plate @(1, 16, s) rate=15/s` (net a0)
- balancer-4x4-rory:29 `port i2: in iron-plate | iron-plate @(2, 16, s) rate=15/s` (net a0)
- balancer-4x4-rory:30 `port i3: in iron-plate | iron-plate @(3, 16, s) rate=15/s` (net a0)
- balancer-4x4-rory:31 `port o0: out iron-plate | iron-plate @(0, 0, n) rate=15/s` (net a0)
- balancer-4x4-rory:32 `port o1: out iron-plate | iron-plate @(1, 0, n) rate=15/s` (net a0)
- balancer-4x4-rory:33 `port o2: out iron-plate | iron-plate @(2, 0, n) rate=15/s` (net a0)
- balancer-4x4-rory:34 `port o3: out iron-plate | iron-plate @(3, 0, n) rate=15/s` (net a0)
- balancer-4x4:12 `port i0: in $item | $item @(0, 0, w)` (net a0)
- balancer-4x4:13 `port i1: in $item | $item @(0, 1, w)` (net a0)
- balancer-4x4:14 `port i2: in $item | $item @(0, 4, w)` (net a0)
- balancer-4x4:15 `port i3: in $item | $item @(0, 5, w)` (net a0)
- balancer-4x4:16 `port o0: out $item | $item @(16, 0, e)` (net a0)
- balancer-4x4:17 `port o1: out $item | $item @(16, 1, e)` (net a0)
- balancer-4x4:18 `port o2: out $item | $item @(16, 4, e)` (net a0)
- balancer-4x4:19 `port o3: out $item | $item @(16, 5, e)` (net a0)
- balancer-4x4:23 `port i0: in iron-plate | iron-plate @(0, 5, w) rate=15/s` (net a0)
- balancer-4x4:24 `port i1: in iron-plate | iron-plate @(0, 6, w) rate=15/s` (net a0)
- balancer-4x4:25 `port i2: in iron-plate | iron-plate @(0, 9, w) rate=15/s` (net a0)
- balancer-4x4:26 `port i3: in iron-plate | iron-plate @(0, 10, w) rate=15/s` (net a0)
- balancer-4x4:27 `port o0: out iron-plate | iron-plate @(30, 5, e) rate=15/s` (net a0)
- balancer-4x4:28 `port o1: out iron-plate | iron-plate @(30, 6, e) rate=15/s` (net a0)
- balancer-4x4:29 `port o2: out iron-plate | iron-plate @(30, 9, e) rate=15/s` (net a0)
- balancer-4x4:30 `port o3: out iron-plate | iron-plate @(30, 10, e) rate=15/s` (net a0)
- bay-blubay:49 `port ore_in: in $ore | $ore @(3, 2, s)` (net c1/em/fs, c2/em/fs, s1n_...)
- bay-blubay:50 `port ore_out: out $ore | $ore @(3, 0, n)` (net c1/em/fs, c2/em/fs, s1n_...)
- bay-blubay:88 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net c1/rm/cu5, c2/rm/cu5) DOUBTFUL
- bay-blubay:89 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net c1/rm/cu5, c2/rm/cu5) DOUBTFUL
- bay-blubay:109 `port coal_in: in coal | coal @(9, 7, s)` (net s0n_, s0s_)
- bay-blubay:138 `port ab_in: in $a | $a @(3, 3, s)` (net c1/em/fep, c2/em/fep)
- bay-blubay:139 `port ab_out: out $a | $a @(3, 0, n)` (net c1/em/fep, c2/em/fep)
- bay-blubay:155 `port c_in: in $c | $c @(9, 3, s)` (net c1/em/pipes, c2/em/pipes, h_sulfur_)
- bay-blubay:156 `port c_out: out $c | $c @(9, 0, n)` (net c1/em/pipes, c2/em/pipes, h_sulfur_)
- bay-blubay:177 `port cu_in: in copper-ore | copper-ore @(3, 55, s)` (net s1n_, s1s_)
- bay-blubay:178 `port fe_in: in iron-ore | iron-ore @(13, 55, s)` (net s2n_, s2s_)
- bay-blubay:207 `port fe_in: in iron-ore | iron-ore @(57, 39, s)` (net s2n_, s2s_)
- bay-blubay:228 `port cu_in: in copper-ore | copper-ore @(3, 59, s)` (net s1n_, s1s_)
- bay-blubay:229 `port fe_in: in iron-ore | iron-ore @(13, 59, s)` (net s2n_, s2s_)
- bay-blubay:233 `port sulfur_in: in sulfur | sulfur @(100, 59, s)` (net h_sulfur_)
- bay-efbay:56 `port ore_in: in $ore | $ore @(3, 2, s)` (net c1/fs, c2/fs, s1n_...)
- bay-efbay:57 `port ore_out: out $ore | $ore @(3, 0, n)` (net c1/fs, c2/fs, s1n_...)
- bay-efbay:94 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net c1/cu5, c2/cu5)
- bay-efbay:95 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net c1/cu5, c2/cu5)
- bay-efbay:149 `port fe_in: in iron-ore | iron-ore @(3, 51, s)` (net s2n_, s2s_)
- bay-efbay:150 `port stone_in: in stone | stone @(33, 51, s)` (net s3n_, s3s_)
- bay-efbay:151 `port cu_in: in copper-ore | copper-ore @(43, 51, s)` (net s1n_, s1s_)
- bay-grnbay:34 `port ore_in: in $ore | $ore @(3, 2, s)` (net s0n_, s0s_, s1n_...)
- bay-grnbay:35 `port ore_out: out $ore | $ore @(3, 0, n)` (net s0n_, s0s_, s1n_...)
- bay-grnbay:96 `port fe_in: in iron-ore | iron-ore @(3, 43, s)` (net s1n_, s1s_)
- bay-grnbay:97 `port cu_in: in copper-ore | copper-ore @(33, 43, s)` (net s0n_, s0s_)
- bay-ldsbay:50 `port ore_in: in $ore | $ore @(3, 2, s)` (net c1/fe1, c2/fe1, s1n_...)
- bay-ldsbay:51 `port ore_out: out $ore | $ore @(3, 0, n)` (net c1/fe1, c2/fe1, s1n_...)
- bay-ldsbay:83 `port cu_in: in copper-plate | copper-plate @(3, 3, s)` (net c1/cu12, c1/cu3, c2/cu12...) DOUBTFUL
- bay-ldsbay:84 `port cu_out: out copper-plate | copper-plate @(3, 0, n)` (net c1/cu12, c1/cu3, c2/cu12...) DOUBTFUL
- bay-ldsbay:107 `port cu_in: in copper-ore | copper-ore @(3, 53, s)` (net s1n_, s1s_)
- bay-ldsbay:108 `port cu_in2: in copper-ore | copper-ore @(34, 53, s)` (net s2n_, s2s_)
- bay-ldsbay:109 `port fe_in: in iron-ore | iron-ore @(55, 53, s)` (net s3n_, s3s_)
- bay-pmbay:50 `port ore_in: in $ore | $ore @(3, 2, s)` (net s1n_, s1s_, s2n_...)
- bay-pmbay:51 `port ore_out: out $ore | $ore @(3, 0, n)` (net s1n_, s1s_, s2n_...)
- bay-pmbay:88 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net c1/cu5, c2/cu5)
- bay-pmbay:89 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net c1/cu5, c2/cu5)
- bay-pmbay:107 `port coal_in: in coal | coal @(9, 7, s)` (net s0n_, s0s_)
- bay-pmbay:147 `port cu_in: in copper-ore | copper-ore @(3, 55, s)` (net s1n_, s1s_)
- bay-pmbay:148 `port fe_in: in iron-ore | iron-ore @(13, 55, s)` (net s2n_, s2s_)
- bay-pubay:72 `port ore_in: in $ore | $ore @(3, 2, s)` (net s1n_, s1s_, s2n_...)
- bay-pubay:73 `port ore_out: out $ore | $ore @(3, 0, n)` (net s1n_, s1s_, s2n_...)
- bay-pubay:110 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net c1/cu5, c2/cu5)
- bay-pubay:111 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net c1/cu5, c2/cu5)
- bay-pubay:147 `port g_in: in electronic-circuit | electronic-circuit @(9, 3, s)` (net c1/green, c2/green) DOUBTFUL
- bay-pubay:148 `port g_out: out electronic-circuit | electronic-circuit @(9, 0, n)` (net c1/green, c2/green) DOUBTFUL
- bay-pubay:173 `port cu_in: in copper-ore | copper-ore @(2, 51, s)` (net s1n_, s1s_)
- bay-pubay:174 `port fe_in: in iron-ore | iron-ore @(6, 51, s)` (net s3n_, s3s_)
- bay-pubay:175 `port cu_in2: in copper-ore | copper-ore @(58, 51, s)` (net s2n_, s2s_)
- bay-purbay:37 `port ore_in: in $ore | $ore @(3, 2, s)` (net c1/r1/fs, c1/r2/fs, c2/r1/fs...)
- bay-purbay:38 `port ore_out: out $ore | $ore @(3, 0, n)` (net c1/r1/fs, c1/r2/fs, c2/r1/fs...)
- bay-purbay:53 `port c_in: in $c | $c @(9, 3, s)` (net c1/rails, c2/rails) DOUBTFUL
- bay-purbay:54 `port c_out: out $c | $c @(9, 0, n)` (net c1/rails, c2/rails) DOUBTFUL
- bay-purbay:68 `port fe_in: in iron-plate | iron-plate @(3, 3, s)` (net c1/fs, c2/fs)
- bay-purbay:82 `port c_in: in iron-stick | iron-stick @(10, 3, s)` (net c1/sticks, c2/sticks)
- bay-purbay:95 `port ore_in: in iron-ore | iron-ore @(3, 39, s)` (net s0n_, s0s_)
- bay-purbay:115 `port fe_in: in iron-ore | iron-ore @(3, 51, s)` (net s0n_, s0s_)
- bay-purbay:116 `port stone_in: in stone | stone @(40, 51, s)` (net s1n_, s1s_)
- bay-redbay:30 `port ore_in: in $ore | $ore @(3, 2, s)` (net s0n_, s0s_, s1n_...)
- bay-redbay:31 `port ore_out: out $ore | $ore @(3, 0, n)` (net s0n_, s0s_, s1n_...)
- bay-redbay:68 `port fe_in: in iron-ore | iron-ore @(3, 43, s)` (net s1n_, s1s_)
- bay-redbay:69 `port cu_in: in copper-ore | copper-ore @(23, 43, s)` (net s0n_, s0s_)
- bay-rfbay:51 `port ore_in: in $ore | $ore @(3, 2, s)` (net c1/fs, c2/fs, s0n_...)
- bay-rfbay:52 `port ore_out: out $ore | $ore @(3, 0, n)` (net c1/fs, c2/fs, s0n_...)
- bay-rfbay:148 `port cu_in: in copper-ore | copper-ore @(3, 51, s)` (net s0n_, s0s_)
- bay-rfbay:149 `port fe_in: in iron-ore | iron-ore @(13, 51, s)` (net s1n_, s1s_)
- bay-yelbay:38 `port c_in: in $c | $c @(9, 3, s)` (net b_rf_in_)
- bay-yelbay:39 `port c_out: out $c | $c @(9, 0, n)` (net b_rf_in_)
- bay-yelbay:54 `port rf_in: in flying-robot-frame | flying-robot-frame @(9, 43, s)` (net b_rf_in_)
- chain-bluchain:48 `port ore_in: in $ore | $ore @(3, 2, s)` (net c/em/fs, cu_, fe_)
- chain-bluchain:49 `port ore_out: out $ore | $ore @(3, 0, n)` (net c/em/fs, cu_, fe_)
- chain-bluchain:87 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net c/rm/cu5) DOUBTFUL
- chain-bluchain:88 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net c/rm/cu5) DOUBTFUL
- chain-bluchain:108 `port coal_in: in coal | coal @(9, 7, s)` (net coal__)
- chain-bluchain:137 `port ab_in: in $a | $a @(3, 3, s)` (net c/em/fep)
- chain-bluchain:138 `port ab_out: out $a | $a @(3, 0, n)` (net c/em/fep)
- chain-bluchain:154 `port c_in: in $c | $c @(9, 3, s)` (net c/em/pipes, sul_)
- chain-bluchain:155 `port c_out: out $c | $c @(9, 0, n)` (net c/em/pipes, sul_)
- chain-bluchain:176 `port cu_in: in copper-ore | copper-ore @(3, 55, s)` (net cu_)
- chain-bluchain:177 `port fe_in: in iron-ore | iron-ore @(13, 55, s)` (net fe_)
- chain-bluchain:206 `port fe_in: in iron-ore | iron-ore @(57, 39, s)` (net fe_)
- chain-bluchain:227 `port cu_in: in copper-ore | copper-ore @(3, 59, s)` (net cu_)
- chain-bluchain:228 `port fe_in: in iron-ore | iron-ore @(13, 59, s)` (net fe_)
- chain-bluchain:232 `port sulfur_in: in sulfur | sulfur @(100, 59, s)` (net sul_)
- chain-bluchain:245 `port cu_in: in copper-ore | copper-ore @(3, 60, s) rate=9.2819/s` (net cu_)
- chain-bluchain:246 `port fe_in: in iron-ore | iron-ore @(13, 60, s) rate=18.2245/s` (net fe_)
- chain-bluchain:250 `port sulfur_in: in sulfur | sulfur @(100, 60, s) rate=1.2056/s` (net sul_)
- chain-grnchain:33 `port ore_in: in $ore | $ore @(3, 2, s)` (net cu_, fe)
- chain-grnchain:34 `port ore_out: out $ore | $ore @(3, 0, n)` (net cu_, fe)
- chain-grnchain:92 `port fe_in: in iron-ore | iron-ore @(3, 43, s) rate=25.5652/s` (net fe)
- chain-grnchain:93 `port cu_in: in copper-ore | copper-ore @(33, 43, s) rate=5.2774/s` (net cu_)
- chain-pmchain:47 `port ore_in: in $ore | $ore @(3, 2, s)` (net cu, fe)
- chain-pmchain:48 `port ore_out: out $ore | $ore @(3, 0, n)` (net cu, fe)
- chain-pmchain:85 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net cu5)
- chain-pmchain:86 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net cu5)
- chain-pmchain:104 `port coal_in: in coal | coal @(9, 7, s)` (net coal_)
- chain-pmchain:140 `port cu_in: in copper-ore | copper-ore @(3, 55, s) rate=12.8897/s` (net cu)
- chain-pmchain:141 `port fe_in: in iron-ore | iron-ore @(13, 55, s) rate=7.0553/s` (net fe)
- chain-puchain:70 `port ore_in: in $ore | $ore @(3, 2, s)` (net cu, fe)
- chain-puchain:71 `port ore_out: out $ore | $ore @(3, 0, n)` (net cu, fe)
- chain-puchain:108 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net cu5)
- chain-puchain:109 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net cu5)
- chain-puchain:145 `port g_in: in electronic-circuit | electronic-circuit @(9, 3, s)` (net green) DOUBTFUL
- chain-puchain:146 `port g_out: out electronic-circuit | electronic-circuit @(9, 0, n)` (net green) DOUBTFUL
- chain-puchain:155 `port cu_in: in copper-ore | copper-ore @(2, 51, s) rate=40.9227/s` (net cu)
- chain-puchain:156 `port fe_in: in iron-ore | iron-ore @(6, 51, s) rate=30.3453/s` (net fe)
- chain-purchain:37 `port ore_in: in $ore | $ore @(3, 2, s)` (net fe_, r1/fs, r2/fs)
- chain-purchain:38 `port ore_out: out $ore | $ore @(3, 0, n)` (net fe_, r1/fs, r2/fs)
- chain-purchain:53 `port c_in: in $c | $c @(9, 3, s)` (net rails) DOUBTFUL
- chain-purchain:54 `port c_out: out $c | $c @(9, 0, n)` (net rails) DOUBTFUL
- chain-purchain:68 `port fe_in: in iron-plate | iron-plate @(3, 3, s)` (net fs)
- chain-purchain:81 `port c_in: in iron-stick | iron-stick @(9, 3, s)` (net sticks)
- chain-purchain:94 `port ore_in: in iron-ore | iron-ore @(3, 39, s)` (net fe_)
- chain-purchain:106 `port fe_in: in iron-ore | iron-ore @(3, 51, s) rate=31.2806/s` (net fe_)
- chain-purchain:107 `port stone_in: in stone | stone @(40, 51, s) rate=7.1976/s` (net stone)
- chain-redchain:37 `port ore_in: in $ore | $ore @(3, 2, s)` (net cu_, fe)
- chain-redchain:38 `port ore_out: out $ore | $ore @(3, 0, n)` (net cu_, fe)
- chain-redchain:65 `port fe_in: in iron-ore | iron-ore @(3, 43, s) rate=9.678/s` (net fe)
- chain-redchain:66 `port cu_in: in copper-ore | copper-ore @(23, 43, s) rate=6.0004/s` (net cu_)
- chain-rfchain:55 `port ore_in: in $ore | $ore @(3, 2, s)` (net c/fs, cu_, fe_)
- chain-rfchain:56 `port ore_out: out $ore | $ore @(3, 0, n)` (net c/fs, cu_, fe_)
- chain-rfchain:152 `port cu_in: in copper-ore | copper-ore @(3, 51, s)` (net cu_)
- chain-rfchain:153 `port fe_in: in iron-ore | iron-ore @(13, 51, s)` (net fe_)
- chain-rfchain:177 `port cu_in: in copper-ore | copper-ore @(3, 52, s) rate=3.7916/s` (net cu_)
- chain-rfchain:178 `port fe_in: in iron-ore | iron-ore @(13, 52, s) rate=9.2616/s` (net fe_)
- chain-yelchain:34 `port c_in: in $c | $c @(9, 3, s)` (net rf_)
- chain-yelchain:35 `port c_out: out $c | $c @(9, 0, n)` (net rf_)
- chain-yelchain:50 `port rf_in: in flying-robot-frame | flying-robot-frame @(9, 43, s)` (net rf_)
- chain-yelchain:60 `port rf_in: in flying-robot-frame | flying-robot-frame @(9, 44, s) rate=1.7309/s` (net rf_)
- mod-engmod:32 `port ore_in: in $ore | $ore @(3, 2, s)` (net fe_, fs)
- mod-engmod:33 `port ore_out: out $ore | $ore @(3, 0, n)` (net fe_, fs)
- mod-engmod:47 `port ab_in: in $a | $a @(3, 3, s)` (net fep)
- mod-engmod:48 `port ab_out: out $a | $a @(3, 0, n)` (net fep)
- mod-engmod:63 `port c_in: in $c | $c @(9, 3, s)` (net pipes)
- mod-engmod:64 `port c_out: out $c | $c @(9, 0, n)` (net pipes)
- mod-engmod:72 `port fe_in: in iron-ore | iron-ore @(57, 39, s) rate=14.3631/s` (net fe_)
- mod-redmod:45 `port ore_in: in $ore | $ore @(3, 2, s)` (net cu, fe)
- mod-redmod:46 `port ore_out: out $ore | $ore @(3, 0, n)` (net cu, fe)
- mod-redmod:83 `port cu_in: in copper-plate | copper-plate @(9, 10, s)` (net cu5) DOUBTFUL
- mod-redmod:84 `port cu_out: out copper-plate | copper-plate @(9, 0, n)` (net cu5) DOUBTFUL
- mod-redmod:102 `port coal_in: in coal | coal @(9, 7, s)` (net coal_)
- mod-redmod:123 `port cu_in: in copper-ore | copper-ore @(3, 55, s) rate=11.8889/s` (net cu)
- mod-redmod:124 `port fe_in: in iron-ore | iron-ore @(13, 55, s) rate=5.3804/s` (net fe)

## Two items: two ports

- bay-blubay:66 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- bay-blubay:67 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- bay-blubay:86 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- bay-blubay:87 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- bay-blubay:153 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- bay-blubay:154 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- bay-efbay:72 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- bay-efbay:73 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- bay-efbay:92 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- bay-efbay:93 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- bay-efbay:128 `port sb_in: in steel-plate | stone-brick @(3, 3, s)` -> `port steel_in, brick_in`
- bay-grnbay:53 `port in_in: in $l | $r @(3, 6, s)` -> `port l_in, r_in`
- bay-grnbay:54 `port in_out: out $l | $r @(3, 0, n)` -> `port l_out, r_out`
- bay-grnbay:85 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- bay-grnbay:86 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- bay-ldsbay:85 `port sp_in: in steel-plate | plastic-bar @(9, 3, s)` -> `port steel_in, plastic_in`
- bay-ldsbay:86 `port sp_out: out steel-plate | plastic-bar @(9, 0, n)` -> `port steel_out, plastic_out`
- bay-pmbay:66 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- bay-pmbay:67 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- bay-pmbay:86 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- bay-pmbay:87 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- bay-pmbay:135 `port gr_in: in electronic-circuit | advanced-circuit @(3, 3, s)` -> `port green_in, red_in`
- bay-pmbay:136 `port gr_out: out electronic-circuit | advanced-circuit @(3, 0, n)` -> `port green_out, red_out`
- bay-pubay:88 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- bay-pubay:89 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- bay-pubay:108 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- bay-pubay:109 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- bay-pubay:149 `port rp_in: in advanced-circuit | processing-unit @(10, 3, s)` -> `port red_in, pu_in`
- bay-pubay:150 `port rp_out: out advanced-circuit | processing-unit @(10, 0, n)` -> `port red_out, pu_out`
- bay-purbay:51 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- bay-purbay:52 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- bay-purbay:81 `port ab_in: in stone | steel-plate @(3, 3, s)` -> `port stone_in, steel_in`
- bay-redbay:49 `port in_in: in iron-plate | copper-plate @(3, 10, s)` -> `port fe_in, cu_in`
- bay-redbay:50 `port in_out: out iron-plate | copper-plate @(3, 0, n)` -> `port fe_out, cu_out`
- bay-rfbay:67 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- bay-rfbay:68 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- bay-rfbay:86 `port in_in: in iron-plate | steel-plate @(3, 10, s)` -> `port fe_in, steel_in`
- bay-rfbay:87 `port in_out: out iron-plate | steel-plate @(3, 0, n)` -> `port fe_out, steel_out`
- bay-rfbay:106 `port ab_in: in $a | $b @(9, 3, s)` -> `port a_in, b_in`
- bay-rfbay:107 `port ab_out: out $a | $b @(9, 0, n)` -> `port a_out, b_out`
- bay-rfbay:121 `port ab_in: in electric-engine-unit | battery @(3, 3, s)` -> `port engine_in, battery_in`
- bay-rfbay:122 `port ab_out: out electric-engine-unit | battery @(3, 0, n)` -> `port engine_out, battery_out`
- bay-rfbay:123 `port c_in: in steel-plate | electronic-circuit @(9, 3, s)` -> `port steel_in, green_in`
- bay-rfbay:124 `port c_out: out steel-plate | electronic-circuit @(9, 0, n)` -> `port steel_out, green_out`
- bay-yelbay:36 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- bay-yelbay:37 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- chain-bluchain:65 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- chain-bluchain:66 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- chain-bluchain:85 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- chain-bluchain:86 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- chain-bluchain:152 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- chain-bluchain:153 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- chain-grnchain:52 `port in_in: in $l | $r @(3, 6, s)` -> `port l_in, r_in`
- chain-grnchain:53 `port in_out: out $l | $r @(3, 0, n)` -> `port l_out, r_out`
- chain-grnchain:84 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- chain-grnchain:85 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- chain-pmchain:63 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- chain-pmchain:64 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- chain-pmchain:83 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- chain-pmchain:84 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- chain-pmchain:132 `port gr_in: in electronic-circuit | advanced-circuit @(3, 3, s)` -> `port green_in, red_in`
- chain-pmchain:133 `port gr_out: out electronic-circuit | advanced-circuit @(3, 0, n)` -> `port green_out, red_out`
- chain-puchain:86 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- chain-puchain:87 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- chain-puchain:106 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- chain-puchain:107 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- chain-puchain:147 `port rp_in: in advanced-circuit | processing-unit @(10, 3, s)` -> `port red_in, pu_in`
- chain-puchain:148 `port rp_out: out advanced-circuit | processing-unit @(10, 0, n)` -> `port red_out, pu_out`
- chain-purchain:51 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- chain-purchain:52 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- chain-purchain:80 `port ab_in: in stone | steel-plate @(3, 3, s)` -> `port stone_in, steel_in`
- chain-redchain:56 `port in_in: in iron-plate | copper-plate @(3, 10, s)` -> `port fe_in, cu_in`
- chain-redchain:57 `port in_out: out iron-plate | copper-plate @(3, 0, n)` -> `port fe_out, cu_out`
- chain-rfchain:71 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- chain-rfchain:72 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- chain-rfchain:90 `port in_in: in iron-plate | steel-plate @(3, 10, s)` -> `port fe_in, steel_in`
- chain-rfchain:91 `port in_out: out iron-plate | steel-plate @(3, 0, n)` -> `port fe_out, steel_out`
- chain-rfchain:110 `port ab_in: in $a | $b @(9, 3, s)` -> `port a_in, b_in`
- chain-rfchain:111 `port ab_out: out $a | $b @(9, 0, n)` -> `port a_out, b_out`
- chain-rfchain:125 `port ab_in: in electric-engine-unit | battery @(3, 3, s)` -> `port engine_in, battery_in`
- chain-rfchain:126 `port ab_out: out electric-engine-unit | battery @(3, 0, n)` -> `port engine_out, battery_out`
- chain-rfchain:127 `port c_in: in steel-plate | electronic-circuit @(9, 3, s)` -> `port steel_in, green_in`
- chain-rfchain:128 `port c_out: out steel-plate | electronic-circuit @(9, 0, n)` -> `port steel_out, green_out`
- chain-yelchain:32 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- chain-yelchain:33 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- mod-engmod:61 `port ab_in: in $a | $b @(3, 3, s)` -> `port a_in, b_in`
- mod-engmod:62 `port ab_out: out $a | $b @(3, 0, n)` -> `port a_out, b_out`
- mod-redmod:61 `port in_in: in copper-plate | iron-plate @(3, 6, s)` -> `port cu_in, fe_in`
- mod-redmod:62 `port in_out: out copper-plate | iron-plate @(3, 0, n)` -> `port cu_out, fe_out`
- mod-redmod:81 `port gp_in: in electronic-circuit | plastic-bar @(3, 10, s)` -> `port green_in, plastic_in`
- mod-redmod:82 `port gp_out: out electronic-circuit | plastic-bar @(3, 0, n)` -> `port green_out, plastic_out`
- smelter-stack:35 `port n_in: in $ore | $fuel @(-1, -3, w)` -> `port ore_in, fuel_in`
- smelter-stack:36 `port n_out: out $ore | $fuel @(0, -3, e)` -> `port ore_out, fuel_out`
- smelter-stack:37 `port s_in: in $ore | $fuel @(-1, 7, w)` -> `port ore_in, fuel_in`
- smelter-stack:38 `port s_out: out $ore | $fuel @(0, 7, e)` -> `port ore_out, fuel_out`

## Same item in some instances, two items in others (sorted by hand)

- bay-grnbay and chain-grnchain, `PairCell` (`port in_in: in $l | $r`): `gr` and `ins` pass two
  items (copper | iron, iron | green circuits), so the cell keeps two ports a lane and nets one a
  lane; `tb` passes iron-plate on both lanes and its net `fet` is one net over the belt, so it
  is a whole belt. One module cannot be both, so `tb` stands on a new copy, `PairCell1<item>`
  (`port in_in: in $item`), written by hand before the rewrite; its entities are the same.

## The library (fk\library\rows.fk; no corpus entry or the story uses it)

- `AsmCell` (`a_in: in $l1 | $r1`, its usage example one item on both lanes): a whole belt of
  one item, `AsmCell<a>`; the two-item belt is a new copy, `AsmCellLR<l, r>` (`port l_in, r_in`).
- `AsmCell2`: its `fa: in $l1 | $r1 @cells` was the one cells port written with `|` (M17); the
  cell now takes one item `a` on its first belt (`port fa: in $a @cells`).
- `SmeltCell` (`$ore | $fuel`): two nets, `port ore_in, fuel_in`.
- `LabCell` (`$p1 | $p2`, p2 defaulting to p1): two packs, two nets, `port p1_in, p2_in`; one
  pack on both lanes is a new copy, `LabCell1<p>`.

## How the rewrite went

The designs were elaborated before (the toolkit at HEAD) and after (pass 37): the same entities
in every entry; every non-mate net that named a two-item port names one lane; no joined net
names both lanes of one edge; no net became sushi (sushi-red keeps its one); the only new
findings are the second `unmated` warning of each open pair-port end (two ports now). The story
has no pair port.
