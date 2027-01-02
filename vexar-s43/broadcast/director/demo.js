// The offline demo page: everything is inside the file. ?seed=4&lang=he&cc=1&out (picture only)
import { build } from 'SCENE'; import { Track } from '../../app_ui/app/race.js'; import { SimSource } from './sim_source.js'; import { Studio } from './studio.js'; import { T, t } from './text.js'; import VIS from '../../app_ui/app/cam_vis.json'
const J = id => JSON.parse(document.getElementById(id).textContent), Q = new URLSearchParams(location.search); (async () => {
  const lap = J('lap'), meta = J('meta'); await document.fonts.ready; await Promise.all(['700 30px R', 'italic 800 30px R'].map(f => document.fonts.load(f, 'אבA1')))
  try { const S3 = await build(meta, Uint8Array.from(atob(document.getElementById('geo').textContent), c => c.charCodeAt(0)), new Track(lap.lap, lap.L, lap.row, lap.lineX), VIS, +Q.get('q') || 1); await S3.warm(); const src = new SimSource({ lap, meta, S3, secs: +Q.get('secs') || 150, count: +Q.get('cars') || 6 }), st = window.STUDIO = new Studio(src, { logo: window.LOGO, map: lap.lap }); if (!Q.has('manual')) st.run() } catch (e) { console.error(e); document.body.textContent = t(T.ui.fail) }
})()
