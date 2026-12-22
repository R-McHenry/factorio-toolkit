# Friction (spine)

Where the toolkit got in the way: the command, what it said, what I expected, what I did.

## A checkpoint can stand for a layout it never pasted
`fk sim play spine.plan` after I recompiled `out/copper1a.fkp` *while a play was running*: the running play's next
checkpoint keyed itself on the file as it was then (new), though the game held what the old file had pasted. The
rerun resumed from it, at the end, with the old belts. Expected: the key from the content at the paste. What I do:
stop the play before a recompile of anything it has already pasted, else delete the checkpoints newer than the file.

## `part(... nets=[...])` drops a net that was merged with another
Two nets that meet on one belt are routed as `a|a`, so a selection that names only `b` leaves out the joint belts
without a word (copper1a, five belts missing). Expected: a finding that a selected net's belts went with another's name.

## An `out` port with no rate on a net that also feeds something inside is "nothing stands at the edge"
`net acid: ac1.out1 -> acid.fill, acid_out` came out `partly-connected acid not connected: * -> .acid_out: nothing
stands at the e edge of 202,146`, with free ground all round. A `rate=25/s` on the port made it route at once.
Expected: the finding to say that the port asks for nothing (no rate), or the port to be joined anyway.
