// シールのきらめき。アプリのお気に入りシール（ホログラム（大粒）・ホログラム（虹）・ラメ）と同じ考え方を
// WebGL のフラグメントシェーダで描く。材質はシールに貼り付いて動かず、動くのは光の向きだけ。
// - 動きを減らす設定・WebGL が使えない環境では何もしない（元の画像がそのまま見える）
// - 画面の外にあるシールは描かない。タブが裏にある間も止める
// - WebGL のコンテキストは1つだけ。シールごとの小さな canvas へ写す
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (reduce.matches || !('IntersectionObserver' in window)) return;

  var MAX_SIDE = 384;      // 1枚あたりの描画解像度の上限（px）
  var GL_SIDE = 512;       // 共有する WebGL canvas の大きさ
  var FRAME_MS = 1000 / 30; // 30fps で足りる
  var CYCLE = 24;          // 光り方がひと回りする秒数

  var VERT = 'attribute vec2 p; varying vec2 v; void main(){ v = vec2(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5); gl_Position = vec4(p, 0.0, 1.0); }';

  var FRAG = [
    '#ifdef GL_FRAGMENT_PRECISION_HIGH',
    'precision highp float;',
    '#else',
    'precision mediump float;',
    '#endif',
    'varying vec2 v;',
    'uniform sampler2D u_tex;',
    'uniform sampler2D u_mask;',
    'uniform float u_angle;',
    'uniform float u_seed;',
    'uniform float u_aspect;',
    'uniform float u_scale;',
    'uniform vec3 u_mix;', // x: 大粒, y: 虹, z: ラメ
    'float hash21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }',
    'float valueNoise(vec2 p){ vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);',
    '  float a = hash21(i); float b = hash21(i + vec2(1.0, 0.0)); float c = hash21(i + vec2(0.0, 1.0)); float d = hash21(i + vec2(1.0, 1.0));',
    '  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y); }',
    'float fbm(vec2 p){ float s = 0.0; float amp = 0.55; for (int i = 0; i < 3; i++) { s += amp * valueNoise(p); p *= 2.03; amp *= 0.5; } return s / 0.9625; }',
    'vec3 hsv2rgb(vec3 c){ vec3 p = abs(fract(c.xxx + vec3(1.0, 0.6666667, 0.3333333)) * 6.0 - 3.0); return c.z * mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y); }',
    // 箔の配色。金〜桜色が主体で、たまに青緑。
    'vec3 foilTint(float h1, float h2, float r, float saturation, float coolRate){',
    '  float cool = step(1.0 - coolRate, fract(h1 * 7.7 + h2 * 29.0));',
    '  float hue = mix(mix(0.03, 0.13, r), mix(0.45, 0.63, r), cool);',
    '  return hsv2rgb(vec3(hue, mix(saturation, 0.85, cool), 1.0)); }',
    // ホログラム（大粒）の1マス。x = 明るさ, yzw = 色。
    'vec4 grainCell(vec2 cell, vec2 pos, float lightAngle){',
    '  float h1 = hash21(cell + 0.13); float h2 = hash21(cell + 5.71);',
    '  float r3 = fract(h1 * 31.7); float r4 = fract(h2 * 17.3); float r5 = fract(h1 * 91.3 + h2); float r6 = fract(h2 * 53.1 + h1 * 7.0);',
    '  float size = mix(0.12, 0.33, r3);',
    '  vec2 q = pos - (cell + 0.5 + (vec2(h1, h2) - 0.5));',
    '  float spin = r5 * 6.2831853; float cs = cos(spin); float sn = sin(spin);',
    '  vec2 rq = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs);',
    '  float d = rq.x / mix(0.45, 1.0, fract(h1 * 3.7));',
    '  d = max(d, dot(rq, vec2(0.309017, 0.951057)) / mix(0.45, 1.0, fract(h1 * 11.3 + h2)));',
    '  d = max(d, dot(rq, vec2(-0.809017, 0.587785)) / mix(0.45, 1.0, fract(h2 * 5.9)));',
    '  d = max(d, dot(rq, vec2(-0.809017, -0.587785)) / mix(0.45, 1.0, fract(h2 * 23.1 + h1 * 2.0)));',
    '  d = max(d, dot(rq, vec2(0.309017, -0.951057)) / mix(0.45, 1.0, fract(h1 * 47.3 + h2 * 13.0)));',
    '  float grain = smoothstep(size, size * 0.86, d) * step(0.10, r6);',
    '  float response = pow(abs(cos(lightAngle - r4 * 6.2831853)), 3.2);',
    '  float intensity = grain * (0.10 + 0.90 * response);',
    '  return vec4(intensity, foilTint(h1, h2, r5, 0.5, 0.14)); }',
    // ラメの1層。rgb = 乗算済みの色, a = 覆う割合。
    'vec4 vinylFlake(vec2 gv, float tilt, float empty, float minSize, float maxSize){',
    '  vec2 cell = floor(gv); float h1 = hash21(cell + 0.13); float h2 = hash21(cell + 5.71);',
    '  float size = minSize + (maxSize - minSize) * pow(fract(h1 * 31.7), 5.0);',
    '  float scatter = size < 0.2 ? 0.9 : 1.0 - 2.0 * size;',
    '  vec2 center = cell + 0.5 + (vec2(h1, h2) - 0.5) * scatter;',
    '  float alive = step(empty, fract(h1 * 91.3 + h2));',
    '  float grain = smoothstep(size, size * 0.35, length(gv - center)) * alive;',
    '  float sparkle = pow(abs(cos(tilt * 2.4 - fract(h2 * 17.3) * 6.2831853)), 40.0);',
    '  float strength = mix(0.5, 1.4, fract(h2 * 41.9)) * (0.8 + size * 2.5);',
    '  float shift = abs(fract(fract(h1 * 91.3 + h2) + tilt * 0.35) * 2.0 - 1.0);',
    '  vec3 tint = foilTint(h1, h2, shift, 0.58, 0.0);',
    '  vec3 color = mix(tint, vec3(1.0), sparkle * 0.12);',
    '  float alpha = grain * clamp(mix(0.30, 0.50, fract(h2 * 7.1)) + 1.2 * sparkle * strength, 0.0, 1.0);',
    '  return vec4(color * alpha + tint * grain * sparkle * strength * 0.45, alpha); }',
    'void main(){',
    '  vec4 base = texture2D(u_tex, v);',
    // 光らせる範囲。シールの形の内側から、縁の帯（フチ）を除いたところ。
    '  float m = texture2D(u_mask, v).r * base.a;',
    '  vec3 rgb = base.rgb;',
    '  vec3 ink = base.a > 0.004 ? base.rgb / base.a : vec3(1.0);',
    '  float luma = dot(ink, vec3(0.299, 0.587, 0.114));',
    '  vec2 sheet = vec2(v.x * u_aspect, v.y);',
    '  if (u_mix.y > 0.002) {',
    '    vec2 uv = sheet * u_scale + vec2(u_seed, u_seed * 0.61);',
    '    float warp = fbm(uv * 1.3); float swirl = fbm(uv * 2.2 + vec2(13.7, 4.1));',
    '    float band = (uv.x + uv.y) * 0.5 + (warp - 0.5) * 1.15 + (swirl - 0.5) * 0.4;',
    '    float phase = band * 1.15 + u_angle * 0.30;',
    '    vec3 rainbow = hsv2rgb(vec3(fract(phase), 0.40 + 0.20 * warp, 0.86 + 0.14 * swirl));',
    '    float ridge = pow(0.5 + 0.5 * cos(6.2831853 * (phase * 0.5 + 0.25)), 4.0);',
    '    vec3 col = mix(rainbow, vec3(1.0), ridge * 0.8);',
    '    float chroma = max(ink.r, max(ink.g, ink.b)) - min(ink.r, min(ink.g, ink.b));',
    '    float paper = smoothstep(0.55, 0.92, luma) * (1.0 - smoothstep(0.08, 0.28, chroma));',
    '    float transmission = mix(0.12, 0.60, pow(luma, 1.2));',
    '    vec3 throughInk = clamp(ink * mix(vec3(1.0), col * 1.25, 0.65), 0.0, 1.0);',
    '    col = mix(throughInk, col, paper);',
    '    float cover = m * (0.48 + 0.32 * ridge) * mix(transmission, 1.0, paper) * u_mix.y;',
    '    rgb = col * cover + rgb * (1.0 - cover);',
    '  }',
    '  if (u_mix.z > 0.002) {',
    '    vec2 b = sheet * 80.0 * u_scale + u_seed * 66.0;',
    '    vec4 flakes = vinylFlake(b / 1.8, u_angle, 0.55, 0.11, 0.47);',
    '    vec4 second = vinylFlake(b / 1.8 + vec2(0.5, 0.37) + 17.0, u_angle, 0.55, 0.11, 0.47);',
    '    flakes = second + flakes * (1.0 - second.a);',
    '    vec4 large = vinylFlake(b / 4.5 + 41.0, u_angle, 0.78, 0.16, 0.36);',
    '    flakes = large + flakes * (1.0 - large.a);',
    '    flakes *= m * u_mix.z;',
    '    rgb = flakes.rgb + rgb * (1.0 - flakes.a);',
    '  }',
    '  if (u_mix.x > 0.002) {',
    '    vec2 gv = sheet * 10.0 * u_scale + u_seed * 37.0;',
    '    vec2 c0 = floor(gv - 0.5);',
    '    vec4 best = grainCell(c0, gv, u_angle);',
    '    vec4 c = grainCell(c0 + vec2(1.0, 0.0), gv, u_angle); if (c.x > best.x) { best = c; }',
    '    c = grainCell(c0 + vec2(0.0, 1.0), gv, u_angle); if (c.x > best.x) { best = c; }',
    '    c = grainCell(c0 + vec2(1.0, 1.0), gv, u_angle); if (c.x > best.x) { best = c; }',
    '    float reflectivity = mix(0.30, 1.0, pow(luma, 0.70));',
    '    rgb += best.yzw * (m * best.x * reflectivity * u_mix.x);',
    '  }',
    '  gl_FragColor = vec4(min(rgb, vec3(base.a)), base.a);',
    '}'
  ].join('\n');

  var imgs = Array.prototype.slice.call(document.querySelectorAll('img.sticker[data-shine]'));
  if (!imgs.length) return;

  var gl, glCanvas, uniforms, items = [], running = false, lastFrame = 0, dead = false;

  function setupGL() {
    glCanvas = document.createElement('canvas');
    glCanvas.width = glCanvas.height = GL_SIDE;
    var opts = { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, powerPreference: 'low-power' };
    gl = glCanvas.getContext('webgl', opts) || glCanvas.getContext('experimental-webgl', opts);
    if (!gl) return false;
    function compile(type, src) {
      var s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
    }
    var vs = compile(gl.VERTEX_SHADER, VERT), fs = compile(gl.FRAGMENT_SHADER, FRAG);
    if (!vs || !fs) return false;
    var prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return false;
    gl.useProgram(prog);
    var buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(prog, 'p');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    uniforms = {};
    ['u_tex', 'u_mask', 'u_angle', 'u_seed', 'u_aspect', 'u_scale', 'u_mix'].forEach(function (n) {
      uniforms[n] = gl.getUniformLocation(prog, n);
    });
    gl.uniform1i(uniforms.u_tex, 0);
    gl.uniform1i(uniforms.u_mask, 1);
    gl.disable(gl.BLEND);
    gl.enable(gl.SCISSOR_TEST);
    gl.clearColor(0, 0, 0, 0);
    glCanvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); teardown(); });
    return true;
  }

  function texture(unit) {
    var t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return t;
  }

  // 光らせる範囲を作る。透明なところからの距離を測り、縁の帯（フチ）は 0、内側は 1。
  function rimMask(img, w, h) {
    var c = document.createElement('canvas');
    c.width = w; c.height = h;
    var ctx = c.getContext('2d', { willReadFrequently: true });
    ctx.drawImage(img, 0, 0, w, h);
    var data = ctx.getImageData(0, 0, w, h).data;
    var dist = new Float32Array(w * h), x, y, i, d;
    for (i = 0; i < w * h; i++) dist[i] = data[i * 4 + 3] < 128 ? 0 : 1e6;
    function at(px, py) { return px < 0 || py < 0 || px >= w || py >= h ? 0 : dist[py * w + px]; }
    for (y = 0; y < h; y++) for (x = 0; x < w; x++) {
      i = y * w + x; d = dist[i];
      if (d === 0) continue;
      d = Math.min(d, at(x - 1, y) + 1, at(x, y - 1) + 1, at(x - 1, y - 1) + 1.414, at(x + 1, y - 1) + 1.414);
      dist[i] = d;
    }
    for (y = h - 1; y >= 0; y--) for (x = w - 1; x >= 0; x--) {
      i = y * w + x; d = dist[i];
      if (d === 0) continue;
      d = Math.min(d, at(x + 1, y) + 1, at(x, y + 1) + 1, at(x + 1, y + 1) + 1.414, at(x - 1, y + 1) + 1.414);
      dist[i] = d;
    }
    var rim = Math.max(w, h) * 0.038, out = new Uint8Array(w * h);
    for (i = 0; i < w * h; i++) out[i] = Math.max(0, Math.min(1, (dist[i] - rim) / 2.5)) * 255;
    return out;
  }

  function prepare(img, index) {
    if (dead) return;
    if (!gl && !setupGL()) { dead = true; return; }
    var nw = img.naturalWidth, nh = img.naturalHeight;
    if (!nw || !nh) return;
    var canvas = document.createElement('canvas');
    canvas.className = img.className;
    canvas.setAttribute('aria-hidden', 'true');
    var item = {
      img: img, canvas: canvas, ctx: canvas.getContext('2d'),
      aspect: nw / nh, seed: 0.37 + index * 1.91, offset: (+img.getAttribute('data-shine') || 0) * (CYCLE / 3) + index * 1.3,
      visible: false, drawn: false, w: 0, h: 0, scale: 1
    };
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    item.tex = texture(0);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    item.mask = texture(1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, nw, nh, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, rimMask(img, nw, nh));
    measure(item);
    img.parentNode.insertBefore(canvas, img.nextSibling);
    items.push(item);
    watcher.observe(canvas);
  }

  function measure(item) {
    var cssW = item.img.offsetWidth || item.img.width, cssH = cssW / item.aspect;
    var k = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.round(cssW * k), h = Math.round(cssH * k), big = Math.max(w, h);
    if (big > MAX_SIDE) { w = Math.round(w * MAX_SIDE / big); h = Math.round(h * MAX_SIDE / big); }
    w = Math.max(2, w); h = Math.max(2, h);
    if (item.canvas.width !== w || item.canvas.height !== h) { item.canvas.width = w; item.canvas.height = h; item.drawn = false; }
    item.w = w; item.h = h;
    item.scale = Math.max(0.4, cssH / 80); // アプリと同じく、高さ 80pt を基準に粒の大きさを保つ
  }

  function ease(x) { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }
  // 大粒 → 虹 → ラメ を順にめぐる。前の材質が消えきってから次を出す（2種類を重ねると別物に見える）。
  var FADE = 1; // 出る・消えるにかける秒数
  function weights(t) {
    var third = CYCLE / 3, p = ((t % CYCLE) + CYCLE) % CYCLE, out = [0, 0, 0];
    var i = Math.min(2, Math.floor(p / third)), local = p - i * third;
    out[i] = Math.min(ease(local / FADE), ease((third - local) / FADE));
    return out;
  }

  function draw(item, t) {
    var tt = t + item.offset, w = item.w, h = item.h;
    // 光の向き。行って戻る揺れを重ねて、同じ光り方が続かないようにする。
    var angle = 1.25 * Math.sin(tt * 0.62) + 0.7 * Math.sin(tt * 0.23 + 1.3) + 0.35 * Math.sin(tt * 1.1 + 0.4);
    var mix = weights(tt);
    gl.viewport(0, 0, w, h);
    gl.scissor(0, 0, w, h);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, item.tex);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, item.mask);
    gl.uniform1f(uniforms.u_angle, angle);
    gl.uniform1f(uniforms.u_seed, item.seed);
    gl.uniform1f(uniforms.u_aspect, item.aspect);
    gl.uniform1f(uniforms.u_scale, item.scale);
    gl.uniform3f(uniforms.u_mix, mix[0], mix[1], mix[2]);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    item.ctx.clearRect(0, 0, w, h);
    item.ctx.drawImage(glCanvas, 0, GL_SIDE - h, w, h, 0, 0, w, h);
    if (!item.drawn) { item.drawn = true; item.img.classList.add('shined'); }
  }

  function frame(now) {
    if (!running) return;
    if (now - lastFrame >= FRAME_MS - 1) {
      lastFrame = now;
      var t = now / 1000;
      for (var i = 0; i < items.length; i++) if (items[i].visible) draw(items[i], t);
    }
    requestAnimationFrame(frame);
  }
  function update() {
    var want = !dead && !document.hidden && items.some(function (it) { return it.visible; });
    if (want && !running) { running = true; requestAnimationFrame(frame); }
    else if (!want) running = false;
  }

  // 元の画像へ戻す（コンテキストが失われたとき、動きを減らす設定に変わったとき）
  function teardown() {
    dead = true;
    running = false;
    watcher.disconnect();
    items.forEach(function (it) {
      it.img.classList.remove('shined');
      if (it.canvas.parentNode) it.canvas.parentNode.removeChild(it.canvas);
    });
    items = [];
  }

  var watcher = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      for (var i = 0; i < items.length; i++) if (items[i].canvas === entry.target) items[i].visible = entry.isIntersecting;
    });
    update();
  }, { rootMargin: '40px' });

  document.addEventListener('visibilitychange', update);
  if (reduce.addEventListener) reduce.addEventListener('change', function () { if (reduce.matches) teardown(); });
  var resizeTimer;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () { items.forEach(measure); }, 150);
  });

  // ページの表示を待たせない。読み込みが済んでから、手の空いたときに1枚ずつ用意する。
  function begin() {
    imgs.forEach(function (img, index) {
      function go() {
        var run = function () { try { prepare(img, index); } catch (e) { teardown(); } };
        if ('requestIdleCallback' in window) requestIdleCallback(run, { timeout: 1500 }); else setTimeout(run, 60);
      }
      if (img.complete && img.naturalWidth) go(); else img.addEventListener('load', go, { once: true });
    });
  }
  if (document.readyState === 'complete') begin(); else window.addEventListener('load', begin, { once: true });
})();
