import os
HEAD='''import Assembler, Provider, Requester from "machines.fk"

module Maker box (0, 0) (9, 2) {
  plates = Requester<item=iron-plate, count=100> @(0, 1)
  m = Assembler<entity=assembling-machine-1, recipe=pipe> @(4, 1)
  port give: out pipe @(9, 1, %(ga)s)
  net iron: plates.take -> m.feed
  net made: m.take -> give
}

module Store box (0, 0) (5, 2) {
  box1 = Provider @(4, 1)
  port take: in %(item)s @(0, 1, %(tb)s) %(rate)s
  net in: take -> box1.fill
}

a = Maker @(0, 0)
b = Store @(%(bx)d, %(by)d%(rot)s)
%(net)s
'''
D=dict(ga='e',tb='w',item='pipe',rate='',bx=10,by=0,rot='',net='net link: a.give rate=0.9/s -> b.take')
C={'1_butted':{}, '2_butted_off_by_one_row':dict(by=1), '3_gap1_aligned':dict(bx=11), '4_gap1_off_by_one':dict(bx=11,by=1),
 '5_butted_left_to_right_lane':dict(ga='eL',tb='wR'), '6_butted_same_lane':dict(ga='eL',tb='wL'), '7_butted_whole_to_one_lane':dict(tb='wL'),
 '8_butted_wrong_item':dict(item='iron-gear-wheel'), '9_butted_no_net':dict(net=''), '10_butted_facing_away':dict(bx=15,by=2,rot=', rot 2'),
 '11_gap2_off_by_one':dict(bx=12,by=1), '12_overlap':dict(bx=9)}
for n,c in C.items():
    os.makedirs(n,exist_ok=True); open(f'{n}/{n}.fk','w').write(HEAD%{**D,**c})
