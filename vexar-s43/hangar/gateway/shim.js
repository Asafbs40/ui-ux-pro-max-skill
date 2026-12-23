// VEXAR hangar shim: runs the car's own driving page (firmware/vexar_car/web.h) unchanged from home.
// The page opens WebSocket('/ctl') and WebSocket(':81/video') to the car. Here those two sockets are replaced
// by WebRTC data channels to the hangar gateway: unordered and never retransmitted, so a lost packet is
// dropped instead of holding up the newer ones behind it (what TCP would do over a home internet link).
(() => {
  const Native = window.WebSocket;
  const q = new URLSearchParams(location.search);
  const CAR = q.get('car') || '', TOKEN = q.get('t') || '';
  let sess = null;                                   // {pc, ch: {ctl, vid}, ready: Promise, dead}

  function session() {
    if (sess && !sess.dead) return sess;
    const pc = new RTCPeerConnection({iceServers: [{urls: 'stun:stun.l.google.com:19302'}]});
    const opt = {ordered: false, maxRetransmits: 0};
    const s = {pc, dead: false, ch: {ctl: pc.createDataChannel('ctl', opt), vid: pc.createDataChannel('vid', opt)}, socks: new Set()};
    for (const c of Object.values(s.ch)) c.binaryType = 'arraybuffer';
    const kill = () => { if (s.dead) return; s.dead = true; try { pc.close() } catch (e) {} for (const k of s.socks) k._closed() };
    pc.onconnectionstatechange = () => { if (['failed', 'closed', 'disconnected'].includes(pc.connectionState)) kill() };
    for (const c of Object.values(s.ch)) c.onclose = kill;
    // the gateway measures the internet leg with 0x12 pings: echo them at once, never show them to the page
    s.ch.ctl.addEventListener('message', e => { if (e.data instanceof ArrayBuffer && new Uint8Array(e.data)[0] === 0x12) s.ch.ctl.send(e.data) });
    s.ready = (async () => {
      await pc.setLocalDescription(await pc.createOffer());
      await new Promise(r => { if (pc.iceGatheringState === 'complete') r(); pc.onicegatheringstatechange = () => pc.iceGatheringState === 'complete' && r(); setTimeout(r, 1500) });
      const res = await fetch('/offer', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({sdp: pc.localDescription.sdp, type: pc.localDescription.type, car: CAR, token: TOKEN})});
      if (!res.ok) { const m = await res.text(); window.VEXAR_HANGAR_ERROR = m; throw new Error(m) }
      await pc.setRemoteDescription(await res.json());
    })().catch(e => { console.warn('hangar', e); kill() });
    return sess = s;
  }

  class ChannelSocket {
    constructor(url) {
      this.url = url; this.binaryType = 'arraybuffer'; this.readyState = 0;
      this.onopen = this.onclose = this.onmessage = this.onerror = null;
      const s = this.s = session(), c = this.c = /\/ctl$/.test(url) ? s.ch.ctl : s.ch.vid;
      s.socks.add(this);
      this._msg = e => { if (this.readyState !== 1) return; if (e.data instanceof ArrayBuffer && new Uint8Array(e.data)[0] === 0x12) return; this.onmessage && this.onmessage({data: e.data}) };
      c.addEventListener('message', this._msg);
      const open = () => { if (this.readyState === 0) { this.readyState = 1; this.onopen && this.onopen({}) } };
      if (c.readyState === 'open') setTimeout(open); else c.addEventListener('open', open, {once: true});
      if (s.dead) setTimeout(() => this._closed());
    }
    send(d) { if (this.readyState === 1 && this.c.readyState === 'open') this.c.send(d) }
    close() { this._closed() }                       // detach only: the page's video watchdog must not tear down the link
    _closed() { if (this.readyState === 3) return; this.readyState = 3; this.c.removeEventListener('message', this._msg); this.s.socks.delete(this); this.onclose && this.onclose({}) }
  }
  ChannelSocket.CONNECTING = 0; ChannelSocket.OPEN = 1; ChannelSocket.CLOSING = 2; ChannelSocket.CLOSED = 3;
  window.WebSocket = function (url, p) { return /\/(ctl|video)$/.test(url) ? new ChannelSocket(url) : new Native(url, p) };
  Object.assign(window.WebSocket, {CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3});
})();
