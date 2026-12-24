// What the server beside the page tells it (`fk atlas`): bundle files written anew, and how far fk has judged the blocks.
// A plain file server has none of this, and the page goes without.
import { emit } from './state.js';

export class Server {
  constructor() { this.now = null; this.trouble = ''; this.lost = false; this.asked = new Set(); this.pending = null; this.busy = false; this.onchange = null; }

  /** Start to listen. Resolves when the server has answered, or when it is plain that none will. */
  listen() {
    return new Promise(done => {
      const src = this.src = new EventSource(new URL('events', location.href)), late = setTimeout(done, 1500);
      const data = f => e => { let d; try { d = JSON.parse(e.data); } catch { return; } f(d); emit('server', this); };
      src.addEventListener('working', data(d => {
        // It speaks first when a page connects: from here on nothing it writes goes unheard. After a gap, look at everything again.
        if (this.lost) { this.lost = false; this.trouble = ''; this.told([], [], true); }
        this.now = d; clearTimeout(late); done();
      }));
      src.addEventListener('changed', data(d => { this.trouble = ''; this.told(d.files || [], d.gone || []); }));
      src.addEventListener('trouble', data(d => { this.trouble = d.why ?? 'an input cannot be read'; }));
      src.onerror = () => { if (this.now && !this.lost) { this.lost = true; emit('server', this); } if (src.readyState === EventSource.CLOSED) { clearTimeout(late); done(); } };
    });
  }

  /** Judge this block next: said when somebody opens one that waits. */
  want(id) { if (!this.now?.waiting || this.asked.has(id)) return; this.asked.add(id); fetch(new URL('want/' + encodeURIComponent(id), location.href)).catch(() => this.asked.delete(id)); }

  /** Gather what changed, and hand it on one piece at a time. */
  told(files, gone, gap = false) { const p = this.pending || (this.pending = { files: new Set(), gap: false }); for (const f of [...files, ...gone]) p.files.add(f); p.gap ||= gap; this.pump(); }
  async pump() {
    if (this.busy || !this.onchange) return; this.busy = true;
    for (let failed = 0; this.pending;) {
      const p = this.pending; this.pending = null;
      try { await this.onchange([...p.files], p.gap); failed = 0; }
      catch (e) { // a file went away between being named and being read: the next word names what is there now
        if (++failed > 5) { console.error(e); break; }
        await new Promise(ok => setTimeout(ok, 400 * failed)); this.told([...p.files], [], p.gap);
      }
    }
    this.busy = false;
  }
}
