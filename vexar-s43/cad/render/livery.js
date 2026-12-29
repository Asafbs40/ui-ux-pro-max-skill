// VEXAR race livery for the reference shell: canvas atlas + planar projection by face normal.
// Atlas 2048 x 2048: [0..512) left side, [512..1024) right side, [1024..2048) top view.
// Sponsor names are set in our own type (no third-party logo artwork): placeholders until each
// sponsor approves its mark.
(function () {
  const C = 2048, TEAL = '#E4FF00', TEAL2 = '#0088FF', GREY = '#D1D5DB', INK = '#0C0E11', PEARL = '#0C0E11';   // brand v2 (names kept): volt, signal blue, silver, obsidian
  const SPONSORS = ['LYXO', 'GLANCE', 'THE BRIDGE'];
  const load = src => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(null); i.src = src; });

  function side(c, y0, front) {        // front: 'left' | 'right' (where the nose is in this strip)
    const W = C, H = 512, X = p => front === 'left' ? p * W : (1 - p) * W, s = front === 'left' ? 1 : -1;
    c.save(); c.beginPath(); c.rect(0, y0, W, H); c.clip();
    c.fillStyle = PEARL; c.fillRect(0, y0, W, H);
    // up = fraction of body height (0 ground .. 1 roof); canvas y for it:
    const Y = up => y0 + (1 - up) * H;
    // checkered fade on the rear quarter (the jersey's sleeves)
    for (let i = 0; i < 16; i++) for (let j = 0; j < 7; j++) {
      const p = 0.80 + i * 0.0125, a = Math.max(0, (i - 2) / 13);
      if ((i + j) % 2) continue;
      c.fillStyle = `rgba(13,14,16,${(a * 0.9).toFixed(2)})`;
      c.fillRect(Math.min(X(p), X(p + .0125)), Y(.62 - j * .055), Math.abs(X(p + .0125) - X(p)), H * .055);
    }
    // teal slash with VEXAR (jersey back)
    c.fillStyle = TEAL; c.beginPath();
    c.moveTo(X(.30), Y(.22)); c.lineTo(X(.47), Y(.22)); c.lineTo(X(.70), Y(.60)); c.lineTo(X(.53), Y(.60)); c.closePath(); c.fill();
    c.fillStyle = GREY; c.beginPath();
    c.moveTo(X(.48), Y(.22)); c.lineTo(X(.51), Y(.22)); c.lineTo(X(.74), Y(.60)); c.lineTo(X(.71), Y(.60)); c.closePath(); c.fill();
    c.fillStyle = INK; c.beginPath();
    c.moveTo(X(.255), Y(.22)); c.lineTo(X(.275), Y(.22)); c.lineTo(X(.505), Y(.60)); c.lineTo(X(.485), Y(.60)); c.closePath(); c.fill();
    c.save(); c.translate(X(.50), Y(.41)); c.rotate(-s * 0.0);
    c.font = 'italic 900 118px system-ui,Arial'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillStyle = '#ffffff'; c.fillText('VEXAR', 0, 4); c.restore();
    // number roundel on the door
    c.fillStyle = INK; c.beginPath(); c.arc(X(.315), Y(.40), 62, 0, 7); c.fill();
    c.strokeStyle = TEAL2; c.lineWidth = 8; c.stroke();
    c.fillStyle = '#fff'; c.font = '800 64px ui-monospace,monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText("001", X(.315), Y(.40) + 3);
    // black sill with sponsor
    c.fillStyle = INK; c.fillRect(0, Y(.22), W, H * .22 + 1);
    c.fillStyle = TEAL; c.fillRect(0, Y(.22), W, 8);
    c.fillStyle = '#fff'; c.font = '800 46px system-ui,Arial'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText(SPONSORS[2], X(.50), Y(.13));
    // sponsor stickers: front fender + rear quarter
    const sticker = (txt, p, up, w) => {
      c.fillStyle = INK; c.fillRect(X(p) - w / 2, Y(up) - 30, w, 60);
      c.fillStyle = '#fff'; c.font = '900 italic 40px system-ui,Arial'; c.fillText(txt, X(p), Y(up) + 2);
    };
    sticker(SPONSORS[1], .335, .56, 210);
    sticker(SPONSORS[0], .775, .635, 160);
    c.fillStyle = INK; c.font = '700 26px ui-monospace,monospace'; c.fillText('AEQUITAS · S-43', X(.64), Y(.27));
    // dark greenhouse (pillars / window frames)
    c.fillStyle = INK; c.fillRect(0, y0, W, H * .30);
    c.fillStyle = TEAL; c.fillRect(0, Y(.70), W, 6);
    c.restore();
  }

  function top(c, img) {
    const y0 = 1024, W = C, H = 1024;
    c.fillStyle = PEARL; c.fillRect(0, y0, W, H);
    // twin teal stripes + grey pinstripes along the centre line (u = length, v = width)
    const cy = y0 + H / 2;
    c.fillStyle = TEAL; c.fillRect(0, cy - 120, W, 90); c.fillRect(0, cy + 30, W, 90);
    c.fillStyle = GREY; c.fillRect(0, cy - 140, W, 10); c.fillRect(0, cy + 130, W, 10);
    // hood eagle (front = left of the strip)
    if (img.eagle) { const w = 330, h = w * img.eagle.height / img.eagle.width;
      c.save(); c.translate(W * .14, cy); c.rotate(Math.PI / 2); c.drawImage(img.eagle, -w / 2, -h / 2, w, h); c.restore(); }
    // roof number
    c.save(); c.translate(W * .585, cy); c.rotate(Math.PI / 2);
    c.fillStyle = INK; c.beginPath(); c.arc(0, 0, 112, 0, 7); c.fill(); c.strokeStyle = TEAL2; c.lineWidth = 14; c.stroke();
    c.fillStyle = '#fff'; c.font = '800 112px ui-monospace,monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('001', 0, 8);
    c.restore();
    // roof-front banner (the reference shell has open window apertures)
    c.save(); c.translate(W * .465, cy); c.rotate(Math.PI / 2);
    c.fillStyle = INK; c.fillRect(-270, -36, 540, 72); c.fillStyle = '#fff'; c.font = 'italic 900 54px system-ui,Arial';
    c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('VEXAR RACING', 0, 4); c.restore();
    // rear deck: VRC
    if (img.vrc) { const w = 300, h = w * img.vrc.height / img.vrc.width;
      c.save(); c.translate(W * .86, cy); c.rotate(Math.PI / 2); c.drawImage(img.vrc, -w / 2, -h / 2, w, h); c.restore(); }
  }

  window.makeLivery = async function () {
    const cv = document.createElement('canvas'); cv.width = cv.height = C; const c = cv.getContext('2d');
    const img = { eagle: await load('livery/vmark_on_dark.png'), vrc: null };
    side(c, 0, 'left'); side(c, 512, 'right'); top(c, img);
    window.liveryCanvas = cv;
    return cv;
  };

  // planar UVs by face normal, in world space (call once, before any group transform)
  window.liveryUV = function (mesh, THREE, BB) {
    mesh.updateWorldMatrix(true, false);
    let g = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry.clone();
    const pos = g.attributes.position, n = pos.count, M = mesh.matrixWorld, v = new THREE.Vector3();
    const W = []; for (let i = 0; i < n; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(M); W.push(v.clone()); }
    const bb = BB || new THREE.Box3().setFromPoints(W), x0 = bb.min.x, Lx = bb.max.x - bb.min.x, y0 = bb.min.y, Hy = bb.max.y - bb.min.y, z0 = bb.min.z, Wz = bb.max.z - bb.min.z;
    const uv = new Float32Array(n * 2), Cs = C, R = (cx, cy, cw, ch, u, up) => [(cx + u * cw) / Cs, 1 - (cy + (1 - up) * ch) / Cs];
    const a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3();
    for (let f = 0; f < n; f += 3) {
      a.subVectors(W[f + 1], W[f]); b.subVectors(W[f + 2], W[f]); d.crossVectors(a, b).normalize();
      const ax = Math.abs(d.x), ay = Math.abs(d.y), az = Math.abs(d.z);
      for (let k = 0; k < 3; k++) {
        const p = W[f + k], xn = (p.x - x0) / Lx, yn = (p.y - y0) / Hy, zn = (p.z - z0) / Wz;
        let q;
        if (ay > ax && ay > az && d.y > 0 && yn > 0.35) q = R(0, 1024, C, 1024, xn, 1 - zn);      // top
        else if (az >= ax || ay > az) q = d.z >= 0 ? R(0, 0, C, 512, xn, yn) : R(0, 512, C, 512, 1 - xn, yn);
        else q = R(0, 0, C, 512, d.x < 0 ? 0.004 : 0.996, yn);                                   // nose / tail: edge column
        uv[(f + k) * 2] = q[0]; uv[(f + k) * 2 + 1] = q[1];
      }
    }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    return g;
  };
})();
