"""Check the Kilnway prefix filter against FK's recorded checkpoint format."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from kw_field import _snapshot, recent, cp, driver, record


def test():
    # Include an escaped record-like string across a block boundary and a
    # second candidate with an incompatible key at a later time.
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)/'checkpoints'
        folder.mkdir()
        good=dict(key='right',tick=360000,start=324000,save='good',
                  snapshot=[dict(place=[0],started=1,done=None,
                                 note='x'*262115+', "record": [')],record=[dict(x=2)])
        bad=dict(good,key='wrong',tick=361000,save='bad',record=[dict(x=8)])
        for index,data in enumerate([good,bad]):
            path=folder/(cp.PREFIX+str(index)+'.json')
            path.write_text(json.dumps(data))
            meta=_snapshot(path)
            assert 'record' not in meta
            assert meta=={k:v for k,v in data.items() if k!='record'}
        with patch.object(driver,'Play') as play,patch.object(cp,'_key',return_value='right'),patch.object(record,'from_rows',side_effect=lambda r:r) as convert:
            play.return_value._leaves.return_value=[SimpleNamespace(place=(0,))]
            best=recent(SimpleNamespace(end=('at',361000)),tmp)
            assert best.tick==360000 and best.key=='right'
            convert.assert_called_once_with(good['record'])
            assert recent(SimpleNamespace(end=('at',359000)),tmp) is None
    print('Snapshot boundary, rejected key, selected record and end-time checks passed.')


if __name__=='__main__':
    test()
