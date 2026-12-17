// VEXAR race livery for the RALLY01 shell (cad/shell_rally.py): canvas atlas + planar projection by face normal.
// Atlas 2048 x 2048: [0..512) left side, [512..1024) right side, [1024..2048) top view.
// Sponsor names are set in our own type (no third-party logo artwork): placeholders until each
// sponsor approves its mark.
(function () {
  const C = 2048, TEAL = '#00959e', TEAL2 = '#28a0a8', GREY = '#918c8e', INK = '#0d0e10', PEARL = '#eef0f1';
  const SPONSORS = ['LYXO', 'GLANCE', 'THE BRIDGE'];
  const load = src => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(null); i.src = src; });

  // Layout in CAD millimetres on the RALLY01 shell (bounding box of ref/RALLY01_view.stl):
  // x from the front axle (+ rearward), z up. The UV projection maps that box onto the atlas.
  const BX0 = -21.57, BL = 102.09, BZ0 = 2.54, BH = 32.66, BW = 45.22;
  const KX = C / BL, KYS = 512 / BH, KYT = 1024 / BW;          // px per mm: length, side height, top width
  const RED = '#b0141c', SMOKE = '#22272e';

  function side(c, y0, front) {        // front: 'left' | 'right' (where the nose is in this strip)
    const W = C, H = 512;
    const X = x => { const u = (x - BX0) / BL; return front === 'left' ? u * W : (1 - u) * W; };
    const Y = z => y0 + (1 - (z - BZ0) / BH) * H;
    const box = (x0, x1, z0, z1, col) => { c.fillStyle = col; const a = X(x0), b = X(x1); c.fillRect(Math.min(a, b), Y(z1), Math.abs(b - a), Y(z0) - Y(z1)); };
    const poly = (pts, col) => { c.fillStyle = col; c.beginPath(); pts.forEach(([x, z], i) => i ? c.lineTo(X(x), Y(z)) : c.moveTo(X(x), Y(z))); c.closePath(); c.fill(); };
    const text = (t, x, z, hmm, font, col) => {    // hmm: cap height in mm, drawn undistorted on the body
      c.save(); c.translate(X(x), Y(z)); c.scale(1, KYS / KX);
      c.font = font.replace('#', Math.round(hmm * KX * 1.35) + 'px'); c.fillStyle = col;
      c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(t, 0, 0); c.restore();
    };
    c.save(); c.beginPath(); c.rect(0, y0, W, H); c.clip();
    c.fillStyle = PEARL; c.fillRect(0, y0, W, H);
    // greenhouse: black pillars and frames between windscreen base and C-pillar foot, teal belt line
    box(8.4, 67.5, 22.4, 40, INK); box(8.4, 67.5, 21.9, 22.4, TEAL);
    // rear wing endplates teal
    box(66.5, 85, 25.5, 40, TEAL);
    // teal slash with VEXAR over the front door, grey and black accent lines
    poly([[12.5, 7.2], [33, 7.2], [45, 21.9], [24.5, 21.9]], TEAL);
    poly([[33.8, 7.2], [35.6, 7.2], [47.6, 21.9], [45.8, 21.9]], GREY);
    poly([[10.4, 7.2], [11.6, 7.2], [23.6, 21.9], [22.4, 21.9]], INK);
    text('VEXAR', 27.8, 14.6, 3.9, 'italic 900 # system-ui,Arial', '#ffffff');
    // black side skirt with teal edge and title sponsor
    box(-30, 90, 0, 6.8, INK); box(-30, 90, 6.8, 7.3, TEAL);
    text(SPONSORS[2], 31, 4.7, 2.2, '800 # system-ui,Arial', '#ffffff');
    // rear-door number (an ellipse on the atlas is a circle on the car)
    c.save(); c.translate(X(41.6), Y(15.2)); c.scale(1, KYS / KX);
    c.fillStyle = INK; c.beginPath(); c.arc(0, 0, 3.9 * KX, 0, 7); c.fill(); c.strokeStyle = TEAL2; c.lineWidth = 0.5 * KX; c.stroke();
    c.fillStyle = '#fff'; c.font = '800 ' + Math.round(3.1 * KX) + 'px ui-monospace,monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('001', 0, 0.3 * KX);
    c.restore();
    text('AEQUITAS · S-43', 41.6, 9.2, 0.85, '700 # ui-monospace,monospace', INK);
    // sponsor stickers: front fender over the arch, rear quarter behind the slash
    const sticker = (t, x, z, w) => { box(x - w / 2, x + w / 2, z - 1.6, z + 1.6, INK); text(t, x, z, 1.7, 'italic 900 # system-ui,Arial', '#ffffff'); };
    sticker(SPONSORS[1], 4.5, 19.2, 14);
    sticker(SPONSORS[0], 71.5, 15.2, 10);
    // lamps: smoked headlights with a white bar, red tail lamps
    poly([[-17.8, 14.1], [-7.8, 14.1], [-9.6, 17.8], [-17.8, 17.8]], SMOKE);
    box(-16.5, -10.5, 15.6, 16.3, '#e9eef2');
    box(69.6, 85, 18.3, 22.8, RED);
    c.restore();
  }

  function top(c, img) {
    const y0 = 1024, W = C, H = 1024, cy = y0 + H / 2;
    const U = x => (x - BX0) / BL * W;
    c.fillStyle = PEARL; c.fillRect(0, y0, W, H);
    // twin teal stripes with grey pinstripes, nose to tail
    c.fillStyle = TEAL; c.fillRect(0, cy - 5.6 * KYT, W, 4.0 * KYT); c.fillRect(0, cy + 1.6 * KYT, W, 4.0 * KYT);
    c.fillStyle = GREY; c.fillRect(0, cy - 6.4 * KYT, W, 0.45 * KYT); c.fillRect(0, cy + 5.95 * KYT, W, 0.45 * KYT);
    // black A-pillar / windscreen frame band and black rear-window frame
    c.fillStyle = INK; c.fillRect(U(8.4), y0, U(21.5) - U(8.4), H); c.fillRect(U(57.5), y0, U(66) - U(57.5), H);
    // hood eagle, between the scoop and the windscreen
    if (img.eagle) { const w = 10.5 * KYT, h = w * img.eagle.height / img.eagle.width;
      c.save(); c.translate(U(3.2), cy); c.rotate(Math.PI / 2); c.drawImage(img.eagle, -w / 2, -h / 2, w, h); c.restore(); }
    // roof number
    c.save(); c.translate(U(47), cy); c.rotate(Math.PI / 2); c.scale(1, KX / KYT);
    c.fillStyle = INK; c.beginPath(); c.arc(0, 0, 5.6 * KYT, 0, 7); c.fill(); c.strokeStyle = TEAL2; c.lineWidth = 0.6 * KYT; c.stroke();
    c.fillStyle = '#fff'; c.font = '800 ' + Math.round(4.4 * KYT) + 'px ui-monospace,monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('001', 0, 0.3 * KYT);
    c.restore();
    // rear wing: teal blade with VEXAR across the span
    c.fillStyle = TEAL; c.fillRect(U(65.8), y0, W - U(65.8), H);
    c.save(); c.translate(U(73.5), cy); c.rotate(Math.PI / 2); c.fillStyle = '#fff';
    c.font = 'italic 900 ' + Math.round(6.2 * KX * 1.35) + 'px system-ui,Arial'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('VEXAR', 0, 0); c.restore();
  }

  window.makeLivery = async function () {
    const cv = document.createElement('canvas'); cv.width = cv.height = C; const c = cv.getContext('2d');
    const img = { eagle: await load('livery/eagle_teal.png'), vrc: await load('livery/vrc_teal_on_white.png') };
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
